"""Read only this coordinator's local startup evidence for voice-startup.js. No speech leaves this process. — GPT-6.3 Astra"""
import json
import os
import sqlite3
from collections.abc import Iterable, Iterator
from datetime import datetime
from pathlib import Path
from time import time
from typing import Optional
from uuid import UUID

from hey_computer import installed_app


def snapshot():
    home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    thread = str(UUID(os.environ["CODEX_THREAD_ID"]))
    with sqlite3.connect((home / "state_5.sqlite").as_uri() + "?mode=ro", uri=True, timeout=.25) as db:
        path, created = db.execute("SELECT rollout_path,created_at FROM threads WHERE id=? AND archived=0",
                                   (thread,)).fetchone()
    with open(path) as lines:
        state = evidence(map(json.loads, lines), thread, created)
    state["hchatInstalled"] = installed_app() is not None
    log = Path.home() / "Library/Logs/HelloChat/events.jsonl"
    state["speedTiers"] = speed_tiers(home / "models_cache.json", state["model"])
    try:
        with log.open() as lines:
            state["launch"] = launch_result(launch_events(lines), created, thread)
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        # A damaged optional log cannot authorize an independent write or invalidate a real grant.
        state["launch"] = None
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
    setup_states = set()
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
                result = item.get("result") or {}
                if result.get("isError"):
                    raise ValueError("failed prior setup read")
                if "structuredContent" not in result and result.get("content"):
                    # Some Codex versions wrap the MCP result in a single text block. — GPT-6.3 Astra
                    block, = result["content"]
                    result = json.loads(block["text"])
                data = result.get("structuredContent") or {}
                receipt = data.get("receipt", {})
                state = receipt.get("result", {}).get("state")
                if (result.get("isError") or receipt.get("state") != "confirmed" or
                        state not in ("pending", "ready", "finished", "unconfirmed", "unavailable")):
                    raise ValueError("uncertain prior setup")
                if state == "pending":
                    pending += 1
                else:
                    setup_states.add(state)
    if not session or pending > 1 or turns not in (1, 2) or (turns == 2 and not pending) or choice is None:
        raise ValueError("not startup or settings changed")
    return dict(thread=thread, created=created, session=session, model=choice["model"],
                tier=choice["service_tier"], claims=claims, writes=writes, speech=speech, turns=turns, pending=pending,
                setupStates=sorted(setup_states))


def speed_tiers(path: Path, model: str) -> Optional[list[str]]:
    """Use a recent exact Codex listing. The native tool still enforces account eligibility. — GPT-6.3 Astra"""
    try:
        catalog = json.loads(path.read_text())
        if not 0 <= time() - seconds(catalog["fetched_at"]) <= 300:
            return None
        entry, = (m for m in catalog["models"] if m["slug"] == model)
        tiers = entry["additional_speed_tiers"]
        if isinstance(tiers, list) and all(isinstance(t, str) for t in tiers):
            return sorted(set(tiers))
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        pass
    return None


def launch_events(lines: Iterable[str]) -> Iterator[dict]:
    """Two diagnostics can share one line. Decode both without skipping a possible apply.
    Found and fixed by GPT-6.3 Astra.
    """
    decoder = json.JSONDecoder()
    for line in lines:
        if "voice.model_bar." not in line and "voice.reuse.remembered" not in line:
            continue
        rest = line.strip()
        while rest:
            event, end = decoder.raw_decode(rest)
            if event["event"].startswith("voice.model_bar.") or event["event"] == "voice.reuse.remembered":
                yield event
            rest = rest[end:].lstrip()


def launch_result(events: Iterable[dict], created: int, thread: str) -> Optional[dict]:
    """An unavailable handoff can hide a failed apply. Require positive evidence before independent setup. — GPT-6.3 Astra"""
    pid = outcome = selected = None
    remembered = []
    phases = []
    for event in events:
        if not created - 31 <= seconds(event["time"]) <= created + 31:
            continue
        if event["event"] == "voice.model_bar.armed":
            if pid or not 0 <= created + 1 - event["sent_wall"] <= 31:
                return None
            pid = event["pid"]
        elif event["event"] == "voice.reuse.remembered":
            remembered.append(event["thread"] if pid and not phases and not outcome else None)
        elif event["event"] == "voice.model_bar.after_launch":
            if not pid or outcome:
                return None
            outcome = event["outcome"]
            selected = event.get("selected")
        elif event["event"] in ("voice.model_bar.phase", "voice.model_bar.setup"):
            if not pid or outcome:
                return None
            phases.append((event.get("phase"), event.get("outcome"), event.get("reason")))
    if remembered and remembered != [thread]:
        return None
    # H Chat exits before apply on this inspect refusal. Never infer safety from
    # modelBarUnconfirmed alone or from a missing apply receipt. Fixed by GPT-6.3 Astra.
    if (outcome == "modelBarUnconfirmed" and selected == "unverified" and remembered == [thread] and
            phases == [("inspect", "refused", "speed-selection-unreadable")]):
        return dict(pid=pid, outcome=outcome, inspectionRefused=True)
    if phases and outcome != "confirmed":
        return None
    if any(phase == "apply" and result not in ("applied", "already-selected")
           for phase, result, _ in phases):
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
