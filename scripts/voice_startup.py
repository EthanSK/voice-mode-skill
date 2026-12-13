"""Read only this coordinator's local startup evidence for voice-startup.js. No speech leaves this process. — GPT-6.3 Astra"""
import json
import os
import sqlite3
from datetime import datetime
from pathlib import Path
from uuid import UUID


def snapshot():
    home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    thread = str(UUID(os.environ["CODEX_THREAD_ID"]))
    with sqlite3.connect((home / "state_5.sqlite").as_uri() + "?mode=ro", uri=True, timeout=.25) as db:
        path, created = db.execute("SELECT rollout_path,created_at FROM threads WHERE id=? AND archived=0",
                                   (thread,)).fetchone()
    with open(path) as lines:
        state = evidence(map(json.loads, lines), thread, created)
    state["hchatInstalled"] = Path("/Applications/HelloChat.app").exists()
    log = Path.home() / "Library/Logs/HelloChat/events.jsonl"
    if log.is_file():
        with log.open() as lines:
            state["launch"] = launch_result((json.loads(line) for line in lines if 'voice.model_bar.' in line), created)
    return state


def evidence(events, thread, created):
    """A late first delegation still belongs to a new call. Never infer freshness from a title. — GPT-6.3 Astra"""
    meta = next(events)
    if meta["type"] != "session_meta" or meta["payload"]["id"] != thread or meta["payload"].get("forked_from_id"):
        raise ValueError("wrong session")
    session = None
    choice = None
    opening_turn = context_time = None
    turns = claims = writes = speech = 0
    pending = 0
    for event in events:
        p = event["payload"]
        kind = p.get("type")
        # Codex can repeat the pre-turn settings immediately after the first turn context.
        # Even a same-value selection later could be deliberate. Found and fixed by GPT-6.3 Astra.
        opening_copy = context_time and context_time == event.get("timestamp") and event.get("type") == "event_msg"
        context_time = None
        if event.get("type") == "turn_context":
            if turns == 1 and opening_turn and p.get("turn_id") == opening_turn:
                context_time = event.get("timestamp")
            opening_turn = None
        if kind == "realtime_session_started":
            if session or turns or not 0 <= seconds(event["timestamp"]) - created <= 30:
                raise ValueError("reused chat")
            session = str(UUID(p["realtime_session_id"]))
        elif kind == "realtime_session_closed":
            raise ValueError("ended call")
        elif kind == "task_started":
            if not session or p["turn_attribution"]["turn_trigger"] != "realtime":
                raise ValueError("not a new Voice coordinator")
            turns += 1
            if turns == 1 and choice is not None:
                opening_turn = p.get("turn_id")
        elif kind == "transcript_segment" and p.get("role") == "user":
            speech += 1
        elif kind == "thread_settings_applied":
            if p["thread_id"] != thread:
                raise ValueError("wrong thread")
            settings = p["thread_settings"]
            if not isinstance(settings, dict):
                raise ValueError("invalid settings")
            if choice is None:
                choice = settings
            elif not opening_copy or json.dumps(settings, sort_keys=True) != json.dumps(choice, sort_keys=True):
                raise ValueError("settings changed or reapplied")
        elif kind == "item_completed" and p["item"].get("type") == "McpToolCall":
            item = p["item"]
            args = item["arguments"]
            if item["tool"] == "set_thread_speed" and args.get("threadId") == thread:
                writes += 1
            if item["tool"] == "hchat_run" and args.get("operation") == "voice.claimStartup":
                claims += 1
            if item["tool"] == "hchat_read" and args.get("operation") == "voice.startup":
                data = (item.get("result") or {}).get("structuredContent") or {}
                receipt = data.get("receipt", {})
                state = receipt.get("result", {}).get("state")
                if receipt.get("state") != "confirmed" or state in ("unconfirmed", "claimed"):
                    raise ValueError("uncertain prior setup")
                if state == "pending":
                    pending += 1
    if not session or pending > 1 or turns not in (1, 2) or (turns == 2 and not pending) or choice is None:
        raise ValueError("not startup or settings changed")
    return dict(thread=thread, created=created, session=session, model=choice["model"],
                tier=choice["service_tier"], claims=claims, writes=writes, speech=speech, turns=turns, pending=pending)


def launch_result(events, created):
    """An unavailable handoff can hide a failed apply. Require positive evidence before independent setup. — GPT-6.3 Astra"""
    pid = outcome = None
    for event in events:
        if not created - 31 <= seconds(event["time"]) <= created + 31:
            continue
        if event["event"] == "voice.model_bar.armed":
            if pid or not 0 <= created + 1 - event["sent_wall"] <= 31:
                return None
            pid = event["pid"]
        elif pid and event["event"] == "voice.model_bar.after_launch":
            if outcome:
                return None
            outcome = event["outcome"]
        elif pid and event["event"] == "voice.model_bar.phase" and event.get("phase") == "apply":
            if event.get("outcome") not in ("applied", "already-selected"):
                return None
    if outcome in ("physical-input-changed", "identity-unconfirmed", "confirmed", "modelBarUnavailable"):
        return dict(pid=pid, outcome=outcome)
    return None


def seconds(timestamp):
    return datetime.fromisoformat(timestamp.replace("Z", "+00:00")).timestamp()


if __name__ == "__main__":
    try:
        print(json.dumps(snapshot()))
    except (OSError, sqlite3.Error, ValueError, TypeError, KeyError, StopIteration, AttributeError):
        print(json.dumps({"stop": "unverified, changed or not a new live coordinator"}))
