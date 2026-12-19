# Codex Voice UI state: reading mic and speaker mute

This is the canonical shared reference for Codex Voice shortcut dispatch and historical mute-state reading. Consumers link here instead of copying these facts. Repository contracts stay in their own repositories: Agent Flow's `.agents/skills/learnings/references/codex-voice-accessibility.md` and its `LEARNINGS.md`, and Hey Computer's `LEARNINGS.md`.

## Ethan's preference

**Current request — 2026-12-07:** Ethan asked for everything with a Codex shortcut
to send that shortcut directly, without Accessibility checks getting in the way.
For Agent Flow recording and Hey Computer's configured Codex controls, dispatch the actual
configured shortcut once. Do not require an AX preflight, visible mute controls,
exposure preparation, state confirmation or readback wait before dispatch. Preserve
the existing bindings, occurrence ownership and same-call identity using native
metadata; do not make inaccessible Voice UI a prerequisite again. Actions without
a real configured shortcut need their existing supported route, not an invented key.

Direct toggle dispatch does not establish the previous or resulting mute state.
Keep recording start/stop ownership paired to the shortcut actually sent, avoid
duplicate or retry toggles, and report sent versus independently observed effects
honestly. This supersedes the November read-first/state-preservation prerequisites
below for these shortcut controls. Implementation and installed verification remain
with each app's owner; changing this guide alone does not install a repair.

### Superseded state-reading policies and evidence

Earlier Agent Flow recording request, user-requested — 2026-11-28: preserve the
current Voice speaker/microphone state, including a mute already set by Hey Computer
or Ethan. Leave an already-required state alone and restore only the recording's
own same-call change. This supersedes the 24 November direct-toggle/reader-OFF
policy for Agent Flow recording only; Hey Computer's explicit commands are unchanged.
Use the owning Agent Flow project's current Voice-controls reference and verify
its installed source/build before claiming this request shipped. A state snapshot
cannot attribute unseen later external changes or confirm audible acceptance;
unknown is not authority for a blind toggle. Do not simply re-enable the old
exposure/readback path or add polling to conceal that limitation.

The older scoped choices below remain historical evidence. The current direct-shortcut
request above takes precedence over conflicting Accessibility prerequisites.

Earlier scoped overrides, user-requested — 2026-11-24: Agent Flow's recording speaker integration sends its configured output toggle directly, retaining its same-call and once-per-recording ownership. It must not require visible Voice controls or read speaker state before posting. Hey Computer's explicit microphone and speaker commands also send the native toggle once without button reads, focus recovery or readback waits; Ethan explicitly confirmed that repeated “mute” may toggle back. Report dispatch and unverified effect honestly. These exceptions replace the read-first requirements below for those paths only; Start, End, passive call observation and unrelated controls are separate. Source: “🔊 Codex shortcuts and app checks”, `01a20d9b-3008-7f93-a2af-9c2bbe62a411`.

Later microphone decision on the same date: “Maybe maybe let's turn that off for now. Just switch it off behind a flags so we can turn it on later if needed”, confirmed by “Yeah, okay, leave it off then”. Keep Agent Flow's recording microphone/UI-state reader OFF behind its feature flag, including its exposure preparation and readback wait. Retain the dormant reader for possible future use; the requested subagent investigation must not enable it. Normal recording pairs direct mic/speaker commands with the explicitly requested few-hundred-millisecond spacing, without UI-state prerequisites or extra toggle retries. Direct toggles cannot verify the user's starting mute state. This supersedes the older read-first requirement for that recording path; no unrelated control is changed. Source: “🗣️ Voice | Current conversation”, `01a20f1f-4f64-7160-8808-b31d6acccb18`, 20:00–20:01 UTC; implementation remains owned by the shortcuts chat above. Check the owning app's source and installed-build evidence before claiming it shipped.

User-requested — 2026-11-14 (live Voice, `🗣️ Voice | Air fryer cleanup`): “if H Chat can read the Codex UI, then surely … Agent Flow, when I start and stop recording … if it can read and verify the Codex app and its state then it actually … first tries to do it by Codex, but only within a short time. It has like maybe few hundred milliseconds to try it before if it couldn't verify or read the current voice mode state, the … fallback to just sending the shortcut.” He asked for testing in three places. The first is the floating Voice controls when Codex isn't the frontmost app. The second is the main controls when Codex is frontmost on the Voice chat. The third is the floating controls when Codex is frontmost but another chat is selected. He also asked to preserve existing functionality and add no noticeable delay.

For paths still governed by that earlier preference: read and verify the state first, within a short budget, then act only when the state actually needs changing. Use the existing shortcut as the fallback only when the state can't be read. A readable state that already matches needs no input. Never guess a state. The scoped direct-toggle overrides above take precedence.

His report that Agent Flow “just sends a toggle in the blind” was only partly true. See below.

## Verified UI shapes

Measured now, 2026-11-14, read-only (no AX actions, writes, focus or activation). Versions: ChatGPT.app (`com.openai.codex`) 26.1111.21308 on macOS 27.2.1. Evidence: Claude task `01a1dc34-0970-7fa3-9d1f-6350f0841d65`. Recheck after a Codex update.

- **Main Voice chat controls.** These appear in the main `AXWindow`/`AXStandardWindow` only while the Voice chat is the selected chat. Each is an `AXButton`: “Mute speakers” / “Unmute speakers”, “Mute microphone” / “Unmute microphone”, and “Stop voice chat”. They stay readable when another app is frontmost, and no focus is needed.
- **Floating Voice panel.** A separate `AXWindow` with subrole `AXDialog`, titled “ChatGPT”. It is listed in the app's `AXWindows`, and its tree holds one `AXWebArea` with roughly 38–98 nodes. Its mute controls are **`AXCheckBox`** with subrole `AXToggleButton`, not `AXButton`:
  - microphone: “Mute microphone” (value 0) / “Unmute microphone” (value 1);
  - speakers: **“Mute voice chat” (value 0) / “Unmute voice chat” (value 1)**. “Voice chat” here means the speaker output; it matched the main window's “Mute/Unmute speakers” at the same moments;
  - “Stop voice chat” remains an `AXButton`.
  
  Both states were observed. The label names the action (“Unmute …” means it is currently muted), and value 1 means muted.
- **Another chat selected.** The main window had only “This Voice Chat” and “Start voice chat”, with no mute controls. The floating panel was then the only readable state. Observed with Chrome frontmost. The Codex-frontmost variant of this context is still unobserved.
- **Codex frontmost on the Voice chat.** No floating panel was listed; the main controls were present.
- **The floating panel isn't guaranteed.** With Chrome frontmost it disappeared twice for about 10 s and returned. A missing control means unreadable, never unmuted.
- **Search coverage.** `AXUIElementsForSearchPredicate` with `AXButtonSearchKey` on the panel's web area returned both checkboxes (status 0, 5 items, about 0 ms). `AXCheckBoxSearchKey` returned none. A plain children walk took 4–29 ms for the panel and 133–259 ms for a main window. Prefer native search and keep the panel cheap.
- The composer's “Toggle voice chat” is the start control, not a mute state. Never read it as one.
- **Call ended or connecting.** After a call ended, the Voice chat showed only “Start voice chat”, with no mute controls and no floating panel. While a new call was connecting, the end control read **“Cancel voice chat”** next to the mute buttons, then changed to “Stop voice chat” about 2 s later. “Cancel” alone isn't proven evidence of a live call's End control, though under Agent Flow's existing contract the mute labels shown while connecting may still be read. This observation doesn't set any policy about acting while a call connects; call identity and the readable-control policy belong to the consuming repository.
- **AX reads can stall.** While Codex was busy, single passes took 1.1–1.6 s instead of the usual 50–250 ms. Agent Flow's own reader also ran out of its 120 ms budget at 19:41 (`nodes=40 nativeSearches=0 truncated=true`). Any read at recording start or stop needs hard per-call timeouts and an overall deadline that falls back instead of waiting.
- **Separate a skipped speaker command from a dispatched command that failed.** Self-improved — 2026-11-15: a real recording test posted the microphone shortcut, then the speaker read returned `nodes=1 nativeSearches=0 truncated=true` with no live control. The log explicitly recorded `Speaker shortcut skipped`; microphone restoration was later verified. Check sampling order and the actual dispatch result before attributing this symptom to a wrong shortcut or Hey Computer. These events establish the skipped command, not that the microphone shortcut caused Codex to become unreadable. Agent Flow's speaker fallback still requires fresh live-control evidence; its microphone has a separate paired-lease fallback. Preserve that distinction and the repository's call-identity and ownership checks. Evidence: `Documents/Codex/2026-11-15/agentflow-speaker-failure/failure0055-events.json`, reviewed in task `01a1dc34-0970-7fa3-9d1f-6350f0841d65`. The proposed ordering fix and audible acceptance belong to Agent Flow's owner and are not established by these events.

## What the code did at the time

Code facts: Agent Flow build 513, source `~/.codex/worktrees/agentflow-mic-session/VoiceInk` at `894a4488`. Its unified log (subsystem `com.ethansk.VoiceInkPlusPlus`) is the runtime evidence. Read it with `/usr/bin/log`, because a shell function shadows `log`.

- Agent Flow already read Voice state off the main thread within 120 ms before posting either shortcut. It skipped a matching state and kept separate microphone and speaker ownership.
- Its reader accepted only `AXButton` roles and the “speakers”/“microphone” labels. That meant the floating panel's state was unreadable. When it found only “Stop voice chat”, the speaker path still posted once (by design, `readable=false`), and the microphone path used its paired one-shot lease. Logged at 20:51: two start/stop cycles, each posting one microphone and one speaker shortcut without a readable state (eight blind posts). Logged at 22:34: it read the main controls and correctly skipped.
- The fix agreed with Agent Flow's owner (`🏄 Agent Flow`) keeps every fallback and ownership rule. It accepts the checkbox role and adds the “voice chat” speaker labels. Build 514 (source `0a938c45`) was installed locally on 2026-11-14, as reported by its owner and checked here from the installed bundle version and running process. Its native search is unchanged, since `AXButtonSearchKey` already returns the checkboxes. Its owner reported 80 focused tests passing. At that point, audible mute/restore and the Codex-frontmost-other-chat context were still unverified, and the public release (v2.0.514, with the homepage linking it) was published later the same day, according to its owner. Check the current build and Agent Flow's `LEARNINGS.md` for its actual install and acceptance state; don't assume it from this file.

## Call lifecycle detection

- Hey Computer detects calls through events, not polling. Source: `Sources/VoiceCallMonitor.swift` at `fd3cb23`. It uses AX observers for Codex window creation and destruction, workspace app-activation and wake notifications, a file watch, and read-only queries of `~/.codex/sqlite/codex.db`.
- Reported by Hey Computer's owner, not re-verified here: generic agent `SessionStart`/`Stop`/`SessionEnd` hooks are not Voice call lifecycle events. The experimental realtime `started` event means startup was accepted. `closed` means the transport ended. Neither alone proves a call's current state or its mute state.
- Agent Flow ties each toggle to one uniquely identified call (database session boundary plus a live control). It refuses to act when the call changed between the read and the post.

## Safety and testing

- Never press Voice controls with `AXPress`, and never move the pointer to them. Both have failed or stolen Ethan's mouse before. Mute changes go through the configured Codex shortcuts (`realtimeVoice.toggleMicrophoneMute`, `realtimeVoice.toggleOutputMute`).
- Live-call observation must stay read-only: no activation, no `AXManualAccessibility` retries, no chat switching. Don't toggle a live call, change audio output, mic or Spotify, or interrupt a recording to test. Produce the other contexts by waiting for Ethan's natural use, or use isolated fixtures.
- A temporary diagnostic monitor must be bounded in time and removed afterward. No permanent Voice poller is authorized.
- Keep distinct a readable label, a posted shortcut, and the audible outcome. A passing reader test is not physical acceptance. Acceptance needs real Start and Stop in each of the three contexts, plus manual-state and call-change cases.
