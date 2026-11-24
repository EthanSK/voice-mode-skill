#!/usr/bin/env python3
"""Correlate a Voice command with the actual user speech frame and H Chat's native receipt."""
import argparse
import datetime
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import time
import uuid

APP = Path("/Applications/HelloChat.app/Contents/MacOS/HelloChat")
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


def user_frame(path, thread, utterance, now, action=None):
    session = None
    frames = []
    thread_verified = False
    closed = set()
    with path.open() as source:
        for line in source:
            if '"realtime_item"' not in line[:160] and '"session_meta"' not in line[:160]:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            item = event.get("payload", {})
            if event["type"] == "session_meta":
                thread_verified = item.get("id") == str(thread)
                continue
            if item.get("type") == "realtime_session_closed":
                closed.add(item["realtime_session_id"])
            voice = item.get("channels", {}).get("voice_transcript", {})
            if item.get("type") == "frame" and voice.get("role") == "user":
                session = item["realtime_session_id"]
                frames.append((session, item["id"], item["observed_at_ms"] / 1000, words(voice["text"])))
                frames = frames[-3:]
    if not thread_verified or not frames or session in closed:
        raise ValueError("noLiveUserFrame")
    session, frame, stamp, actual = frames[-1]
    if actual != words(utterance) or not 0 <= now - stamp <= 40:
        raise ValueError("staleOrDifferentUtterance")
    # Repeated overlapping user frames are indistinguishable across the two speech engines.
    # The very first Voice frame also pays startup/transcription latency. The opener
    # can reach H Chat five seconds before Codex dates the completed transcript.
    # Later frames keep the narrow window and their real neighboring speech boundary.
    has_previous = len(frames) > 1 and frames[-2][0] == session
    start = stamp - (2.75 if has_previous else 5)
    if has_previous:
        previous = frames[-2]
        if previous[2] >= stamp:
            raise ValueError("outOfOrderUserFrame")
        direction = media_direction(actual)
        previous_direction = media_direction(previous[3], whole=True)
        if stamp - previous[2] < 5.5 and (previous[3] == actual or
                (direction is not None and direction == action and media_direction(previous[3]) == direction)):
            raise ValueError("overlappingRepeat")
        if direction and direction == action and previous_direction == OPPOSITE[direction]:
            # “Play video” then “Any updates Pause video”: the second receipt can precede
            # the midpoint because Voice dates the entire completed transcript. Never
            # cross the previous frame. The native journal still vetoes competing actions.
            start = max(stamp - 5, previous[2])
        else:
            start = max(start, (previous[2] + stamp) / 2)
    return str(uuid.UUID(session)), str(uuid.UUID(frame)), start, stamp + 2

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
        session, frame, start, end = user_frame(rollout(thread), thread, args.utterance, time.time(), args.action)
        version = subprocess.run(["/usr/libexec/PlistBuddy", "-c", "Print HChatCommandReceiptVersion",
            str(APP.parents[1] / "Info.plist")], capture_output=True, text=True, check=True).stdout
        if int(version.strip()) != 1:
            raise ValueError("installedVersionHasNoReceipts")
        args_native = [str(APP), "--voice-command-receipt", str(thread), session, frame,
            str(start), str(end), args.action, args.target, "claim" if args.claim else "check"]
        result = subprocess.run(args_native, capture_output=True, text=True, timeout=6, check=True)
        print(json.dumps({"status": result.stdout.strip(), "thread": str(thread), "session": session,
                          "frame": frame, "observed_at": datetime.datetime.fromtimestamp(end-2, datetime.timezone.utc).isoformat()}))
    except (OSError, ValueError, sqlite3.Error, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "unavailable", "reason": str(error)}))
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
