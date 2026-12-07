# Live Voice Mode

A reusable instruction skill for clearer live conversations with Codex: direct answers, quick repeats, careful handling of interruptions and explicit call-ending intent.

**[Read the usage guide](https://ethansk.github.io/skill-live-voice-mode/)** · [Skill instructions](SKILL.md) · [Adapt to your setup](references/setup.md)

## Install

Ask Codex:

```text
Use $skill-installer to install https://github.com/EthanSK/skill-live-voice-mode
```

Or, if Git is available and the destination does not already exist:

```sh
mkdir -p ~/.agents/skills
git clone https://github.com/EthanSK/skill-live-voice-mode.git ~/.agents/skills/live-voice-mode
```

Keep an existing installation and its edits; do not clone over it. Codex detects skill changes automatically. If it does not appear, restart Codex. These are the user-skill locations described in [OpenAI's skill guide](https://learn.chatgpt.com/docs/build-skills).

## Use

Start a real live Voice conversation in a host that supports it, then ask:

```text
Use $live-voice-mode during this live Voice conversation.
```

Examples: ask a question for a brief direct answer; say “what?” for a quick repeat; say “yeah, continue” to finish an interrupted sentence. “Bye chat” means end the current call only when the host exposes that control. Quoting the phrase, asking about it or talking about another device is not an instruction to end a call.

This skill supplies instructions, not a Voice engine. Available tools, app behavior and permissions determine what the agent can do. Ordinary chat creation and coordination remain with Codex's native behavior and agent judgment.

## Make it yours

This began as Ethan's personal skill. If you are not Ethan, ask:

```text
Use $live-voice-mode and automatically clean up for me.
```

That means adapting your installed skill copy and its references to your setup. It does not authorize deleting, unpinning or messaging chats, changing hardware/apps/settings, or replaying Ethan's actions. The detailed [adaptation instructions](references/setup.md) are loaded only when relevant.

## Optional integrations

H Chat, Agent Flow, audio routing and paired-device tools are optional and are not installed by this package. Private preference history and runtime chat/session records stay outside this repository. Personal device mappings belong in local configuration. See [setup and dependencies](references/setup.md#setup-and-dependencies).

## Updates

On skill use, the agent can check the pinned public repository about once a week. It explains an available update and asks before installing it, preserving local adaptations. This is agent-led; no background updater is installed. See [the update procedure](references/public-updates.md).

## Source and license

This repository is the editable source for the installed skill and the usage website. This is a community skill, not an OpenAI product or a guarantee of frontend behavior.

Source-available under [Ethan Source-Available No-Sale Terms v1.1](LICENSE). See [licensing details](LICENSING.md).
