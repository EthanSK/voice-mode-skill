"""Data-only tests for identifying a current user utterance in a live Voice rollout."""
import importlib.util
import contextlib
import io
import json
from pathlib import Path
import tempfile
import plistlib
import unittest
import uuid
from unittest import mock

spec = importlib.util.spec_from_file_location("hchat_command", Path(__file__).with_name("hchat-command.py"))
command = importlib.util.module_from_spec(spec)
spec.loader.exec_module(command)


class AppIdentity(unittest.TestCase):
    def test_new_install_and_upgrade_have_one_owner(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertIsNone(command.installed_app(root))
            for name in ("Hey Mac.app", "Hey Computer.app", "HelloChat.app"):
                app = root / name
                folder = app / "Contents"
                (folder / "MacOS").mkdir(parents=True)
                (folder / "MacOS/HelloChat").touch()
                plist = folder / "Info.plist"
                plist.write_bytes(plistlib.dumps({}))
                with self.assertRaises(ValueError):
                    command.installed_app(root)
                plist.write_bytes(plistlib.dumps(dict(CFBundleIdentifier="com.ethansk.HeyChat",
                                                   CFBundleExecutable="HelloChat")))
                self.assertEqual(command.installed_app(root), app)
                if name != "HelloChat.app":
                    app.rename(root / ("saved-" + name))
            (root / "saved-Hey Mac.app").rename(root / "Hey Mac.app")
            with self.assertRaisesRegex(ValueError, "ambiguous"):
                command.installed_app(root)


class FrameOwnership(unittest.TestCase):
    def setUp(self):
        self.thread, self.session, self.frame = (str(uuid.uuid4()) for _ in range(3))
        self.file = tempfile.NamedTemporaryFile(mode="w", delete=False)
        self.path = Path(self.file.name)
        self.file.close()
        self.addCleanup(self.path.unlink)
        self.append("session_meta", {"id": self.thread})

    def append(self, kind, payload):
        with self.path.open("a") as dest:
            print(json.dumps({"type":kind,"payload":payload}), file=dest)

    def speech(self, text="Pause the video", stamp=100, frame=None, role="user"):
        self.append("realtime_item", {"type":"frame","id":frame or self.frame,
            "realtime_session_id":self.session,"observed_at_ms":stamp*1000,
            "channels":{"voice_transcript":{"role":role,"text":text}}})

    def read(self, text="Pause the video", now=102, thread=None):
        return command.user_frame(self.path, thread or self.thread, text, now)

    def test_exact_user_frame(self):
        self.speech()
        self.speech(text="Pause music", role="assistant")
        self.assertEqual(self.read(), (self.session, self.frame, 95, 102))
        for txt, now in [("pause music",102),("pause the video",141)]:
            with self.assertRaisesRegex(ValueError,"staleOrDifferent"):self.read(txt,now)

    def test_first_kitchen_request(self):
        stamp = 1795369620.998
        text = "Can you switch speakers kitchen"
        self.speech(text=text, stamp=stamp)
        _, _, start, end = self.read(text, stamp + 2.494)
        # H Chat stored recognition at 17:46:58Z; the spoken words can be earlier.
        self.assertLessEqual(start, 1795369617)
        self.assertLessEqual(1795369618, end)
        self.assertLessEqual(end - start, 7)

    def test_close_and_wrong_thread(self):
        self.speech()
        with self.assertRaisesRegex(ValueError,"noLiveUserFrame"):self.read(thread=str(uuid.uuid4()))
        self.append("realtime_item",{"type":"realtime_session_closed","realtime_session_id":self.session})
        self.speech(stamp=102)
        with self.assertRaisesRegex(ValueError,"noLiveUserFrame"):self.read()

    def test_overlapping_repeat(self):
        self.speech(stamp=98,frame=str(uuid.uuid4()))
        self.speech()
        with self.assertRaisesRegex(ValueError,"overlappingRepeat"):self.read()

    def test_mixed_pause_after_explicit_play(self):
        self.speech("Play video", stamp=1795389037.393, frame=str(uuid.uuid4()))
        mixed = "Any updates Pause video"
        stamp = 1795389041.885
        self.speech(mixed, stamp=stamp)
        _, _, start, through = command.user_frame(self.path, self.thread, mixed, stamp + 1, "pauseVideoPhrase")
        self.assertLessEqual(start, 1795389038.6439228)  # confirmed H Chat pause
        self.assertGreater(start, 1795389031.119021)     # distinct earlier play
        self.assertGreaterEqual(start, 1795389037.393)
        self.assertLessEqual(through - start, 7)
        # A mismatched requested action must not widen the range.
        result = command.user_frame(self.path, self.thread, mixed, stamp + 1, "pauseMusicPhrase")
        self.assertGreater(result[2], 1795389038.6439228)

    def test_mixed_repetition_is_uncertain(self):
        self.speech("Pause the video", stamp=97, frame=str(uuid.uuid4()))
        self.speech("Any updates pause video", stamp=100)
        with self.assertRaisesRegex(ValueError, "overlappingRepeat"):
            command.user_frame(self.path, self.thread, "Any updates pause video", 101, "pauseVideoPhrase")

    def test_order_and_neighbor(self):
        self.speech(text="Show Codex",stamp=97,frame=str(uuid.uuid4()))
        self.speech()
        self.assertEqual(self.read()[2],98.5)
        self.speech(stamp=99,frame=str(uuid.uuid4()))
        with self.assertRaisesRegex(ValueError,"outOfOrderUserFrame"):self.read()

    def delegation(self, text, history="assistant: Play video", role="user"):
        self.append("response_item", {"type": "message", "role": role, "content": [{"type": "input_text",
            "text": f"<realtime_delegation>\n<input>{text}</input>\n"
                    f"<transcript_delta>{history}</transcript_delta>\n</realtime_delegation>"}]})

    def pieces(self, texts, stamps):
        ids = [str(uuid.uuid4()) for _ in texts]
        for text, stamp, frame in zip(texts, stamps, ids):
            self.speech(text, stamp, frame)
        return ids

    def invoke(self, text, now, claim=False, action="silenceSpeakers"):
        output = io.StringIO()
        argv = ["hchat-command.py", "--thread", self.thread, "--utterance", text, "--action", action]
        if claim:
            argv.append("--claim")
        replies = [mock.Mock(stdout="1\n"), mock.Mock(stdout="confirmed\n")]
        with mock.patch.object(command, "installed_app", return_value=Path("/Applications/Hey Mac.app")), \
             mock.patch.object(command, "rollout", return_value=self.path), \
             mock.patch.object(command.time, "time", return_value=now), \
             mock.patch.object(command.subprocess, "run", side_effect=replies) as native, \
             mock.patch("sys.argv", argv), contextlib.redirect_stdout(output):
            code = command.main()
        return code, json.loads(output.getvalue()), native

    def test_observed_three_fragment_delegation_is_bound_not_action_permission(self):
        # Observed 2026-11-27 shape; fixture IDs are synthetic, clocks/words are retained.
        # Found and fixed by GPT-6.1 Sol.
        text = "Pause the video before you reply. Play video. What's your name? My name... Mute chat"
        stamps = [1795741215.133, 1795741215.345, 1795741221.062]
        ids = self.pieces([" Pause the", " video before you reply. Play video. What's your name? My name... Mute", " chat"], stamps)
        self.delegation(text)
        bound = command.user_binding(self.path, self.thread, text, 1795741222.893, "silenceSpeakers")
        self.assertEqual([f.id for f in bound.frames], ids)
        self.assertEqual([f.stamp for f in bound.frames], stamps)
        self.assertEqual(bound.frame, ids[-1])
        self.assertLessEqual(bound.end - bound.start, 7)
        self.assertFalse(bound.claim_eligible)
        code, result, native = self.invoke(text, 1795741222.893, claim=True)
        self.assertEqual((code, result["reason"]), (1, "ambiguousSplitUtterance"))
        native.assert_not_called()

    def test_split_native_check_keeps_existing_wire_and_frame_metadata(self):
        ids = self.pieces(["Mute", " chat"], [100, 101])
        self.delegation("Mute chat")
        code, result, native = self.invoke("Mute chat", 102)
        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "confirmed")  # Inert native reply, not a real mute.
        self.assertEqual([f["id"] for f in result["frames"]], ids)
        args = native.call_args_list[1].args[0]
        self.assertEqual(args[1:5], ["--voice-command-receipt", self.thread, self.session, ids[-1]])
        self.assertEqual(args[-1], "check")
        self.assertLessEqual(float(args[6]) - float(args[5]), 7)

    def test_short_unique_split_with_previous_boundary_can_request_single_claim(self):
        self.speech("Earlier unrelated speech", 90, frame=str(uuid.uuid4()))
        self.pieces(["Mute", " chat"], [100, 101])
        self.delegation("Mute chat")
        code, result, native = self.invoke("Mute chat", 102, claim=True)
        self.assertEqual(code, 0)
        self.assertTrue(result["claim_eligible"])
        self.assertEqual(native.call_args_list[1].args[0][-1], "claim")
        self.assertEqual(native.call_count, 2)

    def test_startup_split_keeps_original_longer_lag_and_is_check_only(self):
        self.pieces(["Mute", " chat"], [100, 101])
        self.delegation("Mute chat")
        bound = command.user_binding(self.path, self.thread, "Mute chat", 102)
        self.assertFalse(bound.claim_eligible)
        self.assertLessEqual(bound.end - bound.start, 7)

    def test_repeated_split_groups_preserve_overlap_veto(self):
        self.pieces(["Mute", " chat"], [97, 98])
        self.delegation("Mute chat")
        self.pieces(["Mute", " chat"], [100, 101])
        self.delegation("Mute chat")
        with self.assertRaisesRegex(ValueError, "overlappingRepeat"):
            command.user_binding(self.path, self.thread, "Mute chat", 102)

    def test_unrelated_middle_fragment_is_not_skipped(self):
        self.pieces(["Mute", "Unrelated speech", " chat"], [99, 100, 101])
        self.delegation("Mute chat")
        with self.assertRaisesRegex(ValueError, "ambiguousUserFrame"):
            command.user_binding(self.path, self.thread, "Mute chat", 102)

    def test_without_authoritative_input_fragments_are_not_joined(self):
        self.pieces(["Mute", " chat"], [100, 101])
        with self.assertRaisesRegex(ValueError, "staleOrDifferent"):
            command.user_binding(self.path, self.thread, "Mute chat", 102)

    def test_assistant_or_history_is_not_delegation_input(self):
        self.pieces(["Mute", " chat"], [100, 101])
        self.delegation("Mute chat", role="assistant")
        with self.assertRaisesRegex(ValueError, "staleOrDifferent"):
            command.user_binding(self.path, self.thread, "Mute chat", 102)
        self.delegation("Something else", history="user: Mute chat")
        with self.assertRaisesRegex(ValueError, "staleOrDifferent"):
            command.user_binding(self.path, self.thread, "Mute chat", 102)

    def test_actual_historical_retries_stay_stale_and_superseded(self):
        self.pieces(["Mute", " chat"], [1795741215.345, 1795741221.062])
        self.delegation("Mute chat")
        self.speech("New unrelated speech", stamp=1795741246.419, frame=str(uuid.uuid4()))
        for now in [1795741264.615, 1795741275.863]:
            with self.subTest(now=now), self.assertRaisesRegex(ValueError, "staleOrDifferent"):
                command.user_binding(self.path, self.thread, "Mute chat", now)

    def test_delegation_does_not_reset_freshness(self):
        self.pieces(["Mute", " chat"], [100, 101])
        self.delegation("Mute chat")
        for now in [99, 141.001]:
            with self.subTest(now=now), self.assertRaisesRegex(ValueError, "staleOrDifferent"):
                command.user_binding(self.path, self.thread, "Mute chat", now)
        self.assertEqual(command.user_binding(self.path, self.thread, "Mute chat", 141).frame,
                         command.user_binding(self.path, self.thread, "Mute chat", 102).frame)

    def test_ascii_curly_and_assistant_interleave_keep_same_input(self):
        ids = self.pieces(["What's", " this?"], [100, 101])
        self.speech("Mute chat", stamp=101.5, role="assistant")
        self.delegation("What's this?", history="assistant: Mute chat")
        bound = command.user_binding(self.path, self.thread, "What’s this?", 102)
        self.assertEqual([f.id for f in bound.frames], ids)

    def test_newer_user_frame_invalidates_even_an_identical_old_group(self):
        self.pieces(["Mute", " chat"], [100, 101])
        self.delegation("Mute chat")
        self.speech("Mute chat", stamp=102, frame=str(uuid.uuid4()))
        with self.assertRaisesRegex(ValueError, "staleOrDifferent"):
            command.user_binding(self.path, self.thread, "Mute chat", 103)

    def test_closed_session_and_wrong_thread_reject_split_input(self):
        self.pieces(["Mute", " chat"], [100, 101])
        self.delegation("Mute chat")
        with self.assertRaisesRegex(ValueError, "noLiveUserFrame"):
            command.user_binding(self.path, str(uuid.uuid4()), "Mute chat", 102)
        self.append("realtime_item", {"type": "realtime_session_closed", "realtime_session_id": self.session})
        with self.assertRaisesRegex(ValueError, "noLiveUserFrame"):
            command.user_binding(self.path, self.thread, "Mute chat", 102)

    def test_cannot_join_sessions_or_cross_unrelated_user_fragment(self):
        self.speech("Mute", 100)
        self.session = str(uuid.uuid4())
        self.speech(" chat", 101, frame=str(uuid.uuid4()))
        self.delegation("Mute chat")
        with self.assertRaisesRegex(ValueError, "ambiguousUserFrame"):
            command.user_binding(self.path, self.thread, "Mute chat", 102)

    def test_nonunique_empty_prefix_and_out_of_order_are_closed(self):
        self.pieces(["", "Mute", " chat"], [99, 100, 101])
        self.delegation("Mute chat")
        with self.assertRaisesRegex(ValueError, "ambiguousUserFrame"):
            command.user_binding(self.path, self.thread, "Mute chat", 102)
        self.path.write_text("")
        self.append("session_meta", {"id": self.thread})
        self.pieces(["Mute", " chat"], [101, 100])
        self.delegation("Mute chat")
        with self.assertRaisesRegex(ValueError, "outOfOrderUserFrame"):
            command.user_binding(self.path, self.thread, "Mute chat", 102)

    def test_repeated_or_opposing_media_directions_never_claim(self):
        for text in ["Pause video. Play video", "Play video. Play video"]:
            self.path.write_text("")
            self.append("session_meta", {"id": self.thread})
            left, right = text.split(". ")
            self.pieces([left, " " + right], [100, 101])
            self.delegation(text)
            code, result, native = self.invoke(text, 102, claim=True, action="playVideoPhrase")
            expected = "overlappingRepeat" if left == right else "ambiguousSplitUtterance"
            self.assertEqual((code, result["reason"]), (1, expected))
            native.assert_not_called()

    def test_single_direction_is_not_double_counted(self):
        for text in ["Pause video", "Play the music"]:
            self.assertFalse(command.repeated_media(command.words(text)))

    def test_same_id_new_revision_cannot_revive_a_delegation(self):
        ids = self.pieces(["Mute", " chat"], [100, 101])
        self.delegation("Mute chat")
        self.speech(" chat", 102, frame=ids[-1])
        with self.assertRaisesRegex(ValueError, "staleOrDifferent"):
            command.user_binding(self.path, self.thread, "Mute chat", 103)

    def test_close_id_case_does_not_hide_closed_session(self):
        self.pieces(["Mute", " chat"], [100, 101])
        self.delegation("Mute chat")
        self.append("realtime_item", {"type": "realtime_session_closed", "realtime_session_id": self.session.upper()})
        with self.assertRaisesRegex(ValueError, "noLiveUserFrame"):
            command.user_binding(self.path, self.thread, "Mute chat", 102)

    def test_repeated_fragments_and_tied_clocks_are_uncertain(self):
        for texts, stamps, expected in [(["Mute", "Mute"], [100, 101], "overlappingRepeat"),
                                       (["Mute", " chat"], [100, 100], "outOfOrderUserFrame")]:
            self.path.write_text("")
            self.append("session_meta", {"id": self.thread})
            self.pieces(texts, stamps)
            self.delegation(" ".join(texts))
            with self.assertRaisesRegex(ValueError, expected):
                command.user_binding(self.path, self.thread, " ".join(texts), 102)

    def test_boolean_or_nonfinite_observation_is_not_a_clock(self):
        for stamp in (True, float("inf"), float("nan")):
            self.path.write_text("")
            self.append("session_meta", {"id": self.thread})
            self.append("realtime_item", {"type": "frame", "id": self.frame,
                "realtime_session_id": self.session, "observed_at_ms": stamp,
                "channels": {"voice_transcript": {"role": "user", "text": "Mute chat"}}})
            with self.assertRaisesRegex(ValueError, "invalidUserFrame"):
                command.user_binding(self.path, self.thread, "Mute chat", 102)

    def test_fragment_retention_limit_is_finite_and_does_not_drop_words(self):
        for size in (64, 65):
            self.path.write_text("")
            self.append("session_meta", {"id": self.thread})
            texts = [f"word{i}" for i in range(size)]
            ids = self.pieces(texts, [100 + i / 10 for i in range(size)])
            text = " ".join(texts)
            self.delegation(text)
            if size == 64:
                bound = command.user_binding(self.path, self.thread, text, 107)
                self.assertEqual([f.id for f in bound.frames], ids)
                self.assertFalse(bound.claim_eligible)
            else:
                with self.assertRaisesRegex(ValueError, "ambiguousUserFrame"):
                    command.user_binding(self.path, self.thread, text, 107)

    def segment(self, text="Pause the video", role="user", session=None):
        # Current Codex shape: outer persistence time is deliberately not a speech clock.
        self.append("realtime_item", {"type": "transcript_segment", "id": str(uuid.uuid4()),
                    "realtime_session_id": session or self.session, "role": role, "text": text,
                    "observed_at_ms": 100000})  # Even this field cannot promote a segment to a frame.

    def start(self, session=None):
        self.append("realtime_item", {"type": "realtime_session_started",
                    "realtime_session_id": session or self.session})

    def assert_clock_unavailable(self, claim=False):
        code, result, native = self.invoke("Pause the video", 102, claim=claim, action="pauseVideoPhrase")
        self.assertEqual((code, result["status"], result["reason"]),
                         (1, "unavailable", "noAuthoritativeFrameClock"))
        native.assert_not_called()  # Native check can bind a frame; diagnostics must not call it.

    def test_current_segment_has_no_authoritative_frame_clock(self):
        self.start()
        self.segment()
        self.assert_clock_unavailable()
        self.assert_clock_unavailable(claim=True)

    def test_new_segment_cannot_reuse_an_identical_legacy_frame(self):
        self.speech()
        self.segment()
        self.delegation("Pause the video")
        self.assert_clock_unavailable()
        self.assert_clock_unavailable(claim=True)

    def test_new_session_invalidates_old_frame_without_close(self):
        self.speech()
        self.session = str(uuid.uuid4())
        self.start()
        code, result, native = self.invoke("Pause the video", 102)
        self.assertEqual((code, result["reason"]), (1, "noLiveUserFrame"))
        native.assert_not_called()
        self.segment()
        self.assert_clock_unavailable()

    def test_delayed_old_frame_cannot_replace_current_segment(self):
        old_session = self.session
        self.speech()
        self.session = str(uuid.uuid4())
        self.start()
        self.segment()
        self.append("realtime_item", {"type": "frame", "id": str(uuid.uuid4()),
                    "realtime_session_id": old_session, "observed_at_ms": 101000,
                    "channels": {"voice_transcript": {"role": "user", "text": "Pause the video"}}})
        self.assert_clock_unavailable()

    def test_closed_segment_is_not_current_intent(self):
        self.start()
        self.segment()
        self.append("realtime_item", {"type": "realtime_session_closed", "realtime_session_id": self.session})
        code, result, native = self.invoke("Pause the video", 102)
        self.assertEqual((code, result["reason"]), (1, "noLiveUserFrame"))
        native.assert_not_called()

    def test_assistant_segment_does_not_create_or_replace_user_intent(self):
        self.speech()
        self.segment("Play video", role="assistant")
        self.assertEqual(self.read(), (self.session, self.frame, 95, 102))

    def test_later_real_frame_restores_legacy_binding_after_segment(self):
        self.start()
        self.segment("Earlier speech")
        self.speech()
        self.assertEqual(self.read(), (self.session, self.frame, 95, 102))

    def test_segment_from_old_closed_session_cannot_mask_current_frame(self):
        old_session = str(uuid.uuid4())
        self.append("realtime_item", {"type": "realtime_session_closed", "realtime_session_id": old_session})
        self.start()
        self.speech()
        self.segment(session=old_session)
        self.assertEqual(self.read(), (self.session, self.frame, 95, 102))

    def test_different_unclosed_segment_invalidates_older_started_frame(self):
        self.start()
        self.speech()
        self.segment(session=str(uuid.uuid4()))  # No close/start pair was retained.
        self.assert_clock_unavailable()

    def test_delayed_other_frame_cannot_repair_an_unstarted_segment(self):
        old_session = self.session
        self.speech()
        self.session = str(uuid.uuid4())
        self.segment()
        self.append("realtime_item", {"type": "frame", "id": str(uuid.uuid4()),
                    "realtime_session_id": old_session, "observed_at_ms": 101000,
                    "channels": {"voice_transcript": {"role": "user", "text": "Pause the video"}}})
        self.assert_clock_unavailable()

    def test_mixed_session_never_reuses_discarded_frame_or_neighbor(self):
        for stamp, reused_id, duplicate_start in [(100, True, False), (99, False, False),
                                                   (101, True, False), (101, False, False),
                                                   (101, False, True)]:
            with self.subTest(stamp=stamp, reused_id=reused_id, duplicate_start=duplicate_start):
                self.path.write_text("")
                self.append("session_meta", {"id": self.thread})
                self.start()
                self.speech()
                self.segment()
                if duplicate_start:
                    self.start()
                self.speech(stamp=stamp, frame=self.frame if reused_id else str(uuid.uuid4()))
                self.assert_clock_unavailable()
                self.assert_clock_unavailable(claim=True)

    def test_first_repeated_start_preserves_real_neighbor_boundary(self):
        self.start()
        self.speech(stamp=100)
        self.start()
        self.speech(stamp=101, frame=str(uuid.uuid4()))
        with self.assertRaisesRegex(ValueError, "overlappingRepeat"):
            self.read(now=102)

    def test_genuinely_new_session_can_use_real_frame_after_mixed_refusal(self):
        self.start()
        self.speech()
        self.segment()
        self.session, self.frame = str(uuid.uuid4()), str(uuid.uuid4())
        self.start()
        self.speech(stamp=101)
        self.assertEqual(self.read(now=102), (self.session, self.frame, 96, 103))

    def test_delayed_mixed_session_start_and_frame_do_not_replace_new_call(self):
        old_session = self.session
        self.start()
        self.speech()
        self.segment()
        self.session, self.frame = str(uuid.uuid4()), str(uuid.uuid4())
        self.start()
        self.start(session=old_session)
        self.append("realtime_item", {"type": "frame", "id": str(uuid.uuid4()),
                    "realtime_session_id": old_session, "observed_at_ms": 102000,
                    "channels": {"voice_transcript": {"role": "user", "text": "Pause the video"}}})
        self.speech(stamp=101)
        self.assertEqual(self.read(now=103), (self.session, self.frame, 96, 103))

    def test_unknown_session_segment_never_revives_interrupted_legacy_call(self):
        self.speech()
        self.segment(session=str(uuid.uuid4()))
        self.start()  # Delayed start of the interrupted legacy call.
        self.segment()
        self.speech(stamp=101, frame=str(uuid.uuid4()))
        self.assert_clock_unavailable()

    def test_recovered_new_session_cannot_revive_prior_unstarted_frame(self):
        old_session, old_frame = self.session, self.frame
        self.speech()
        self.session, self.frame = str(uuid.uuid4()), str(uuid.uuid4())
        self.segment()
        self.speech(stamp=101)
        self.append("realtime_item", {"type": "frame", "id": old_frame,
                    "realtime_session_id": old_session, "observed_at_ms": 100000,
                    "channels": {"voice_transcript": {"role": "user", "text": "Pause the video"}}})
        # B's first genuine canonical frame stays current; A's delayed frame is quarantined.
        self.assertEqual(self.read(now=102), (self.session, self.frame, 96, 103))

    def test_first_start_after_segment_binds_session_without_clearing_history(self):
        self.segment()
        self.start()
        self.speech()
        self.append("realtime_item", {"type": "frame", "id": str(uuid.uuid4()),
                    "realtime_session_id": str(uuid.uuid4()), "observed_at_ms": 101000,
                    "channels": {"voice_transcript": {"role": "user", "text": "Pause the video"}}})
        self.assertEqual(self.read(), (self.session, self.frame, 95, 102))

    def test_recovered_canonical_session_rejects_delayed_segment_only_call(self):
        old_session = self.session
        self.segment()
        self.session, self.frame = str(uuid.uuid4()), str(uuid.uuid4())
        self.segment()
        self.speech(stamp=101)
        self.append("realtime_item", {"type": "frame", "id": str(uuid.uuid4()),
                    "realtime_session_id": old_session, "observed_at_ms": 100000,
                    "channels": {"voice_transcript": {"role": "user", "text": "Pause the video"}}})
        self.assertEqual(self.read(now=102), (self.session, self.frame, 96, 103))


if __name__ == "__main__":
    unittest.main()
