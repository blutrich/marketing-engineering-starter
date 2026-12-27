---
name: create-content
description: Turn a request into a sourced brief, a draft and three separate reviews, ending at a human decision. Use for LinkedIn posts, emails, landing pages and rewrites of existing marketing copy.
---

# Create content

`request → brief → draft → three reviews → human decision`

The campaign engine decides which step comes next. After every step, run its `status` command and follow the `next` line:

```sh
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/campaign.py" status <short-name>
```

## 1. Brief

Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/campaign.py" new <short-name> --channel <channel>`. Fill `sources.md`, then `brief.md`, in `data/local/<short-name>/`.

Use what the request, the brand box and `memory/patterns.md` already answer. Ask one question only when the answer would change the message. Choose one reader, one message and one action. List every claim with its source and whether it is available now, limited or planned. A scenario or example on a website is not proof that the product does it.

Check facts that change often, such as price and availability, against the live source.

For the action, use a page listed under destinations in `brand/product.md`. If the page you need is not there, look for it in the site's menus, links and `sitemap.xml`. Open it and confirm it fits before you use it. Never guess an address.

## 2. Draft

Give the [writer](../../agents/writer.md) the campaign folder and the channel guide:

- [LinkedIn](channels/linkedin.md)
- [Email](channels/email.md)
- [Landing page](channels/landing-page.md)

For another channel, use `brand/channels.md` if it covers it. Otherwise tell the person there is no guide and ask for an example to follow.

## 3. Review

Get the fingerprint from `status`. Send it with the campaign folder to all three reviewers at the same time, each in its own context:

- [Fact checker](../../agents/fact-checker.md)
- [Brand guardian](../../agents/brand-guardian.md)
- [Completeness reviewer](../../agents/completeness-reviewer.md)

Do not pass on the writer's reasoning or another reviewer's result. If separate agents are not available, do three separate passes and say in each record that the context was shared.

Each reviewer writes `review-<gate>.md`. Record all three:

```sh
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/campaign.py" review <short-name> facts
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/campaign.py" review <short-name> voice
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/campaign.py" review <short-name> completeness
```

Recording moves each file into `reviews/`, so the findings for every version are kept. Never edit a reviewer's file to make it pass.

## 4. Revise or decide

- `revise`: send all findings to the writer together, asking it to apply each suggested fix unless it breaks a fact or a rule. Then run all three reviews on the new fingerprint.
- `escalate`: stop. Three versions have failed, or a reviewer is blocked on something only the person knows. Show the open findings, recommend one fix and ask. If nobody can answer, end here and say the copy is not approved. The script refuses more versions until the person's request is recorded.
- `decision`: return to the [lead](../marketing-lead/SKILL.md) and ask the person.
