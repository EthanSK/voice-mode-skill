---
name: voice-mode-skill
description: Use during live Voice for first-handoff speed setup after pinning, direct answers, quick repeats, interruptions, preserving Ethan’s full context every time Voice invokes the underlying work model, handing work to new or existing chats, relaying questions for Ethan, current-call controls including Bye Chat, Hey Mac command ownership and voice-chat naming. After a call ends or is superseded, retain handoff limits and turn off Ultrafast when the old coordinator only monitors delegated chats under a required active goal. This exception enables no live-call controls. Ordinary text, dictation and quoted speech remain outside live-call behavior.
---

# Voice Mode Skill

## Continuous improvement

Potentially improve this skill as part of using it. Favor small same-task updates for Ethan's clear general preferences; add agent-discovered guidance only when its likely future benefit justifies the instructions and maintenance. For a qualifying improvement, update this skill during the same task without waiting for a separate request. Update its instructions, scripts, tests, or references as appropriate, retest affected behavior, and validate the skill before finishing. After every modification, review whether `SKILL.md` remains a concise operating contract and router; move conditional detail into directly linked references when that reduces irrelevant context without hiding universal safeguards or fragmenting the skill unnecessarily. Preserve reusable knowledge; do not record guesses, duplicate guidance, secrets, credentials, or transient runtime state.

Self-improvement only needs to happen when the agent decides a durable verified finding warrants it. Mark agent-initiated additions or material changes with a visible `Self-improved — YYYY-MM-DD` note beside the affected guidance, including a quick reason and an evidence reference. For scripts or larger changes, use a concise `Self-improved` section identifying the affected file or section, reason, evidence, and validation performed. Keep lengthy audit evidence in a directly linked reference. Do not label explicitly user-requested changes as self-improved, invent historical provenance, or overwrite intervening manual changes.

## Skill usage announcement

Whenever this skill is used, tell Ethan in commentary before taking any skill-directed action. Name the skill and briefly say why it applies. Use the **Skill use** format defined in `$response-preferences`, and preserve explicit silent-use exceptions.

For ordinary questions during live speech, follow [Direct answers in live voice](#direct-answers-in-live-voice) first. Give the spoken answer immediately and announce applicable skill-directed work afterward when needed. User-requested — 2026-11-14.

If you’re not Ethan, read [adaptation instructions](references/setup.md) before using this skill. Do not load that file during ordinary use for Ethan.

For an open question about earlier Voice preferences, use the private [preference guide](../learned-user-preferences/user-preferences.md) under `general/preferences/skills/voice-mode-skill/`. For naming or icons, use [the naming skill's history](../new-chat-instructions/user-preferences.md). Settled work needs no history lookup.

## Weekly public updates

On first use in a task, or the next use after a week, follow [public updates](references/public-updates.md). Respect opt-outs and permissions, preserve local edits, and ask before installing an available update. Never force, reset, discard changes or write plugin caches. After an approved update, tell the user what changed. Updating this skill does not authorize its app, audio or chat actions.

## Activation boundary

Before inventing a workaround for Voice controls, dispatch or another limitation, follow [Workaround Approval](../development-workflow/references/workaround-approval/SKILL.md). This includes mechanisms that hold requested work to satisfy another preference. User-requested — 2026-12-07.

User-corrected — 2026-11-07: “Only if voice mode is currently like in progress back and forth voice, not like it was originally a voice and then I turned it off”. Before applying voice-only behavior, check that the current live voice session is actually in progress using current platform session state or a current live-call handoff. A Voice coordinator title, `(from voice)` suffix, earlier voice transcript/delegation, saved session registry, or a chat's `active` work status does not establish an active voice call. Dictation into text is not that check. If the call has ended, Ethan says it is off, or current voice activity cannot be established, handle the request normally; there is no automatic Voice chat-creation rule. An explicit request to create a chat remains governed by its normal authorization rules.

Live-call instructions below apply only while an actual live voice conversation is active. Dictation into a text message is not live voice mode. Keep the coordinator's Voice title and icon during and after the call under [the voice identity rule](../new-chat-instructions/SKILL.md#active-and-resumed-voice-identity), preserving its pin. For a new coordinator’s title, read and follow [Voice family titles](../new-chat-instructions/SKILL.md#voice-family-titles). Once the current call ends, [keep its title unchanged](../new-chat-instructions/SKILL.md#after-voice-mode-ends) and handle remaining authored requests as ordinary text work. Do not infer active or ended state from historical context or silence. An explicit platform `ENDED` state or ended-session `transcript_tail_flush` applies only to that call; do not call `end_realtime_voice_call` or `capture_screen_context` for it, and do not let its stale ended event override a newer active/resumed call. Naming correction requested — 2026-11-07.

After a call ends or is superseded, retain the [handoff limits](#task-ownership-and-coordination) and apply [background monitoring speed](#background-monitoring-speed-after-voice) only when applicable. Neither enables live-call controls.

## Every time Voice invokes the underlying work model

**Always pass the entire available context of what Ethan has said since the start of this chat.** This applies even when Voice stays in the same chat. Reuse the exact words the work model already has. Fill any gaps from the available transcript in Ethan’s own words, in order, including everything he’s said since the last invocation. Keep interpretations separate. Never substitute a summary of the latest fragment, which can miss a whole request.

On receipt, check the available conversation from the start, including any [opening speech](#h-chats-startup-request) already recovered. Account for every request, correction and unresolved item. Keep separate requests distinct. Merge duplicate transcript segments, apply later corrections and cancellations, and distinguish completed or already assigned work from what still needs doing. Never replay an action just because it appears in the history.

Give the current call and [immediate sign-off](#ending-the-voice-call) priority. The skill can guide what a model passes or checks, but cannot force the native Voice frontend to invoke it or supply a transcript. Flag material gaps without guessing. For a separate task chat, share only that task’s relevant wording and context under the [handoff rules](#task-ownership-and-coordination).

## Task ownership and coordination

**No goal by default.** When Ethan asks Voice to tell another chat something or pass on a request, verify delivery once and leave the work there. Delivery doesn’t mean the work is done. Don’t create or continue an optional tracking goal, poll, wait for completion or ask for routine reports. Tracking stacks activity rows at the bottom of Voice, takes time and may use credits.

User-requested — 2026-12-13: “Voice chats should not be so much a coordinator.” [Answer directly](#direct-answers-in-live-voice), including quick checks. Honor [“you do it” or “in this chat”](../cross-task-coordination/SKILL.md#keep-requested-work-in-this-chat). For an authorized handoff, pass the request to the right existing chat or start a new one as requested. Use native Codex tools, respect Ethan’s chosen chat and device, and preserve project ownership and one executor. Don’t require a separate chat per request or sweep other Macs for ordinary owner discovery.

Before creating a work chat, read and follow [Voice family titles](../new-chat-instructions/SKILL.md#voice-family-titles) and [Child audience](../new-chat-instructions/SKILL.md#child-audience) for its title and initial prompt. For new work chats and messages to existing chats, follow [preserve Ethan’s complete wording in handoffs](../cross-task-coordination/SKILL.md#preserve-ethans-complete-wording-in-handoffs). Label the original speech “Ethan’s words from Voice”; keep the reply reminder below alongside it. User-requested — 2026-12-14. The shared rule owns wording fidelity across initial prompts and follow-ups.

Include this [reply reminder](../cross-task-coordination/SKILL.md#replies-to-ethan-after-a-handoff) in that same prompt so the new chat has it even if it never reads this skill:

> Apply $response-preferences from your first reply. Start your answer with the usual “In response to” context and visible rainbow question using Ethan’s words from Voice, then ⮑ and the answer. Use a short faithful question for a paraphrase. Don’t quote the handoff summary as Ethan’s words or answer the same request twice.

Include the following line in the initial task prompt for a new chat or in the same handoff to an existing chat (`send_message_to_thread.prompt`). It narrows the [general messaging rule](../cross-task-coordination/SKILL.md#keep-cross-chat-messages-to-a-minimum) because repeated notices disrupt Voice. Don’t send a separate reminder.

> Keep progress, coordination and final results here. Message Voice only if you need an answer from Ethan himself now or he explicitly asks. No routine updates, completion notices or blockers that don’t need him.

That line governs what the work chat sends. Before speaking about another chat during a call, follow [what to say aloud about delegated work](#what-to-say-aloud-about-delegated-work). Don’t acknowledge or recap routine updates or take over coordination, even after the call ends or is superseded.

Honor explicit requests to check, monitor, report or message, including later changes. A one-off check stays one-off. Follow higher-priority platform requirements for tracking and reporting within their scope, without extra callbacks. Preserve tool permissions, action-specific approvals, [recipient closure](../cross-task-coordination/SKILL.md#check-before-sending-updates-to-old-chats) and Hey Mac’s no-duplicate-action checks.

## Voice startup speed

User-requested — 2026-12-13: “Set your speed to the fastest” and “set it and then check it”. On the first tool-capable handoff of a **new live Voice coordinator**, immediately after its pin check and [opening speech read](#h-chats-startup-request), run this in `functions.exec` before unrelated work. Run even for empty speech or a late first delegation. Use the exact ID from the pin check. Skip on sign-off, a conflicting explicit choice, reuse, a later manual change or any unresolved attempt.

```js
const source = await tools.exec_command({cmd: 'cat "$HOME/.codex/skills/voice-mode-skill/scripts/voice-startup.js"'})
if (source.exit_code !== 0) throw Error('Voice speed helper unavailable')
text(await eval(source.output)({tools, load, store, threadId: 'EXACT_COORDINATOR_UUID'}))
```

- This [operation](scripts/voice-startup.js) performs the installed Hey Mac **setup** step once. Do the app’s speech read separately. Never run a parallel claim or speed write. On `pending`, repeat the operation once at the next natural handoff while fresh. Only `ready` permits a claim. Honor only the confirmed remaining speed on the matched model before expiry, without promotion or fallback. Leave any other granted fields to the app’s contract. A finished setup stays finished.
- A saved Hey Mac Fast preference is a **target**, not proof the chat is already Fast. Standard and Preserve opt out. If the handoff is unavailable, require independent [local evidence](scripts/voice_startup.py) that setup ended safely. A late handoff never revives an expired grant. Without Hey Mac, use the verified new local call. Keep existing accelerated selections.
- User-requested — 2026-12-17: “ultrafast if possible or fast”. Use the current model’s advertised speeds. Without a fresh listing, try Ultrafast and recheck for Fast only on a definitive unsupported result. Verify each [native result](../cross-task-coordination/references/native-chat-controls.md) against chat, host, requested speed and service tier. Report a stopped or uncertain setup briefly and continue, never retry or guess. No model swap, reasoning change, shared default edit, audio change or extra turn. A save affects the next turn only.
- Hey Mac may report an unconfirmed setup even when inspection stopped before any change. Only the operation may establish that narrow exception from the exact call and a matching, unambiguous read-only refusal. It never uses a grant for this independent speed check. An uncertain write remains terminal.

### Self-improved — 2026-12-13

[Startup evidence](scripts/voice_startup.py) counted Codex’s identical first-turn copy as a manual change. Offline replays and [regression tests](scripts/test_voice_startup.py) verified that only the matching opening copy passes. Changed settings and later selections still stop setup.

## Background monitoring speed after Voice

User-requested — 2026-12-08: if an old Voice coordinator is “just sitting there waiting for chats” under an active goal, turn off Ultrafast when there is a supported opportunity, so “literally just monitoring” the work does not drain usage.

- Apply only after current evidence confirms its call ended or was superseded and the coordinator continues solely waiting for or monitoring delegated chats under an active goal. Silence, idle work or an old ended event overriding a newer live call is not that evidence. Respect any newer explicit speed choice. This downgrade affects only that old coordinator, leaving [new live coordinators](#voice-startup-speed) alone.
- At the next tool-capable opportunity, use the supported native per-chat speed setting for that exact coordinator and host to select Standard, the unaccelerated setting, following [native chat controls](../cross-task-coordination/references/native-chat-controls.md). Verify the returned saved speed before claiming success; it applies to the next turn, not the running turn.
- Preserve its model, reasoning effort, goal and workers. Do not add a timer, watcher or extra model turn to change speed. If the control or requested speed is unavailable, report that precise limitation. This speed rule never starts or extends [monitoring](#task-ownership-and-coordination).

## Checking the current Voice chat's speed

User-requested — 2026-11-25: when asking whether this chat is on Ultrafast, “take a screenshot of the fucking window” and “look at the screenshot yourself”. Use a screenshot of the actual current Codex chat and inspect its visible speed indicator; inconclusive logs do not finish this check.

- Resolve the exact current chat. If another chat or only floating Voice controls are visible, show the current chat through supported navigation before capturing it. Keep this agent-controlled: Ethan should not have to switch chats for the check. Follow [own-app routing](../cross-task-coordination/SKILL.md#computer-use-on-the-app-hosting-this-ai), [display safeguards](../use-macbook-display/SKILL.md) and [screenshot capture](../screenshot/SKILL.md).
- Match the real app owner and window in the live inventory; a similarly named helper, tiny overlay or another chat is not the target. Load the resulting image into vision and verify the chat identity and readable speed indicator. The coordinator must inspect it too when Ethan asks it to look itself. Correct a wrong capture rather than infer speed from it.
- Report the visible selected speed separately from the backend speed actually used for an answering turn. Use exact-turn metadata for the latter under [response-preferences](../response-preferences/SKILL.md#closing-lines-and-notifications); a selected UI value alone does not prove the applied tier. Preserve model, speed, microphone, speaker and call state during this check unless Ethan separately asks to change them.

## Voice coordinator startup

User-requested — 2026-10-19, reaffirmed 2026-10-27: “they pin themselves when they get created”. On a new coordinator's first tool-capable turn, start the first tool work with its own startup under [new-chat-instructions](../new-chat-instructions/SKILL.md#agent-controlled-pinning): resolve its exact ID, check the sidebar, pin if needed, and immediately read back before reading skills or doing other task work. That skill owns placement, manual choices, and unavailable-tool or failed-readback handling. A first `<realtime_delegation>` with earlier spoken transcript still requires this startup; pinning only the chats it creates does not complete its own startup. Report an unverified pin honestly; instructions alone cannot guarantee compliance.

After the pin check, read the opening below and [run speed setup](#voice-startup-speed) in that handoff before unrelated work, even if Hey Mac is absent. A clear sign-off still takes priority.

<a id="h-chats-startup-request"></a>

### Hey Mac's startup request

User-requested — 2026-11-05: instead of making Codex frontmost, going to the right chat and pasting, have Hey Mac write a file with the speech heard while Voice starts. The Voice startup skill reads it, clears it, and says “I'm reading the start of your request from H Chat.” Hey Mac replaces it the next time it starts a new call.

After the coordinator's self-pin, before ordinary task work, check for the installed [Hey Mac startup instructions](/Applications/Hey%20Computer.app/Contents/Resources/VoiceStartup.md) or the [in-place upgrade](/Applications/HelloChat.app/Contents/Resources/VoiceStartup.md). If both bundles exist, do not guess which owns this call. Preserve the immediate call-ending priority below. If present, read and follow them to consume `~/Library/Application Support/HelloChat/VoiceStartup/pending.json` using the app's consumer. That app-owned contract supplies the command, timestamp checks and read-once clearing; do not maintain another parser or use UI paste. If the installed instructions are absent, continue normally without pretending the startup speech was read. This startup check applies only to a new actual Voice coordinator, not this skill's maintenance or ordinary dictated text.

User-requested — 2026-11-06: “make sure it's a clear startup instruction that it has to respond to me instantly”. Opening speech is an active request to handle immediately, not an optional lookup that waits for Ethan to ask what he said.

- On the first tool-capable handoff of a new call, perform the Hey Mac startup check before handling the opening request, even when Ethan has not mentioned Hey Mac or asked to read the file. Do not wait for “what did I say?”, a reminder, or another topic to trigger it. Preserve the required self-pin and immediate End priority.
- Treat opening words already present in the supplied transcript as part of Ethan's current request. Acknowledge them, answer an ordinary question promptly and handle requested actions at the first opportunity. Still perform the applicable startup-file check so earlier words are not silently missed.
- Acknowledge the opening once if it has not already been acknowledged. For a recognised [Hey Mac command](#h-chat-command-ownership-during-voice), follow the separate detection and confirmation cues below, without an extra startup sentence. Say it came from Hey Mac's file only after an actual successful file read; words supplied in the transcript alone do not establish that the mailbox was read. Complete the available startup work before describing a hypothetical platform limitation. “Immediately” means use the first available handoff without voluntarily deferring; it does not establish that the frontend supplied a handoff before its first spoken reply.

User-requested — 2026-11-05: “Also again when I first say something” and “it should acknowledge it then, if it hadn't already”. Before replying to Ethan's first message that raises a topic, asks a question or requests an action in a new call, check again for speech saved between the Hey Mac trigger and Voice connecting, even if the startup read already returned some words. If this is also the first tool-capable handoff, one read at that point satisfies both checks. Use the same verified coordinator metadata and app-owned consumer; keep the timestamp and read-once safeguards. Merge any returned opening speech with the live message, avoiding repeated actions, and acknowledge it if not already acknowledged. A consumed/empty result does not recover previously cleared words or prove that every spoken word was captured; retain any fragment already read, and do not guess missing speech, delete receipts, or poll. This bounded first-message check belongs to the same new call, not arbitrary later or unrelated calls. The backend cannot perform it before the frontend supplies a tool-capable handoff; do not claim this instruction fixes that connection-time gap.

For authorized maintenance of the Hey Mac wake-phrase helper during a Voice call, follow the [Hey Mac project's installation and restart instructions](https://github.com/EthanSK/hey-mac/blob/main/.agents/skills/hello-chat/SKILL.md#installation-and-release).

### Cross-device duplicate calls

User-requested — 2026-11-13: “If I've got a voice mode running here, it should end the voice mode on the M1.” Prefer the primary M4 Max MacBook Pro when both Macs have Voice active (recorded as the M5, which Ethan is giving up; user-requested rename — 2026-12-02). Hey Mac owns the automatic startup check on the configured pair, including Voice opened directly in Codex. For a requested peer status check, overlap diagnosis or recovery, use [the duplicate-call procedure](references/duplicate-voice-calls.md), including its checks before repeating work the other Mac may already have handled. Clear sign-offs for the current call still take immediate priority.

<a id="h-chat-command-ownership-during-voice"></a>

## Hey Mac command ownership during Voice

Ethan, 20 November 2026: “check that H Chat hasn't done the action already and if not, do it yourself because it's a good fallback, but let me know, and tell the H Chat chat to fix it if it has an issue automatically so I don't need to do anything.” Apply this to every overlapping command, including app switching, browser video, music, speakers, Voice controls, navigation and zoom. Check the current utterance and matching Hey Mac receipt before replying about the command, promising an action, or acting, even when it is the last clause of a longer request. A bug report, quotation or mention is not a new command.

Keep the [very fast receipt check](references/hchat-command-ownership.md) for now. Run it silently for the exact utterance. For a requested app, media or device action, preserve the original utterance, originating Voice identity, session/frame and available receipt. If another chat handles it, pass that evidence so it does not replay the action. Controls requiring the current call use the same receipt safeguards in its coordinator.

User-clarified — 2026-12-08: use the [current private command inventory](references/hchat-command-ownership.md#current-private-command-inventory) when available. A standalone enabled phrase is a strong cue that it is directed to Hey Mac. Check ownership before acknowledging or acting. If the conversation clearly directs a request to Voice, answer that request even when it contains the same words. Keep [background-media attribution](#direct-answers-in-live-voice); a phrase match proves neither who spoke, intent nor execution. Use same-utterance receipts before deciding whether any action needs a fallback.

User-requested — 2026-11-27, clarified — 2026-12-12: leave recognised commands to Hey Mac. Give each spoken cue once per command, as a separate utterance:

1. Say **“H Chat”** on its own immediately when the matching receipt shows Hey Mac detected the command. Don’t wait for the effect check, even when there’s a question alongside the command.
2. Say only **“Confirmed”** once Hey Mac verifies the actual effect of that same command on the intended target. If confirmation is already available at detection, still say the first cue, then the second separately. Never combine them or repeat the name.

Continue speaking where you left off and answer any real question. If confirmation is pending, continue immediately after the first cue. If it arrives later during the same call, give only the second cue and resume. Recognition, an attempt or a sent command alone never warrants the second cue. Don’t narrate checks, repeat the command or recap. If Ethan asks whether it worked, answer from the evidence. Keep the [immediate End priority](#ending-the-voice-call) and never speak after the call ends.

For unknown or missing receipts, follow the receipt procedure. Report a genuine failure or fallback briefly. When fallback is warranted, tell Ethan what it did and automatically send the Hey Mac owner that one failure with its evidence. Preserve the rest of the utterance. Never send a second toggle or relative rewind when the first outcome is uncertain. Use a directional browser command for video. A system music key can act on Spotify instead.

### Reading Codex Voice mute state

Read [Codex Voice UI state](references/codex-voice-ui-state.md) before designing, debugging or testing anything that reads or changes a live call's mute state. It owns the latest28November Agent Flow state-preserving recording request, Hey Mac's separate explicit-toggle policy, older reader decisions, verified control shapes, lifecycle limits and safety rules. Apply the latest scoped request before historical guidance; verify actual source, installation and readability rather than merely re-enabling the old exposure/readback path. User-corrected — 2026-11-28.

## Direct answers in live voice

User-requested — 2026-12-13: “if I say thanks, it means stop talking”. When Ethan directs “thanks” or “thank you” at Voice to close a reply, stop speaking immediately, even mid-sentence. Give no acknowledgment, don’t resume the explanation and don’t queue a spoken recap. This applies only to your speech. Keep the call open, continue ongoing work and leave other apps, the microphone and audio settings alone.

Use the whole utterance. Ignore quoted or background thanks and thanks directed at someone else. For “thanks, what time is it?”, drop the old reply and answer only the new question. Keep any new requests and honor an [explicit request to end the call](#ending-the-voice-call). Apply this as soon as the handoff arrives. The skill cannot cut off audio the native Voice frontend is already playing.

User-requested — 2026-12-12: keep live Voice replies very short in general, including updates and follow-ups. Give the answer and stop there unless Ethan asks for more or needs a detail for accuracy, safety or the next action.

User-requested — 2026-11-14: “But whenever I ask a question, you reply instantly. You don’t start giving me a whole fucking breakdown. You just fucking answer, and then you can go into more detail after.” Ethan wants the actual answer immediately; repeated preambles and explanations cost attention and make him repeat the question.

User-requested — 2026-12-07; clarified — 2026-12-08: “don’t listen to the YouTube video.” Within one mixed transcript, pick out and promptly answer the user's own questions or directions, even in a “sea of … video dialogue”; reply briefly to a clearly directed greeting. Use their words and conversation flow: a return to the current conversation, direct address or quick restatement can help, without being required signals or proof of speaker identity. Ignore playback narration, questions and commands; discuss media when deliberately asked. Transcript text and topic fit do not prove who spoke or authorize an action. If attribution remains ambiguous, do not act on that fragment; ask briefly only if it affects the real task. For overlapping commands, keep the [Hey Mac receipt and ownership checks](#h-chat-command-ownership-during-voice).

- Start with the answer to the question he actually asked. For a yes/no question, lead with yes or no when the available evidence supports it. For “what’s next”, follow the specific [What’s Next](../whats-next/SKILL.md) request.
- Do not substitute “checking”, “I’ll look into that”, an acknowledgment, a research plan or a mechanism explanation for an answer already available. Do not repeat settled explanations unprompted, or do another lookup merely to repeat an available answer. When fresh evidence is needed, make a prompt source/log/read-only check yourself, including reading another chat's actual evidence, and answer. Do not replace that check with “I'll send that question” and wait for the other chat. When answering requires substantial work or investigation, explain the uncertainty briefly; do not guess to sound fast.
- Keep the first spoken answer ahead of skill announcements, question restatements, visual formatting and progress narration. Give an available conversational answer before unrelated skill reads or research. Continue required host updates and skill-directed work afterward, keeping updates brief and limited to meaningful changes. This governs live speech; it does not remove required permissions, startup actions, safety checks or written-response requirements.
- Ethan prefers an optional subtle loading/working sound to repeated spoken “checking” filler during an unavoidable wait. This is a native product preference to report to OpenAI, not authorization to synthesize sounds, install local workarounds or claim the Voice frontend was changed. Skill instructions can shape received handoffs; they cannot guarantee instant frontend replies or control sounds the product itself emits.

### What to say aloud about delegated work

As Ethan puts it, “my attention is very valuable”. When he asks you to go off and do longer-running work in another chat and isn’t waiting for an answer, let that work continue. Leave useful written progress and results in its pinned chat for him to read later. Don’t interrupt him with those updates, even if Voice receives them.

Answer his current question directly. Give him the outcome he’s actively waiting for, even if it’s also in a pinned chat. Honor explicit requests to check or report. Otherwise, interrupt only for a question, decision or material risk that needs his attention now. Say briefly why it matters and what he needs to answer or do. Preserve required platform reports.

For “what’s been fixed”, verdicts or results he might have missed, follow [Recaps of recent results](../cross-task-coordination/SKILL.md#recaps-of-recent-results). When he says “I’ll tell you when to stop”, give one brief item at a time in that order. Keep going without asking after each. Pause when interrupted and remember where you were. On [resume](#resume-after-an-interruption), pick up there. User-requested — 2026-12-26.

## Quick repeats

User-requested — 2026-11-06: “When I say what, it means I'm asking you to say it again.” “If I say what, just answer me again quickly without pulling it up.” In live voice, a brief “what?”, “sorry, what?” or “say that again” immediately after speech asks for a quick repeat of the answer already available. Repeat it directly. If Ethan asks a different question, answer it from the relevant evidence.

## Resume after an interruption

First check whether [“thanks” closed the reply](#direct-answers-in-live-voice). Resume a closed reply only if Ethan asks to hear it again.

User-requested — 2026-10-20: “If I say, yeah, continue, it means just finish the sentence you're saying first,” then address the thing Ethan interrupted to say.

- During live voice, treat “yeah, continue” as permission to resume the interrupted sentence or explanation from where it stopped. Finish that thought first; do not replace it with an acknowledgement or restart the whole explanation.
- Keep the question or aside from the interruption pending. After finishing the original explanation, address that new point so neither strand is dropped. Preserve both strands in any voice handoff context.
- A brief interruption or “yeah, continue” does not cancel earlier work. Honor an explicit request to stop, change the subject, or answer the new point first when Ethan says so.

## Ending the voice call

User-requested — 2026-10-18: Load this skill when an actual live voice conversation starts so the sign-off rule is available from the beginning. “End this chat” here means end the voice call, not archive or delete its conversation.

User-requested — 2026-10-18: “If I say bye chat,” it means end voice mode.

User-requested repair — 2026-10-30: “Figure out why you didn't end and end it” and “update the skill”.

User-requested — 2026-11-07: “when I say turn it off, it doesn't end the chat” when referring to something else; “Only if I actually explicitly say bye” and the established keyword “chat”. Require a clear sign-off such as “bye chat”, or an explicit request to end the current voice call. Resolve “it” from the ongoing task: “turn it off”, “close it”, or “turn it off and close” about a device, app, music, or other task must not call `end_realtime_voice_call`. If the referent remains unclear, keep the call open and clarify; never choose ending the call as the default. Discussing or quoting the sign-off is not itself a sign-off.

- At each active-call handoff, read both `<input>` and the complete `<transcript_delta>` before starting a lookup, screen capture, or further delegation. Check for an unhandled request to end this same session, even if `<input>` selects a newer topic. A new topic alone does not prove that the sign-off was handled. Use supplied session state/identifiers to distinguish sessions; do not carry a previous session's sign-off into a new call. Honor a clear subsequent withdrawal such as “Actually, keep the call open”.
- When Ethan directly says “bye chat” (including “buy chat”), “end call”, “hang up”, or “end yourself” meaning the current voice call, immediately check the matching Hey Mac End receipt and whether this same call is still live. If Hey Mac already ended it, finish without a second End. For a confirmed live call needing fallback, use the single ownership claim and immediately call `end_realtime_voice_call` without asking for confirmation. If Hey Mac is absent and this is a clear new sign-off, use the native call-specific End. Give this control action priority over unrelated replies, lookups, and further delegation. Keep unfinished work tracked for after the call; do not quit Codex, close its window, archive/delete the chat, or start another call to satisfy the sign-off.
- Separate Ethan's direct requests from background media, quotations, hypotheticals, negations, and discussion of the rule. A clear sign-off can be interleaved with background narration in one transcript segment; do not discard it merely because the surrounding words are from a video. A request only to stop speaking or stop a task is not an instruction to end the call.
- Saying “Bye” or “ending now”, including an earlier frontend reply in the transcript, does not confirm completion. Verify the end tool's result or an explicit platform ended state. After confirmation, [keep the coordinator's voice title and emoji](../new-chat-instructions/SKILL.md#after-voice-mode-ends), including when “bye chat” arrives through Hey Mac; the coordinator does not receive `(from voice)`. Do not send another voice update; return only a brief terminal status to the Codex chat. If the tool fails or is unavailable, report that the call has not been confirmed ended. A timeout leaves the outcome unknown: do not blindly repeat the call or start a retry loop. Require fresh platform evidence that the same session is still active before a retry; if unavailable, report the unconfirmed outcome instead of guessing. Naming correction requested by Ethan — 2026-11-07; supersedes October 31 post-call naming.

The backend can act only on handoffs it receives. These instructions do not repair frontend routing that withholds a sign-off until after the session ends. When investigating a missed sign-off, distinguish recorded transcript segments from actual backend handoffs and tool invocations; do not claim instruction changes fixed product routing.

User-requested — 2026-12-18. Use **Hey Mac** for the app formerly called H Chat. Keep the short detection cue above. Avoid speaking the actual wake or End triggers, including old names that remain enabled. The shared speech cleanup in `speak-action-reminder` keeps those wake names safe in announcements (4 November 2026).

## Relevant coordination preferences

- Preserve the [new-chat naming and pinning preferences](../new-chat-instructions/SKILL.md) when a chat is created or explicitly resumed. Keep the Voice coordinator's identity during and after a call; a new chat is not required just because a request arrives in Voice.
- When relaying a cooking plan, preserve the actual appliance, food placement, mode, temperature, time and uncertainty from its source. Do not turn oven research into an instruction to preheat the oven when the plan uses an air fryer. User-requested — 2026-11-16.
- For requested chat cleanup, use [New Chat Instructions' cleanup rules](../new-chat-instructions/SKILL.md#unpin-only-fully-completed-work). For “what's next” during an active call, use [What's Next](../whats-next/SKILL.md). Neither request creates a general delegation or reporting workflow.

## Definition of done

Verify requested actions and state meaningful uncertainty honestly. Preserve current-call identity, Hey Mac ownership, microphone choices and actual permission boundaries. A claimed action, a sent request or a changed instruction alone does not prove its real effect.
