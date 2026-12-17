"""Run python3 scripts/test_voice_startup.py to check local evidence without any app calls. — GPT-6.3 Astra"""
import json
import unittest
from unittest.mock import Mock, patch
from voice_startup import evidence, launch_events, launch_result, speed_tiers


def event(kind, **fields):
    return dict(type="event_msg", timestamp="1970-01-01T00:01:42Z", payload=dict(type=kind, **fields))


class Evidence(unittest.TestCase):
    def setUp(self):
        self.rows = [
            dict(type="session_meta", payload=dict(id="thread")),
            event("realtime_session_started", realtime_session_id="00000000-0000-0000-0000-000000000001"),
            event("transcript_segment", role="user", text="private"),
            event("task_started", turn_attribution=dict(turn_trigger="realtime")),
            event("thread_settings_applied", thread_id="thread", thread_settings=dict(model="auto", service_tier="default")),
        ]
        self.rows[3]["timestamp"] = "1970-01-01T00:03:05Z"

    def read(self, rows):
        return evidence(iter(rows), "thread", 100)

    def test_late_first_turn(self):
        state = self.read(self.rows)
        self.assertEqual(state["tier"], "default")
        self.assertEqual(state["speech"], 1)
        self.assertNotIn("private", str(state))

    def opening(self, tier="default", effort="high"):
        settings = dict(model="gpt-6.3-astra", service_tier=tier, reasoning_effort=effort)
        before = event("thread_settings_applied", thread_id="thread", thread_settings=settings)
        start = event("task_started", turn_id="first", turn_attribution=dict(turn_trigger="realtime"))
        start["timestamp"] = "1970-01-01T00:03:04Z"
        context = dict(type="turn_context", timestamp="1970-01-01T00:03:05Z", payload=dict(turn_id="first"))
        repeat = event("thread_settings_applied", thread_id="thread", thread_settings=settings.copy())
        repeat["timestamp"] = context["timestamp"]
        return self.rows[:3] + [before, start, context, repeat]

    def test_first_turn_restatement_preserves_original_evidence(self):
        for tier in ("default", "priority", "ultrafast"):
            rows = self.opening(tier)
            self.assertEqual(self.read(rows), self.read(rows[:-1]))
            self.assertEqual(self.read(rows)["tier"], tier)

    def test_fast_with_real_effort_changes_still_stops(self):
        rows = self.opening("priority", "medium")

        def selection(effort):
            return self.opening("priority", effort)[3]

        changed = rows[:3] + [selection("xhigh"), selection("high")] + rows[3:]
        for history in (changed + [selection("low")], changed, rows + [selection("low")],
                        rows + [selection("low"), selection("medium")]):
            with self.assertRaises(ValueError):
                self.read(history)

    def test_only_the_matching_opening_copy_is_safe(self):
        for field, value in (("service_tier", "priority"), ("model", "other"),
                             ("reasoning_effort", "low"), ("other_setting", True)):
            rows = self.opening()
            rows[-1]["payload"]["thread_settings"][field] = value
            with self.assertRaises(ValueError):
                self.read(rows)
        rows = self.opening()
        for history in (rows + [rows[-1]], rows[:-2] + [rows[-1]],
                        rows[:-1] + [rows[2], rows[-1]],
                        rows[:-1] + rows[-2:],
                        rows[:-1] + [dict(rows[-1], type="other")],
                        rows[:-1] + [dict(rows[-1], timestamp="1970-01-01T00:03:06Z")],
                        rows[:-2] + [dict(rows[-2], payload=dict(turn_id="other")), rows[-1]],
                        rows[:-1] + [dict(rows[-1], payload=dict(rows[-1]["payload"], thread_id="other"))]):
            with self.assertRaises(ValueError):
                self.read(history)

    def test_opening_copy_does_not_erase_an_attempt(self):
        attempt = event("item_completed", item=dict(type="McpToolCall", tool="set_thread_speed",
                                                    arguments=dict(threadId="thread")))
        rows = self.opening()
        self.assertEqual(self.read(rows + [attempt])["writes"], 1)
        self.assertEqual(self.read(rows[:-2] + [attempt] + rows[-2:])["writes"], 1)

    def test_wrong_existing_reused_ended_and_changed(self):
        for extra in [self.rows[1], self.rows[3], self.rows[4], event("realtime_session_closed")]:
            with self.assertRaises(ValueError):
                self.read(self.rows + [extra])
        self.rows[1]["timestamp"] = "1970-01-02T00:00:00Z"
        with self.assertRaises(ValueError):
            self.read(self.rows)
        with self.assertRaises(ValueError):
            evidence(iter(self.rows), "other", 100)

    def test_unverified_attempts_are_counted(self):
        def action(tool, **args):
            return event("item_completed", item=dict(type="McpToolCall", tool=tool, arguments=args))
        rows = self.rows + [action("set_thread_speed", threadId="other"), action("set_thread_speed", threadId="thread"),
                            action("hchat_run", operation="voice.claimStartup")]
        result = self.read(rows)
        self.assertEqual((result["claims"], result["writes"]), (1, 1))

    def test_only_one_pending_continuation(self):
        read = event("item_completed", item=dict(type="McpToolCall", tool="hchat_read",
                     arguments=dict(operation="voice.startup"),
                     result=dict(structuredContent=dict(receipt=dict(state="confirmed", result=dict(state="pending"))))))
        rows = self.rows + [read, self.rows[3]]
        self.assertEqual(self.read(rows)["turns"], 2)
        with self.assertRaises(ValueError):
            self.read(rows + [self.rows[3]])
        with self.assertRaises(ValueError):
            self.read(rows + [read])
        read["payload"]["item"]["result"]["structuredContent"]["receipt"]["result"]["state"] = "claimed"
        with self.assertRaises(ValueError):
            self.read(self.rows + [read])

    def test_prior_reads_are_retained_even_inside_native_text_wrappers(self):
        for state in ("ready", "finished", "unconfirmed", "unavailable"):
            wrapped = dict(structuredContent=dict(receipt=dict(state="confirmed", result=dict(state=state))))
            item = dict(type="McpToolCall", tool="hchat_read", arguments=dict(operation="voice.startup"),
                        result=dict(content=[dict(type="text", text=json.dumps(wrapped))]))
            self.assertEqual(self.read(self.rows + [event("item_completed", item=item)])["setupStates"], [state])
            item["result"]["content"][0]["text"] = "{"
            with self.assertRaises(ValueError):
                self.read(self.rows + [event("item_completed", item=item)])

    def test_ordinary_or_forked_chats_do_not_qualify(self):
        for rows in (self.rows[:1] + self.rows[2:], self.rows[:3] + [
                event("task_started", turn_attribution=dict(turn_trigger="user")), self.rows[-1]],
                [dict(type="session_meta", payload=dict(id="thread", forked_from_id="old"))] + self.rows[1:]):
            with self.assertRaises(ValueError):
                self.read(rows)

    @patch("voice_startup.time", return_value=110)
    def test_exact_fresh_model_only(self, _clock):
        model = dict(slug="example", additional_speed_tiers=["fast"])
        catalog = dict(fetched_at="1970-01-01T00:01:42Z", models=[model])
        def read():
            return speed_tiers(Mock(read_text=lambda: json.dumps(catalog)), "example")
        self.assertEqual(read(), ["fast"])
        model["additional_speed_tiers"].append("ultrafast")
        self.assertEqual(read(), ["fast", "ultrafast"])
        catalog["models"].append(model)
        self.assertIsNone(read())
        catalog["models"].pop()
        model["slug"] = "example-other"
        self.assertIsNone(read())
        model["slug"] = "example"
        _clock.return_value = 500
        self.assertIsNone(read())

    def test_launch_needs_unambiguous_outcome(self):
        def record(name, **fields):
            return dict(event="voice.model_bar." + name, time="1970-01-01T00:01:37Z", **fields)
        arm = record("armed", sent_wall=97, pid="3")
        cancel = record("after_launch", outcome="physical-input-changed")
        self.assertEqual(launch_result([arm, cancel], 100, "thread")["pid"], "3")
        for rows in [[], [arm], [cancel], [arm,arm,cancel], [arm,record("after_launch",outcome="unconfirmed")],
                     [arm,record("phase",phase="apply",outcome="no-receipt"),cancel]]:
            self.assertIsNone(launch_result(rows, 100, "thread"))

    def test_joined_events_and_exact_read_only_refusal(self):
        def row(name, second, **fields):
            return json.dumps(dict(event="voice." + name, time=f"1970-01-01T00:01:{second:02d}Z", **fields))
        old = row("model_bar.phase", 2, phase="inspect", outcome="inspected")
        joined = old + row("peer.checked", 10, status="inactive")
        arm = row("model_bar.armed", 37, sent_wall=97, pid="3")
        bound = row("reuse.remembered", 43, thread="thread")
        ready = row("model_bar.readiness", 43, gate="ready", identity="active")
        refused = row("model_bar.phase", 46, phase="inspect", outcome="refused", reason="speed-selection-unreadable")
        done = row("model_bar.after_launch", 47, outcome="modelBarUnconfirmed", selected="unverified")
        apply = row("model_bar.phase", 46, phase="apply", outcome="no-receipt")
        def read(*lines):
            return launch_result(launch_events(lines), 100, "thread")
        self.assertEqual(read(joined, arm, bound, ready, refused, done),
                         dict(pid="3", outcome="modelBarUnconfirmed", inspectionRefused=True))
        for phase in (refused + apply, apply + refused, refused + refused, refused.replace("inspect", "verify"),
                      refused.replace("speed-selection-unreadable", "unknown"), apply.replace("no-receipt", "applied")):
            self.assertIsNone(read(arm, bound, ready, phase, done))
        for records in ((arm, bound, done), (arm, refused, done), (arm, bound, refused),
                        (arm, row("reuse.remembered", 43, thread="other"), refused, done),
                        (arm, bound, refused, done.replace("unverified", "fast")),
                        (arm, bound, refused, done, apply), (arm, bound, refused, done, done)):
            self.assertIsNone(read(*records))
        with self.assertRaises(ValueError):
            read(arm, bound, refused + "{", done)


if __name__ == "__main__":
    unittest.main()
