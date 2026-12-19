# Duplicate Voice calls on the M4 Max and M1

Hey Computer owns startup priority on the configured pair. The primary M4 Max MacBook Pro keeps its active call and the M1 yields, including when a call starts directly from Codex. This supersedes the 11 November coordinator-driven startup check and its time-of-day preference while the M4 Max has a call. This rule was recorded for the M5 MacBook Pro; Ethan's 2 December rename moves it to the M4 Max. A lone M1 call can run normally.

## Check the paired Macs

- If Ethan reports overlap or a request may repeat work from the other Mac, use Agent Bridge for one bounded read-only check of the exact paired peer. The installed Hey Computer executable accepts `--voice-peer-status` and logs automatic outcomes in its `voice.peer.*` events. A verified status includes the exact thread and session plus Codex process ID. Older builds may require the read-only ledger procedure below.
- Verify the overlapping thread and session identities on both Macs. Compare a distinctive user request, the timing, and the action and target before treating work as duplicated. Assistant replies, background audio and a generic greeting are weak evidence.
- If one agent already acted, use its exact tool receipt or owning chat. Reuse a confirmed result and leave work underway with its current owner. Dispatch alone does not prove completion.
- For a user-requested manual End, verify the exact current target and preserve the user's intended call. On the paired secondary Mac use the installed app's `--voice-peer-end <thread-uuid>:<session-uuid>:<pid> <expiry-unix-seconds>` with an expiry no more than eight seconds ahead. Verify the same session with `--voice-peer-confirm-end <token>`. For an explicitly requested End of this coordinator's current call, use the native Voice tool. A replaced or ambiguous call requires a fresh identification.

## Read exact session evidence when needed

- The installed Hey Computer call observer already reads `~/.codex/sqlite/codex.db` and its `thread_timeline_ledger` table. This private schema can change. Read it with SQLite `mode=ro` or `sqlite3 -readonly`. Filter `host_id = 'local'` and exact `thread_id` when known. Bind all IDs and time bounds as parameters. Select only required JSON keys.
- `session-started` and `session-ended` rows have `sessionId` and `occurredAtMs`. Use `sequence` for ordering within a thread and timestamps in Unix milliseconds for overlap. Require a start after the current Codex process launched and no matching end or replacement. When finding a peer candidate, bound the read to the relevant launch and request interval and reject an ambiguous result. Saved rows are supplementary evidence. Confirm active native state for the same call or fresh corroborating current Voice evidence before ending. An unavailable ledger, process boundary or current state leaves the call open.
- For the overlapping window, `transcript-segment` rows carry the same `sessionId`, `occurredAtMs`, `role` and `text`. Read only relevant `role = 'user'` rows, limited by time and count. Their timestamps help align utterances but are not sample-level timing. Confirm wake provenance from each call's matched Hey Computer startup record or the coordinator's actual startup read. The mailbox's `claimedBy` is a thread ID, so correlate its request time and thread with the exact current session before relying on it. Never consume the other Mac's startup mailbox.
- `voice-work-claimed` and `voice-work-terminal` can identify which handoff to inspect by `turnId`. Check the owning task or its tool receipt for actual completion when relevant. Do not export full session histories or unrelated transcripts.

For a known thread and process launch time, this read returns only its session boundaries. Bind the thread ID and launch time in Unix milliseconds. Use the sequence to reject a later replacement and treat the result as ambiguous if it reaches the limit.

```sql
SELECT sequence, json_extract(payload_json, '$.type'),
       json_extract(payload_json, '$.sessionId'),
       json_extract(payload_json, '$.occurredAtMs')
FROM thread_timeline_ledger
WHERE host_id = 'local' AND thread_id = ? AND json_valid(payload_json)
  AND json_extract(payload_json, '$.occurredAtMs') >= ?
  AND json_extract(payload_json, '$.type') IN ('session-started', 'session-ended')
ORDER BY sequence DESC LIMIT 32
```
