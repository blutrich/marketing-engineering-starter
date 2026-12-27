#!/usr/bin/env python3
"""Claude Code hooks: show where work stands, and guard two steps.

1. A draft cannot be written while the brand box or the brief is unfinished.
2. Recording an approval or a publication asks the person first.

These cover Claude's file tools and ordinary commands. They are guardrails against
skipped steps, not a security boundary. The campaign engine checks again.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import campaign  # noqa: E402

DECISION = re.compile(r"campaign\.py\b.*?\s(?:decide|publish)\s", re.DOTALL)


def permission(decision: str, reason: str) -> dict:
    return {"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": decision,
        "permissionDecisionReason": reason,
    }}


def before_tool(event: dict, root: Path) -> dict | None:
    values = event.get("tool_input") or {}
    if event.get("tool_name") == "Bash":
        if DECISION.search(values.get("command", "") + " "):
            return permission("ask", "This records a human decision. Allow it only if you made that decision.")
        return None
    target = Path(values.get("file_path") or "")
    if not target.is_absolute():
        target = root / target
    target = target.resolve()
    if target.name != "draft.md" or target.parent.parent != root / campaign.CAMPAIGNS:
        return None
    problems = campaign.brand_gaps(root) + campaign.campaign_gaps(
        root, target.parent.name, ("sources.md", "brief.md"))
    if not problems:
        return None
    shown = "; ".join(problems[:4]) + (f"; and {len(problems) - 4} more" if len(problems) > 4 else "")
    return permission("deny", f"Finish the brand box and brief before drafting. {shown}")


def session_start(root: Path) -> dict | None:
    if not (root / "brand/voice-guide.md").is_file():
        return None  # Not a project that uses this starter.
    state = campaign.overview(root)
    lines = ["Marketing starter status."]
    lines.append("Brand box: ready." if state["brand_ready"] else
                 "Brand box: not filled. Marketing requests start with the onboarding workflow.")
    lines += [f"Campaign {item['campaign']}: {item['phase']}. Next: {item['next']}"
              for item in state["campaigns"] if item["phase"] != "published"][:5]
    lines.append("For marketing requests, use the marketing-lead skill.")
    return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "\n".join(lines)}}


def main() -> int:
    try:
        event = json.load(sys.stdin)
        root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or ".").resolve()
        handler = {"PreToolUse": lambda: before_tool(event, root),
                   "SessionStart": lambda: session_start(root)}.get(event.get("hook_event_name"))
        if handler and (output := handler()):
            print(json.dumps(output))
        return 0
    except Exception as exc:  # A broken guard must not stop unrelated work; the engine still checks.
        print(f"marketing starter hook: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
