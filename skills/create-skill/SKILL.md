---
name: create-skill
description: Teach this marketing team something new, or audit an addition before it is used or shared. Use when someone wants a repeatable workflow, a new channel or format, a custom skill, or asks whether a skill or a change to this starter fits. Not for writing one piece of copy.
---

# Create a skill

`need → right home → build → check → audit → person tries it`

A new skill joins a working team. It must follow the [fit rules](fit.md), so read them first.

To audit something that already exists, run the automatic check at the end of step 3, then go to step 4.

## 1. Understand the job

Get two or three real requests the person would make, and what a good result looks like. Use what they already said. Ask one question only if the answer would change what you build.

## 2. Choose the smallest home

Most needs do not need a skill. Use the first row that fits, and say why.

| The need | Put it in |
|---|---|
| A fact, a banned phrase or a voice preference | The matching file in `brand/`, through [Onboarding](../onboarding/SKILL.md) |
| A lesson from results | `memory/patterns.md`, once the person agrees to the entry |
| Another channel or format for copy | `brand/channels.md`, once the person agrees to the entry |
| A repeatable job with its own steps | A new skill |

A new skill lives in the person's project, at `.claude/skills/<name>/SKILL.md`. Never add it to an installed copy of this starter, because an update would delete it. Claude Code may ask the person to allow this file. If it cannot be saved there, save it in `skill-drafts/<name>/` in the project and tell them it is not active until they move it.

Only when the person is working on a copy of the starter itself, use its own folders instead: a channel guide in `skills/create-content/channels/`, or a skill in `skills/<name>/` with an intent in `routing.json`, a row in the lead's workflow table and test requests in `tests/routing_cases.json`.

## 3. Build it

Show the name, the job and what it will not do. If the person asked you to build it, continue without waiting.

- **Name:** short, lowercase and hyphenated. The folder has the same name.
- **Description:** what it does, when to use it in the person's own kind of words, and what it is not for. This is the only part read before the skill is chosen.
- **Body:** the steps in order, what each one produces, and where it stops for the person. Explain why when a step is easy to skip. Leave out what any capable assistant already knows.
- **Extra files:** only when a step needs them. Use a script for work that must come out the same every time, and run it before you finish.

A skill that produces copy does not write or review it itself. It gathers what is special about the job, then hands each piece to the `marketing-lead` skill, saying which skill it comes from, for the brief, draft, three reviews and decision.

Then run the automatic check and fix what it lists:

```sh
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/check_skill.py" <skill folder>
```

## 4. Audit it

Give the [skill auditor](../../agents/skill-auditor.md) the skill folder, or the changed files and their diff, with the output of the automatic check. Also give it these paths, because it starts outside the starter's folder: `${CLAUDE_PLUGIN_ROOT}/skills/create-skill/fit.md`, `${CLAUDE_PLUGIN_ROOT}/skills/marketing-lead/routing.json` and `${CLAUDE_PLUGIN_ROOT}/skills`. Run it in its own context. Do not pass on your reasoning. If a separate agent is not available, audit in a fresh pass and say that the context was shared. If the automatic check cannot run, tell the auditor and the person.

If the verdict is `blocked`, stop and ask the person. Otherwise fix what it finds and audit again. After three failed audits, stop and show the person what is left.

## 5. Hand it over

Tell the person, in a few lines:

- what to say to use it, with one example
- what it does and where it stops for them
- what the auditor found and what was not tested

Ask them to try one real request in a new session, because a new skill may not load in this one. An audit shows that it fits. Only real use shows that it helps.

Sharing or publishing the skill is their decision.
