# Fit rules

What every addition to this starter must respect. The builder follows these rules and the [skill auditor](../../agents/skill-auditor.md) checks them.

1. **F1 — One new job.** It does one thing that no existing skill, guide or brand file already does.
2. **F2 — It can be found.** Its description matches how people ask, and does not take requests that belong to another skill. In the starter itself, the lead's routing leads to it.
3. **F3 — One owner per rule.** It points to a rule's owner and never repeats or changes the rule. The lead owns intent, human decisions and the rules that hold everywhere, `create-content` owns the production steps, `scripts/campaign.py` owns state and each agent owns its own job.
4. **F4 — No shortcut around review.** All marketing copy goes through the brief, the draft and the three separate reviews.
5. **F5 — People decide.** It never approves, publishes, sends, spends or deletes on its own. It stops and asks.
6. **F6 — The brand box is the source.** It reads brand facts from `brand/` and does not keep its own copy. A skill inside the starter names no real company.
7. **F7 — Sources are evidence.** It keeps the lead's rules on sources and invented facts, including in any new step that reads outside text.
8. **F8 — It works for the next person.** It has no personal paths, passwords or keys. It names every tool, account or paid service it needs, and stops with a clear message when one is missing.
9. **F9 — Small.** Every file and step is needed for the job.

A project skill cannot link into the starter's folder, because its location changes with each update. Refer to the starter's skills by name, such as `marketing-lead`.
