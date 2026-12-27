---
name: onboarding
description: Set up a new brand from its website or documents, then produce a first piece. Use when someone is starting out, the brand box is empty, or product, audience, voice, rules or visual style need updating.
---

# Onboarding

Take the person from an empty box to a first reviewed piece. Do the reading and drafting yourself. They should correct a filled box, not complete a form.

## 1. Open the box

```sh
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/campaign.py" init
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/check_setup.py" --root .
```

`init` adds blank files and never replaces existing ones. If some files are already filled, work only on the gaps or the change they asked for.

Ask for two things in one message, skipping anything they already gave:

1. A website, or documents that describe the product.
2. The first piece they want to make.

If they have neither a site nor documents, ask what they sell, to whom, and for one paragraph they are proud of.

## 2. Read, then fill

Read the home page, product page, pricing page and one or two pieces of their own writing. Stay on the sources they named and their own site. If a page will not load, note it and move on.

Follow the links you find in the site's own menus, footer and `sitemap.xml`. Never guess an address. As you read, collect the pages someone might be sent to, such as each main product or feature page, pricing, sign-up and help. List the exact addresses that loaded under destinations in `brand/product.md`, with a few words on what each one shows.

Fill the files in this order, replacing every `{{MARKER}}`:

| File | What good looks like |
|---|---|
| `brand/product.md` | Each claim has an exact quote, a link and the date you checked it |
| `brand/audience.md` | One audience in one situation, with evidence kept apart from guesses |
| `brand/voice-guide.md` | Habits shown with real lines from their writing |
| `brand/rules.md` | The starter rules plus one rule specific to this brand |

- Mark what you worked out yourself as `(assumption)`. A website shows how a company sells. It does not prove why customers buy.
- Write `unknown` where the sources are silent. Never fill a gap from general knowledge of the company or its market.
- Give prices with their currency, billing period and conditions.
- If you have a website, also [learn the look](design.md) and fill `brand/DESIGN.md`. It is optional, so do not hold up the first piece if it fails.
- `brand/channels.md` is optional. Leave it for later.

## 3. Confirm what matters

Run `check_setup.py` again and fix what it lists. Then show a short summary: the product in one line, the audience, three voice habits, and the claims you can safely make. Ask at most three questions, choosing assumptions that would change the copy. Save the answers.

If nobody is available to answer, keep the assumptions marked and continue. Say so in the result.

## 4. Make the first piece

Go straight to [Create content](../create-content/SKILL.md) with the piece they asked for. If they did not name one, suggest one that uses the strongest supported claim.

Onboarding is finished when the box is ready and the first piece has reached the person for a decision.
