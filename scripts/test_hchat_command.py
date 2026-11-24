"""Data-only tests for identifying a current user utterance in a live Voice rollout."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import uuid

spec = importlib.util.spec_from_file_location("hchat_command", Path(__file__).with_name("hchat-command.py"))
command = importlib.util.module_from_spec(spec)
spec.loader.exec_module(command)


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


if __name__ == "__main__":
    unittest.main()
