# Your first 15 minutes

You need Claude Code, your website and one thing you want to write. [Install the starter](README.md#start-in-claude-code) first.

## 1. Say hello

Open an empty project folder in Claude Code and paste this with your own details:

> Set this up for my company. Our site is ____. The first piece I need is ____.

No website? Attach a product document, or say what you sell and to whom.

## 2. Correct what it learned

The lead reads your site and fills four files in `brand/`. It then shows you a summary and asks up to three questions.

Look closely at anything marked `(assumption)` or `unknown`. A correction here improves everything you make later.

## 3. Read your first piece

You get the exact copy, what each reviewer found and what nobody could verify. Then choose:

- **"Approved"** records your decision for that exact version. Claude Code may ask you to confirm.
- **"Change the opening"** sends it back and reviews the new version.

## 4. Publish it yourself

The starter never posts. After you publish, share the link:

> I published it: https://…

A week later, bring the numbers and ask what worked.

## If something stops

| You see | Do this |
|---|---|
| "Finish the brand box and brief" | Ask "What's missing?" The lead lists the gaps |
| A review is blocked | It needs a fact or decision only you have. Answer it, or cut the claim |
| Reviews are stale | Something changed after the review. Ask the lead to review it again |
| You lost your place | Ask "Where were we?" |

To check progress yourself with a cloned copy, run this from your project folder:

```sh
python3 ../marketing-engineering-starter/scripts/campaign.py status
```
