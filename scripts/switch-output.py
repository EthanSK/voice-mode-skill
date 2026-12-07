#!/usr/bin/env python3
"""Switch Mac output quickly while preserving input.

Uses installed native-routing CLIs, never pairs devices or changes volume. Python's
standard-library process timeouts keep a disconnected speaker from hanging a call.
"""
from __future__ import annotations

import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Any

DEFAULT_DEVICES = {
    "soundcore": "Soundcore speaker",
    "sonos": "Kitchen speaker",
    "default": "Default output",
    "bose": "Bose speaker",
}
SOUNDCORE, SONOS, DEFAULT, BOSE = (DEFAULT_DEVICES[k] for k in ("soundcore", "sonos", "default", "bose"))
BLUETOOTH_ADDRESSES: dict[str, str] = {}
ADDRESS = ""


def resolve_target(value: str) -> str:
    # Ethan calls the new Sonos “Kitchen” or “Sonos”. Soundcore keeps its own name.
    return {
        "kitchen": SONOS,
        "kitchen speaker": SONOS,
        "kitchen speakers": SONOS,
        "sonos": SONOS,
        "soundcore": SOUNDCORE,
        "default": DEFAULT,
        "scarlett": DEFAULT,
        "bose": BOSE,
    }.get(value.strip().casefold(), value)


class RoutingError(Exception):
    pass


def load_local_configuration(path: Path | None = None) -> None:
    """Read personal device identities outside the shareable repository."""
    global SOUNDCORE, SONOS, DEFAULT, BOSE, BLUETOOTH_ADDRESSES, ADDRESS
    path = path or Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "state/live-voice-mode/audio-output.json"
    devices = dict(DEFAULT_DEVICES)
    addresses: dict[str, str] = {}
    if path.exists():
        try:
            data = json.loads(path.read_text())
            names = data.get("devices", {})
            raw_addresses = data.get("bluetooth_addresses", {})
            if not isinstance(names, dict) or not isinstance(raw_addresses, dict):
                raise ValueError("invalid configuration")
            if set(names) - set(devices) or any(not isinstance(v, str) or not v.strip() for v in names.values()):
                raise ValueError("invalid device names")
            devices.update(names)
            for name, address in raw_addresses.items():
                if not isinstance(name, str) or not isinstance(address, str) or not re.fullmatch(r"(?:[0-9a-fA-F]{2}[:-]){5}[0-9a-fA-F]{2}", address):
                    raise ValueError("invalid Bluetooth identity")
                addresses[name] = address.lower().replace(":", "-")
        except (OSError, ValueError, TypeError, AttributeError) as error:
            raise RoutingError("Invalid local audio configuration; no routing attempted") from error
    SOUNDCORE, SONOS, DEFAULT, BOSE = (devices[k] for k in ("soundcore", "sonos", "default", "bose"))
    BLUETOOTH_ADDRESSES = addresses
    ADDRESS = addresses.get(SOUNDCORE, "")


class Router:
    def __init__(self, timeout: float) -> None:
        self.deadline = time.monotonic() + timeout
        self.audio = shutil.which("SwitchAudioSource") or "/opt/homebrew/bin/SwitchAudioSource"
        self.bluetooth = shutil.which("blueutil") or "/opt/homebrew/bin/blueutil"

    def run(self, argv: list[str]) -> str:
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise RoutingError("Audio switch timed out")
        try:
            result = subprocess.run(argv, capture_output=True, text=True, timeout=min(remaining, 8), check=False)
        except (OSError, subprocess.TimeoutExpired) as error:
            raise RoutingError(f"{Path(argv[0]).name}: {error}") from error
        if result.returncode:
            raise RoutingError(f"{Path(argv[0]).name}: {result.stderr.strip() or result.stdout.strip() or 'command failed'}")
        return result.stdout.strip()

    def devices(self, kind: str, current: bool = False) -> list[dict[str, Any]]:
        raw = self.run([self.audio, "-c" if current else "-a", "-t", kind, "-f", "json"])
        try:
            devices = [json.loads(line) for line in raw.splitlines() if line.strip()]
            if not devices or any(not all(key in device for key in ("name", "id", "uid")) for device in devices):
                raise ValueError("missing device identity")
            return devices
        except (ValueError, TypeError) as error:
            raise RoutingError(f"Invalid {kind} device response") from error

    def current(self, kind: str) -> dict[str, Any]:
        devices = self.devices(kind, True)
        if len(devices) != 1:
            raise RoutingError(f"Ambiguous current {kind}")
        return devices[0]

    def select(self, kind: str, device: dict[str, Any]) -> None:
        self.run([self.audio, "-t", kind, "-u", str(device["uid"])])

    def find(self, name: str) -> dict[str, Any] | None:
        matches = [d for d in self.devices("output") if d["name"] == name]
        if len(matches) > 1:
            raise RoutingError(f"Multiple outputs named {name}; refusing ambiguous selection")
        return matches[0] if matches else None

    def restore(self, kind: str, saved: dict[str, Any]) -> str | None:
        if self.current(kind)["uid"] == saved["uid"]:
            return None
        devices = self.devices("input" if kind == "input" else "output")
        matches = [d for d in devices if d["uid"] == saved["uid"]]
        fallback = False
        if not matches and kind == "input":
            # Existing voice policy: preserve the actual input, never assume the
            # built-in mic is preferred; use it only if that saved input vanished.
            matches = [d for d in devices if d["uid"] == "BuiltInMicrophoneDevice"]
            fallback = True
        if len(matches) != 1:
            raise RoutingError(f"Cannot restore {kind}: {saved['name']} is unavailable")
        self.select(kind, matches[0])
        current = self.current(kind)
        if current["uid"] == matches[0]["uid"]:
            return f"Saved microphone unavailable; using {matches[0]['name']}" if fallback else None
        if kind == "input" and current["name"] not in BLUETOOTH_ADDRESSES:
            return f"Kept microphone selected during switch: {current['name']}"
        raise RoutingError(f"{kind} restoration did not stick")

    def switch(self, name: str, dry_run: bool, include_system: bool = False) -> dict[str, Any]:
        # Snapshot BEFORE even connecting: Bluetooth connection itself may move input.
        saved_input = self.current("input")
        saved_system = self.current("system")
        previous = self.current("output")
        target = self.find(name)
        address = BLUETOOTH_ADDRESSES.get(name)
        if dry_run:
            return {"status": "dry-run", "target": name, "available": target is not None,
                    "output": previous["name"], "input": saved_input["name"],
                    "would_connect": target is None and address is not None,
                    "system": saved_system["name"], "include_system": include_system}
        errors: list[str] = []
        warnings: list[str] = []
        target_uid = None
        expected_system_uid = saved_system["uid"]
        try:
            if target is None and address:
                connected = self.run([self.bluetooth, "--is-connected", address])
                if connected not in ("0", "1"):
                    raise RoutingError("Invalid Bluetooth connection response")
                if connected == "0":
                    self.run([self.bluetooth, "--connect", address])
                # Wait only for actual CoreAudio enumeration; no fixed settling pause.
                while target is None:
                    target = self.find(name)
            if target is None:
                raise RoutingError(f"Output unavailable: {name}; current output left unchanged")
            if address and target["uid"].lower() != address + ":output":
                raise RoutingError(f"{name} address does not match the verified speaker")
            target_uid = target["uid"]
            if previous["uid"] != target_uid:
                self.select("output", target)
            if include_system and self.current("system")["uid"] != target_uid:
                self.select("system", target)
            if include_system:
                expected_system_uid = target_uid
        except RoutingError as error:
            errors.append(str(error))
        finally:
            # Reserve a separate bounded recovery window even after connection timeout.
            self.deadline = time.monotonic() + 4
            # Keep the existing alert-output behavior unless both outputs were requested.
            if errors:
                expected_system_uid = saved_system["uid"]
            restore_targets = [] if include_system and not errors else [("system", saved_system)]
            restore_targets.append(("input", saved_input))
            for kind, saved in restore_targets:
                try:
                    # Another ordinary input may be a new user choice. Repair known
                    # Bluetooth speaker takeover without undoing that newer choice.
                    current = self.current(kind)
                    # Reuse this read when the route is already preserved. Calling
                    # restore() would immediately repeat it and consume the bounded
                    # recovery budget before the three fresh final verifications.
                    # No write is needed; final readback still detects later changes.
                    if current["uid"] == saved["uid"]:
                        continue
                    if kind == "input" and current["uid"] != saved["uid"] and current["name"] not in BLUETOOTH_ADDRESSES:
                        warnings.append(f"Kept microphone selected during switch: {current['name']}")
                        continue
                    warning = self.restore(kind, saved)
                    if warning:
                        warnings.append(warning)
                except RoutingError as error:
                    errors.append(str(error))
        output = self.current("output")
        microphone = self.current("input")
        output_verified = target_uid is not None and output["uid"] == target_uid
        if target_uid is not None and not output_verified:
            errors.append(f"Output verification failed: {output['name']}")
        system_output = self.current("system")
        if system_output["uid"] != expected_system_uid:
            errors.append("System-alert output verification failed")
        # A retained newer mic or fallback is not proof the saved input survived.
        # Keep its route, but report uncertainty. Found and fixed by GPT-6.1 Sol.
        if microphone["uid"] != saved_input["uid"]:
            errors.append(f"Microphone verification failed: {microphone['name']}")
        return {"status": "failed" if errors else "ok", "output": output["name"],
                "input": microphone["name"], "system": system_output["name"],
                "output_verified": output_verified, "warnings": warnings, "errors": errors}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", help="kitchen, sonos, soundcore, default, scarlett, bose, or exact output name")
    parser.add_argument("--include-system", action="store_true", help="Select the same output for system-alert sounds")
    parser.add_argument("--dry-run", action="store_true", help="Read devices only; do not connect or switch")
    parser.add_argument("--config", type=Path, help="Private local audio configuration JSON")
    parser.add_argument("--timeout", type=float, default=10, help="Switch deadline in seconds (1–30), plus up to 4 seconds recovery")
    args = parser.parse_args()
    if not 1 <= args.timeout <= 30:
        parser.error("timeout must be between 1 and 30 seconds")
    started = time.monotonic()
    try:
        load_local_configuration(args.config)
        name = resolve_target(args.target)
        # One transaction at a time; don't queue stale speaker requests behind a call.
        flags = os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW
        fd = os.open(Path(tempfile.gettempdir()) / f"codex-audio-output-{os.getuid()}.lock", flags, 0o600)
        with os.fdopen(fd, "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            result = Router(args.timeout).switch(name, args.dry_run, args.include_system)
    except (RoutingError, OSError) as error:
        result = {"status": "failed", "errors": [str(error)]}
    result["elapsed_ms"] = round((time.monotonic() - started) * 1000)
    print(json.dumps(result))
    return 1 if result["status"] == "failed" else 0


if __name__ == "__main__":
    sys.exit(main())
