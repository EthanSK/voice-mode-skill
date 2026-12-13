"""Run python3 scripts/test_voice_startup.py to check local evidence without any app calls. — GPT-6.3 Astra"""
import unittest
from voice_startup import evidence, launch_result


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
        read["payload"]["item"]["result"]["structuredContent"]["receipt"]["result"]["state"] = "unconfirmed"
        with self.assertRaises(ValueError):
            self.read(self.rows + [read])

    def test_launch_needs_unambiguous_outcome(self):
        def record(name, **fields):
            return dict(event="voice.model_bar." + name, time="1970-01-01T00:01:37Z", **fields)
        arm = record("armed", sent_wall=97, pid="3")
        cancel = record("after_launch", outcome="physical-input-changed")
        self.assertEqual(launch_result([arm, cancel], 100)["pid"], "3")
        for rows in [[], [arm], [cancel], [arm,arm,cancel], [arm,record("after_launch",outcome="unconfirmed")],
                     [arm,record("phase",phase="apply",outcome="no-receipt"),cancel]]:
            self.assertIsNone(launch_result(rows, 100))


if __name__ == "__main__":
    unittest.main()
