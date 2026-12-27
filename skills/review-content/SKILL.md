---
name: review-content
description: Check existing marketing copy for unsupported claims, brand voice and missing details before it goes out. Use when someone already has a draft and wants a verdict, not new copy.
---

# Review content

Check the copy the person supplied. Do not rewrite it unless they ask.

If the brand box already disproves a claim, say no straight away, quote the evidence and offer the full review. Never call copy safe, ready or approved without all three reviews below.

1. Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/campaign.py" new <short-name> --channel <channel>`.
2. Fill `sources.md` and a short `brief.md` from what they gave you. Ask for the evidence behind any claim that has none, or list the claim as unsupported.
3. Put their copy into `draft.md` word for word and complete the claim map.
4. Run the three reviews in step 3 of [Create content](../create-content/SKILL.md) and record them.
5. Report in this order: whether it is safe to send, what must change with the exact wording and the smallest fix, and what could not be checked.

If they ask you to apply the fixes, send the findings to the [writer](../../agents/writer.md) and review the new version again.
