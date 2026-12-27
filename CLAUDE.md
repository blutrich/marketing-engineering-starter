# Working in this repository

**Marketing request?** Follow [the marketing lead](skills/marketing-lead/SKILL.md). It owns the workflow and its rules. In those files, `${CLAUDE_PLUGIN_ROOT}` means this folder.

**Changing the starter itself?** Edit the files directly. Blank brand markers are intentional, so do not interview anyone or fill them in.

## When changing the starter

- Keep it brand-neutral. Real company details never go into skills, agents, templates or tests.
- Keep one owner per rule. The lead owns intent and human decisions, `create-content` owns the production steps, `scripts/campaign.py` owns state, and each agent owns its own job.
- Keep it small. A new channel is one guide. Do not add a skill when a guide will do.
- The engine uses only the Python standard library and supports Python 3.10.
- Run `python3 -m unittest discover -s tests` before finishing.
- `skills/feature-launch-workshop/` is a separate exercise with its own instructions.
