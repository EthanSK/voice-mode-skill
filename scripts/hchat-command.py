#!/usr/bin/env python3
"""Correlate a Voice command with the actual user speech frame and Hey Computer's native receipt."""
import argparse
import datetime
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import time
import uuid
from typing import NamedTuple, Optional, Union

from hey_computer import installed_app

HOME = Path.home() / ".codex"

def words(text):
    return re.findall(r"[^\W_]+", text.casefold())

def rollout(thread):
    # The database path belongs to the current chat; refuse any mismatch in the rollout itself.
    with sqlite3.connect(f"file:{HOME}/state_5.sqlite?mode=ro", uri=True) as db:
        row = db.execute("SELECT rollout_path FROM threads WHERE id=?", (str(thread),)).fetchone()
    if not row or not row[0]:
        raise ValueError("unknownThread")
    return Path(row[0])

OPPOSITE = {"pauseVideoPhrase": "playVideoPhrase", "playVideoPhrase": "pauseVideoPhrase",
            "pauseMusicPhrase": "playMusicPhrase", "playMusicPhrase": "pauseMusicPhrase"}


def media_direction(tokens, *, whole=False):
    """Only distinguish explicit directional phrases. Other speech keeps the narrow window."""
    for noun, suffix in (("video", "VideoPhrase"), ("music", "MusicPhrase")):
        for verb in ("pause", "play"):
            for phrase in ([verb, noun], [verb, "the", noun]):
                if tokens[-len(phrase):] == phrase and (not whole or len(tokens) == len(phrase)):
                    return verb + suffix
    return None


class UserFrame(NamedTuple):
    session: str
    id: str
    stamp: float
    tokens: list[str]


class UserBinding(NamedTuple):
    session: str
    frame: str
    start: float
    end: float
    frames: tuple[UserFrame, ...]
    claim_eligible: bool


def user_frame(path: Path, thread: Union[str, uuid.UUID], utterance: str, now: float,
               action: Optional[str] = None) -> tuple[str, str, float, float]:
    binding = user_binding(path, thread, utterance, now, action)
    return tuple(binding[:4])


def user_binding(path: Path, thread: Union[str, uuid.UUID], utterance: str, now: float,
                 action: Optional[str] = None) -> UserBinding:
    """Bind one fresh utterance without turning recognition into action permission. — GPT-6.1 Sol"""
    session = None
    frames: list[UserFrame] = []
    delegation = None
    previous_delegation = None
    thread_verified = False
    closed = set()
    started_session = None
    segment_without_clock = False
    seen_sessions = set()
    legacy_sessions = set()
    mixed_sessions = set()
    with path.open() as source:
        for line in source:
            if not any(tag in line[:160] for tag in ('"realtime_item"', '"session_meta"', '"response_item"')):
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            item = event.get("payload", {})
            if event["type"] == "session_meta":
                thread_verified = item.get("id") == str(thread)
                continue
            if event["type"] == "response_item":
                expected = delegation_words(item)
                if expected is not None:
                    # A host INPUT can join real user fragments; assistant/history text cannot.
                    # Found and fixed by GPT-6.1 Sol.
                    matches = []
                    remaining = len(expected)
                    for i in range(len(frames) - 1, -1, -1):
                        f = frames[i]
                        count = len(f.tokens)
                        if f.session != frames[-1].session or count > remaining or f.tokens != expected[remaining-count:remaining]:
                            break
                        remaining -= count
                        if remaining == 0:
                            matches.append(tuple(frames[i:]))
                    if delegation and len(delegation[1]) == 1 and matches and delegation[1][0][-1].id != matches[0][-1].id:
                        previous_delegation = delegation
                    delegation = (expected, matches)
                continue
            if event["type"] != "realtime_item":
                continue
            if item.get("type") == "realtime_session_started":
                started = str(uuid.UUID(item["realtime_session_id"]))
                if started in seen_sessions:
                    if started == session and started not in mixed_sessions:
                        started_session = started  # Bind a late first start without clearing its history.
                    continue  # A replayed start cannot erase the same call's ownership history.
                seen_sessions.add(started)
                started_session = started
                session = started_session
                frames = []
                delegation = previous_delegation = None
                segment_without_clock = False
                continue
            if item.get("type") == "realtime_session_closed":
                closed.add(str(uuid.UUID(item["realtime_session_id"])))
            if item.get("type") == "transcript_segment" and item.get("role") == "user":
                segment_session = str(uuid.UUID(item["realtime_session_id"]))
                if segment_session in closed:
                    continue  # A known closed call cannot supply current intent.
                seen_sessions.add(segment_session)
                # An unclocked segment also interrupts an older session if its close/start
                # pair was not retained. Never resurrect that old frame after another call recovers.
                mixed_sessions.update(legacy_sessions)
                # Current segments lack the canonical observed frame/audio clock. Their outer
                # persistence time (or a copied field) cannot authorize native check: even check
                # can bind a supplied frame in H Chat's journal. Invalidate older legacy intent
                # and fail before all native subprocesses. Self-improved — 2026-12-07.
                session = segment_session
                frames = []
                delegation = previous_delegation = None
                segment_without_clock = True
                continue
            voice = item.get("channels", {}).get("voice_transcript", {})
            if item.get("type") == "frame" and voice.get("role") == "user":
                frame_session = str(uuid.UUID(item["realtime_session_id"]))
                if frame_session in mixed_sessions:
                    continue  # The unclocked gap lost its neighbor/occurrence boundary; don't revive it.
                if started_session and frame_session != started_session:
                    continue
                if segment_without_clock and frame_session != session:
                    continue  # An older/different call cannot repair the missing current clock.
                stamp = item.get("observed_at_ms")
                if type(stamp) not in (int, float) or not math.isfinite(stamp) or not isinstance(voice.get("text"), str):
                    raise ValueError("invalidUserFrame")
                session = frame_session
                if segment_without_clock and started_session is None:
                    started_session = session  # Only this recovered canonical call owns subsequent frames.
                seen_sessions.add(session)
                legacy_sessions.add(session)
                segment_without_clock = False
                frames.append(UserFrame(session, str(uuid.UUID(item["id"])), stamp / 1000, words(voice["text"])))
                # Bound retained fragment data; larger/unmatched groups stay unavailable. — GPT-6.1 Sol
                frames = frames[-64:]
    if not thread_verified or session in closed:
        raise ValueError("noLiveUserFrame")
    if segment_without_clock:
        raise ValueError("noAuthoritativeFrameClock")
    if not frames:
        raise ValueError("noLiveUserFrame")
    current = frames[-1]
    group = (current,)
    requested = words(utterance)
    if delegation and delegation[0] == requested:
        matches = delegation[1]
        if len(matches) != 1:
            raise ValueError("ambiguousUserFrame")
        if matches[0][-1] != current:
            raise ValueError("staleOrDifferentUtterance")
        group = matches[0]
    session, frame, stamp, _ = current
    actual = [word for f in group for word in f.tokens]
    if actual != requested or not 0 <= now - stamp <= 40:
        raise ValueError("staleOrDifferentUtterance")
    if any(a.stamp >= b.stamp for a, b in zip(group, group[1:])) or len({f.id for f in group}) != len(group):
        raise ValueError("outOfOrderUserFrame")
    # Repeated overlapping user frames are indistinguishable across the two speech engines.
    # The very first Voice frame also pays startup/transcription latency. The opener
    # can reach H Chat five seconds before Codex dates the completed transcript.
    # Later frames keep the narrow window and their real neighboring speech boundary.
    previous = frames[-len(group)-1] if len(frames) > len(group) else None
    has_previous = previous is not None and previous.session == session
    start = stamp - (2.75 if has_previous else 5)
    if has_previous:
        if previous.stamp >= group[0].stamp:
            raise ValueError("outOfOrderUserFrame")
        direction = media_direction(actual)
        previous_direction = media_direction(previous.tokens, whole=True)
        if stamp - previous.stamp < 5.5 and (previous.tokens == actual or
                (direction is not None and direction == action and media_direction(previous.tokens) == direction)):
            raise ValueError("overlappingRepeat")
        if direction and direction == action and previous_direction == OPPOSITE[direction]:
            # “Play video” then “Any updates Pause video”: the second receipt can precede
            # the midpoint because Voice dates the entire completed transcript. Never
            # cross the previous frame. The native journal still vetoes competing actions.
            start = max(stamp - 5, previous.stamp)
        else:
            start = max(start, (previous.stamp + stamp) / 2)
    claim_eligible = True
    if len(group) > 1:
        if any(a.tokens == b.tokens and b.stamp - a.stamp < 5.5 for a, b in zip(group, group[1:])):
            raise ValueError("overlappingRepeat")
        if previous_delegation and len(previous_delegation[1]) == 1:
            old_words, old_matches = previous_delegation
            old_last = old_matches[0][-1]
            direction = media_direction(actual)
            if old_last.session == session and stamp - old_last.stamp < 5.5 and (
                    old_words == actual or (direction is not None and direction == action
                                             and media_direction(old_words) == direction)):
                raise ValueError("overlappingRepeat")
        needed_start = group[0].stamp - (2.75 if has_previous else 5)
        # Keep the app's seven-second receipt bound; a clipped group is check-only.
        # Recognition is not permission to replay earlier/opposing commands. — GPT-6.1 Sol
        start = max(needed_start, stamp - 5)
        if has_previous:
            start = max(start, (previous.stamp + group[0].stamp) / 2)
        claim_eligible = start <= needed_start and not repeated_media(actual)
    return UserBinding(session, frame, start, stamp + 2, group, claim_eligible)


def delegation_words(item: dict) -> Optional[list[str]]:
    """Read only the authoritative INPUT of an exact Voice delegation envelope. — GPT-6.1 Sol"""
    if item.get("type") != "message" or item.get("role") != "user":
        return None
    content = item.get("content", [])
    if not isinstance(content, list) or len(content) != 1 or not isinstance(content[0], dict):
        return None
    text = content[0].get("text")
    if content[0].get("type") != "input_text" or not isinstance(text, str):
        return None
    match = re.fullmatch(r"\s*<realtime_delegation>\s*<input>(.*?)</input>\s*"
                         r"<transcript_delta>.*?</transcript_delta>\s*</realtime_delegation>\s*", text, re.S)
    if not match or text.count("<input>") != 1 or text.count("</input>") != 1:
        return None
    return words(match[1])


def repeated_media(tokens: list[str]) -> bool:
    """Keep repeated or opposing media directions out of split-frame fallback. — GPT-6.1 Sol"""
    found = []
    for i in range(len(tokens)):
        for length in (2, 3):
            direction = media_direction(tokens[i:i+length], whole=True) if i + length <= len(tokens) else None
            if direction:
                found.append(direction)
    return any(sum(value.endswith(noun) for value in found) > 1 for noun in ("VideoPhrase", "MusicPhrase"))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--thread", default=os.getenv("CODEX_THREAD_ID"))
    parser.add_argument("--utterance", required=True, help="Complete words of the current real user frame")
    parser.add_argument("--action", required=True)
    parser.add_argument("--target", default="")
    parser.add_argument("--claim", action="store_true", help="Reserve one fallback after verifying its destination and state")
    args = parser.parse_args()
    try:
        thread = uuid.UUID(args.thread or "")
        binding = user_binding(rollout(thread), thread, args.utterance, time.time(), args.action)
        session, frame, start, end = binding[:4]
        if args.claim and not binding.claim_eligible:
            raise ValueError("ambiguousSplitUtterance")
        app = installed_app()
        if app is None:
            raise ValueError("heyComputerNotInstalled")
        version = subprocess.run(["/usr/libexec/PlistBuddy", "-c", "Print HChatCommandReceiptVersion",
            str(app / "Contents/Info.plist")], capture_output=True, text=True, check=True).stdout
        if int(version.strip()) != 1:
            raise ValueError("installedVersionHasNoReceipts")
        args_native = [str(app / "Contents/MacOS/HelloChat"), "--voice-command-receipt", str(thread), session, frame,
            str(start), str(end), args.action, args.target, "claim" if args.claim else "check"]
        result = subprocess.run(args_native, capture_output=True, text=True, timeout=6, check=True)
        print(json.dumps({"status": result.stdout.strip(), "thread": str(thread), "session": session,
                          "frame": frame, "observed_at": datetime.datetime.fromtimestamp(end-2, datetime.timezone.utc).isoformat(),
                          "frames": [{"id": f.id, "observed_at_ms": f.stamp * 1000} for f in binding.frames],
                          "claim_eligible": binding.claim_eligible}))
    except (OSError, ValueError, sqlite3.Error, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "unavailable", "reason": str(error)}))
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
