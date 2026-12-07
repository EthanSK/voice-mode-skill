"""Inert switch-output regression tests; run with python3 scripts/test_switch_output.py.

Extends the existing 20 cases, including the bounded final-verification budget. Every
subprocess is forbidden; HELPER_UNDER_TEST supports a private candidate path.
"""
import importlib.util
import contextlib
import io
import json
import os
import tempfile
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("audio", Path(os.environ.get("HELPER_UNDER_TEST", str(Path(__file__).with_name("switch-output.py")))))
audio = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audio)
# Synthetic identities only; tests never use the installer's device configuration.
audio.ADDRESS = "02-00-00-00-00-01"
audio.BLUETOOTH_ADDRESSES = {
    audio.SOUNDCORE: audio.ADDRESS,
    audio.SONOS: "02-00-00-00-00-02",
    audio.BOSE: "02-00-00-00-00-03",
}


def device(name, uid, identifier):
    return {"name": name, "uid": uid, "id": str(identifier)}


class FakeRouter(audio.Router):
    def __init__(self):
        super().__init__(1)
        self.mic = device("External microphone", "external-mic", 1)
        self.builtin = device("MacBook Pro Microphone", "BuiltInMicrophoneDevice", 2)
        self.speakers = device("MacBook Pro Speakers", "builtin-speaker", 3)
        self.target = device(audio.SOUNDCORE, audio.ADDRESS.upper() + ":output", 4)
        self.speaker_mic = device(audio.SOUNDCORE, "speaker-input", 5)
        self.inputs = [self.mic, self.builtin, self.speaker_mic]
        self.outputs = [self.speakers, self.target]
        self.selected = {"input": self.mic, "output": self.speakers, "system": self.speakers}
        self.calls = []
        self.fail_switch = False
        self.fail_connect = False
        self.missing_mic = False
        self.refuse_restore = False

    def devices(self, kind, current=False):
        return [self.selected[kind]] if current else self.inputs if kind == "input" else self.outputs

    def select(self, kind, target):
        self.calls.append((kind, target["uid"]))
        if kind == "output":
            self.selected["input"] = self.speaker_mic
            self.selected["system"] = self.target
            if self.missing_mic:
                self.inputs.remove(self.mic)
            if self.fail_switch:
                raise audio.RoutingError("switch failed after input changed")
        if not (kind == "input" and self.refuse_restore):
            self.selected[kind] = target

    def run(self, argv):
        self.calls.append(argv)
        if "--is-connected" in argv:
            return "0"
        if "--connect" in argv:
            self.selected["input"] = self.speaker_mic
            if self.fail_connect:
                raise audio.RoutingError("connection timeout")
            self.outputs.append(self.target)
            return ""
        raise AssertionError(argv)


class RoutingTests(unittest.TestCase):
    def test_kitchen_and_sonos_aliases_select_new_speaker(self):
        for alias in ("Kitchen", "Kitchen Speaker", "Kitchen Speakers", " Sonos "):
            with self.subTest(alias=alias):
                self.assertEqual(audio.resolve_target(alias), audio.SONOS)
        self.assertEqual(audio.resolve_target("Soundcore"), audio.SOUNDCORE)

    def test_disconnected_sonos_uses_its_own_bluetooth_address(self):
        router = FakeRouter()
        router.target = device(audio.SONOS, "02-00-00-00-00-02:output", 6)
        result = router.switch(audio.resolve_target("Sonos"), False)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["output"], audio.SONOS)
        self.assertEqual(result["input"], router.mic["name"])
        self.assertIn([router.bluetooth, "--connect", "02-00-00-00-00-02"], router.calls)

    def test_restores_actual_external_input_and_alert_output(self):
        router = FakeRouter()
        result = router.switch(audio.SOUNDCORE, False)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["input"], "External microphone")
        self.assertEqual(router.selected["system"], router.speakers)
        self.assertEqual(len(router.calls), 3)

    def test_already_selected_is_no_op(self):
        router = FakeRouter()
        router.selected["output"] = router.target
        self.assertEqual(router.switch(audio.SOUNDCORE, False)["status"], "ok")
        self.assertEqual(router.calls, [])

    def test_dry_run_never_mutates_even_when_disconnected(self):
        router = FakeRouter()
        router.outputs.remove(router.target)
        result = router.switch(audio.SOUNDCORE, True)
        self.assertTrue(result["would_connect"])
        self.assertEqual(router.calls, [])

    def test_unavailable_default_does_not_choose_builtin(self):
        router = FakeRouter()
        result = router.switch(audio.DEFAULT, False)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(router.calls, [])
        self.assertEqual(router.selected["output"], router.speakers)

    def test_connects_only_exact_address_then_recovers_input(self):
        router = FakeRouter()
        router.outputs.remove(router.target)
        result = router.switch(audio.SOUNDCORE, False)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(router.calls[1], [router.bluetooth, "--connect", audio.ADDRESS])
        self.assertEqual(result["input"], "External microphone")

    def test_recovers_input_after_failed_connect(self):
        router = FakeRouter()
        router.outputs.remove(router.target)
        router.fail_connect = True
        result = router.switch(audio.SOUNDCORE, False)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["input"], "External microphone")

    def test_recovers_after_partial_switch_failure(self):
        router = FakeRouter()
        router.fail_switch = True
        result = router.switch(audio.SOUNDCORE, False)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["input"], "External microphone")
        self.assertEqual(router.selected["system"], router.speakers)

    def test_reports_fallback_only_when_saved_input_disappears(self):
        router = FakeRouter()
        router.missing_mic = True
        result = router.switch(audio.SOUNDCORE, False)
        self.assertEqual(result["input"], router.builtin["name"])
        self.assertEqual(len(result["warnings"]), 1)
        self.assertEqual(result["status"], "failed")
        self.assertTrue(result["output_verified"])

    def test_failed_input_restoration_is_failure(self):
        router = FakeRouter()
        router.refuse_restore = True
        self.assertEqual(router.switch(audio.SOUNDCORE, False)["status"], "failed")

    def test_wrong_soundcore_address_is_rejected(self):
        router = FakeRouter()
        router.target["uid"] = "different-device:output"
        self.assertEqual(router.switch(audio.SOUNDCORE, False)["status"], "failed")
        self.assertEqual(router.calls, [])

    def test_ambiguous_name_is_rejected_before_switch(self):
        router = FakeRouter()
        router.outputs.append(dict(router.target))
        with self.assertRaises(audio.RoutingError):
            router.switch(audio.SOUNDCORE, False)
        self.assertEqual(router.calls, [])

    def test_include_system_selects_both_outputs(self):
        router = FakeRouter()
        result = router.switch(audio.SOUNDCORE, False, include_system=True)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(router.selected["system"], router.target)
        self.assertEqual(result["input"], "External microphone")

    def test_include_system_failure_recovers_original_alert_output(self):
        router = FakeRouter()
        router.fail_switch = True
        result = router.switch(audio.SOUNDCORE, False, include_system=True)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(router.selected["system"], router.speakers)
        self.assertEqual(result["input"], "External microphone")

    def test_keeps_new_non_speaker_microphone_choice(self):
        router = FakeRouter()
        original_select = router.select
        def select(kind, target):
            original_select(kind, target)
            if kind == "output":
                router.selected["input"] = router.builtin
        router.select = select
        result = router.switch(audio.SOUNDCORE, False)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["input"], router.builtin["name"])
        self.assertIn("Kept microphone", result["warnings"][0])
        self.assertTrue(result["output_verified"])
        self.assertFalse(any(kind == "input" for kind, uid in router.calls))

    def test_bose_alias_and_identity(self):
        router = FakeRouter()
        router.target = device(audio.BOSE, audio.BLUETOOTH_ADDRESSES[audio.BOSE].upper() + ":output", 4)
        router.outputs = [router.speakers, router.target]
        self.assertEqual(audio.resolve_target("bose"), audio.BOSE)
        self.assertEqual(router.switch(audio.BOSE, False)["status"], "ok")

    def test_selection_uses_stable_uid_in_setter_process(self):
        router = audio.Router(1)
        with patch.object(router, "run", return_value="") as run:
            router.select("input", device("Mic", "StableMicUID", 83))
            self.assertEqual(run.call_args.args[0], [router.audio, "-t", "input", "-u", "StableMicUID"])

    def test_failed_restoration_reports_failure_without_retry(self):
        router = FakeRouter()
        original_select = router.select
        input_attempts = 0
        def select(kind, target):
            nonlocal input_attempts
            if kind == "input":
                input_attempts += 1
                if input_attempts == 1:
                    return
            original_select(kind, target)
        router.select = select
        result = router.switch(audio.SOUNDCORE, False)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(input_attempts, 1)

    def test_paired_takeover_and_explicit_same_headset_choice_are_unconfirmed(self):
        for cause in ("automatic takeover", "explicit concurrent same-headset choice"):
            with self.subTest(cause=cause):
                router = FakeRouter()
                router.target = device("Example Bluetooth Headset", "headset:output", 10)
                headset_input = device("Example Bluetooth Headset", "headset:input", 11)
                router.outputs = [router.speakers, router.target]
                router.inputs.append(headset_input)
                original_select = router.select
                def select(kind, target):
                    original_select(kind, target)
                    if kind == "output":
                        router.selected["input"] = headset_input
                router.select = select
                result = router.switch(router.target["name"], False)
                self.assertEqual(result["status"], "failed")
                self.assertEqual(result["input"], headset_input["name"])
                self.assertEqual(result["output"], router.target["name"])
                self.assertTrue(result["output_verified"])
                self.assertIn("Microphone verification failed", result["errors"][0])
                self.assertFalse(any(kind == "input" for kind, uid in router.calls))

    def test_same_output_name_with_wrong_uid_is_not_verified(self):
        router = FakeRouter()
        original_select = router.select
        def select(kind, target):
            original_select(kind, target)
            if kind == "output":
                router.selected["output"] = device(target["name"], "different-output-uid", 17)
        router.select = select
        result = router.switch(audio.SOUNDCORE, False)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["output"], router.target["name"])
        self.assertFalse(result["output_verified"])
        self.assertEqual(result["input"], router.mic["name"])

    def test_ordinary_choice_after_restore_is_unconfirmed_without_retry(self):
        router = FakeRouter()
        original_select = router.select
        def select(kind, target):
            original_select(kind, target)
            if kind == "input":
                router.selected["input"] = router.builtin
        router.select = select
        result = router.switch(audio.SOUNDCORE, False)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["input"], router.builtin["name"])
        self.assertTrue(result["output_verified"])
        self.assertEqual(sum(kind == "input" for kind, uid in router.calls), 1)

    def test_cli_returns_failure_when_microphone_preservation_is_unconfirmed(self):
        router = FakeRouter()
        original_select = router.select
        def select(kind, target):
            original_select(kind, target)
            if kind == "output":
                router.selected["input"] = router.builtin
        router.select = select
        output = io.StringIO()
        with tempfile.TemporaryDirectory() as temporary, \
                patch.object(audio.tempfile, "gettempdir", return_value=temporary), \
                patch.object(audio, "Router", return_value=router), \
                patch.object(audio, "load_local_configuration"), \
                patch.object(audio.sys, "argv", ["switch-output.py", "soundcore"]), \
                contextlib.redirect_stdout(output):
            self.assertEqual(audio.main(), 1)
        result = json.loads(output.getvalue())
        self.assertEqual(result["status"], "failed")
        self.assertTrue(result["output_verified"])
        self.assertFalse(any(kind == "input" for kind, uid in router.calls))

    def test_already_preserved_routes_leave_budget_for_final_verification(self):
        # Real incident: output write succeeded, then final output read timed out.
        # Simulate process-read cost without sleeping or touching an audio device.
        clock = [100.0]
        with patch.object(audio.time, "monotonic", side_effect=lambda: clock[0]):
            class MeasuredRouter(FakeRouter):
                def __init__(self):
                    super().__init__()
                    self.deadline = clock[0] + 10
                    self.reads = []
                def current(self, kind):
                    if clock[0] + 0.65 > self.deadline:
                        raise audio.RoutingError("Final verification deadline exhausted")
                    clock[0] += 0.65
                    self.reads.append(kind)
                    return self.selected[kind]
                def select(self, kind, target):
                    self.calls.append((kind, target["uid"]))
                    self.selected[kind] = target
            router = MeasuredRouter()
            result = router.switch(audio.SOUNDCORE, False)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["output"], audio.SOUNDCORE)
        self.assertEqual(result["input"], "External microphone")
        self.assertEqual(router.calls, [("output", router.target["uid"])])
        self.assertEqual(router.reads[-3:], ["output", "input", "system"])
        self.assertEqual(len(router.reads), 8)  # 3 admission + 2 preservation + 3 fresh final

    def test_real_subprocess_timeout_is_bounded(self):
        router = audio.Router(1)
        with patch.object(audio.subprocess, "run", side_effect=subprocess.TimeoutExpired("x", 1)) as run:
            with self.assertRaises(audio.RoutingError):
                router.run(["x"])
            self.assertLessEqual(run.call_args.kwargs["timeout"], 1)


class LocalConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.original = (audio.SOUNDCORE, audio.SONOS, audio.DEFAULT, audio.BOSE,
                         audio.BLUETOOTH_ADDRESSES, audio.ADDRESS)

    def tearDown(self):
        (audio.SOUNDCORE, audio.SONOS, audio.DEFAULT, audio.BOSE,
         audio.BLUETOOTH_ADDRESSES, audio.ADDRESS) = self.original

    def test_missing_configuration_has_no_personal_addresses(self):
        with tempfile.TemporaryDirectory() as temporary:
            audio.load_local_configuration(Path(temporary) / "absent.json")
        self.assertEqual(audio.BLUETOOTH_ADDRESSES, {})
        self.assertEqual(audio.resolve_target("Kitchen"), "Kitchen speaker")

    def test_configuration_preserves_aliases_and_exact_device_identity(self):
        with tempfile.TemporaryDirectory() as temporary:
            config = Path(temporary) / "audio.json"
            config.write_text(json.dumps({
                "devices": {"sonos": "My kitchen speaker"},
                "bluetooth_addresses": {"My kitchen speaker": "02:00:00:00:00:02"}
            }))
            audio.load_local_configuration(config)
        self.assertEqual(audio.resolve_target("Kitchen"), "My kitchen speaker")
        self.assertEqual(audio.BLUETOOTH_ADDRESSES["My kitchen speaker"], "02-00-00-00-00-02")

    def test_invalid_configuration_fails_before_router_creation(self):
        for data in ([], {"devices": {"typo": "Speaker"}},
                     {"bluetooth_addresses": {"Speaker": "invalid"}}):
            with self.subTest(data=data), tempfile.TemporaryDirectory() as temporary:
                config = Path(temporary) / "audio.json"
                config.write_text(json.dumps(data))
                output = io.StringIO()
                with patch.object(audio.sys, "argv", ["switch-output.py", "soundcore", "--config", str(config)]), \
                        patch.object(audio, "Router") as router, contextlib.redirect_stdout(output):
                    self.assertEqual(audio.main(), 1)
                    router.assert_not_called()
                self.assertEqual(json.loads(output.getvalue())["status"], "failed")


if __name__ == "__main__":
    with patch.object(subprocess, "run", side_effect=AssertionError("Live subprocess forbidden")):
        unittest.main()
