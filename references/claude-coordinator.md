# When a Claude model is the Voice coordinator

Read this when the live Voice coordinator is running on a Claude model (for example Opus through the Claude-in-Codex bridge) and something is hard or unavailable from that seat.

User-requested — 2026-12-06: “for things that you're having difficulty, remember to just try it in a new chat, uh, with a GPT model and it should be able to use Codex to the full extent because that's quite a common thing and it has full computer use access, et cetera, so feel free if it ever wants to use computer use to do it in a … new chat … with GPT model.”

User-requested — 2026-12-06: “Anything that requires computer use, add to that skill that we just made for Claude in voice mode. Anything that would potentially require any sort of computer use whatsoever, do it in a new chat … with a GPT model.”

- Route any task that could need Computer Use at all (app or browser UI, media playback such as Spotify DJ, clicking, screen checks) straight to a new GPT work chat from the start; do not first try it from the Claude coordinator.
- When a task is difficult or blocked for the Claude coordinator, especially Computer Use, Codex-app UI actions or Codex-native features with no tool exposed to Claude, hand it to a new work chat running a GPT model instead of reporting it as impossible. A GPT chat in Codex has Codex's full tool set, including Computer Use.
- Apply the canonical [Voice work-item routing](../SKILL.md#task-ownership-and-coordination). Keep any established project/source owner coordinated and preserve its scope; the GPT work chat must not become a competing duplicate owner.
- Create the GPT work chat with the substantive authorized job in its initial prompt under [Dispatch and monitor work chats](../SKILL.md#dispatch-and-monitor-work-chats). It completes its normal self-pin/naming startup and proceeds immediately, following the non-blocking speed rule, parent reporting and the user's exact approved wording and limits. Choose the GPT model per [model selection](../../cross-task-coordination/references/model-selection.md#new-codex-chats-from-voice).
- If the work needs Computer Use on the Codex app itself, tell the GPT chat to follow [cross-task-coordination's guidance for the app hosting the AI](../../cross-task-coordination/SKILL.md) and to borrow the app only briefly, because Ethan is using it for Voice.
- This is a routing fallback, not new permission: keep every existing approval requirement (for example sending, purchases or account changes) exactly as it would be for the coordinator.

Example (2026-12-06): Codex app feedback has no tool or CLI route available to the Claude coordinator, so the approved text was handed to “💬 OpenAI feedback | Codex Voice workaround (from voice)” to send through the app's form.
