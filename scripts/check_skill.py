#!/usr/bin/env python3
"""Check a skill for problems a script can find: naming, links, leftovers, secrets and reachability.

It cannot tell whether the skill is useful or follows the fit rules. The skill auditor judges that.
"""

from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
import re
import sys

from check_setup import placeholders

PACKAGE = Path(__file__).resolve().parent.parent
MAX_LINES = 200
TEXT = {".md", ".py", ".json", ".sh", ".js", ".txt", ".yaml", ".yml", ".html", ".css", ".csv"}
PRIVATE = {
    "personal folder path": re.compile(r"(?:/Users/|/home/|[A-Z]:\\Users\\)[\w.-]+"),
    "possible password or key": re.compile(
        r"\bsk-[\w-]{20,}|\bgh[opsur]_\w{20,}|\bAKIA[0-9A-Z]{16}\b|\bxox[abp]-[\w-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY"
        r"|(?i:\b(?:api[_-]?key|password|secret|token))[\"']?\s*[:=]\s*[\"'][^\"'\s{}<>$]{12,}[\"']"),
}


def frontmatter(text: str) -> dict[str, str]:
    """Read simple `key: value` lines, including folded values."""
    match = re.match(r"---\r?\n(.*?)\r?\n---\r?\n", text, re.DOTALL)
    values: dict[str, str] = {}
    key = None
    for line in match[1].splitlines() if match else []:
        if pair := re.match(r"([\w-]+):\s*(.*)$", line):
            key = pair[1]
            values[key] = "" if pair[2] in (">", "|", ">-", "|-") else pair[2].strip("\"'")
        elif key and line.strip():
            values[key] = f"{values[key]} {line.strip()}".strip()
    return values


def reachable(name: str) -> list[str]:
    """A skill inside the starter must be connected to the lead."""
    lead = PACKAGE / "skills/marketing-lead"
    routing = json.loads((lead / "routing.json").read_text(encoding="utf-8"))
    problems = []
    if name not in [intent["workflow"] for intent in routing["intents"]]:
        problems.append("no intent in skills/marketing-lead/routing.json leads to it")
    if f"| {name} |" not in (lead / "SKILL.md").read_text(encoding="utf-8"):
        problems.append("it is missing from the workflow table in skills/marketing-lead/SKILL.md")
    return problems


def check(folder: Path) -> list[str]:
    folder = folder.resolve()
    main = folder / "SKILL.md"
    if not main.is_file():
        return [f"{main} does not exist"]
    text = main.read_text(encoding="utf-8")
    values = frontmatter(text)
    problems = []
    if values.get("name") != folder.name:
        problems.append(f"name in SKILL.md is {values.get('name')!r}, but the folder is {folder.name!r}")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", folder.name) or len(folder.name) > 64:
        problems.append("the name must be short, lowercase and hyphenated")
    length = len(values.get("description", ""))
    if not 60 <= length <= 1024:
        problems.append(f"the description has {length} characters; use 60 to 1024")
    if (lines := len(text.splitlines())) > MAX_LINES:
        problems.append(f"SKILL.md has {lines} lines; use {MAX_LINES} or fewer and move detail to another file")
    inside = folder.parent == PACKAGE / "skills"
    if inside and folder.name != "marketing-lead":
        problems += reachable(folder.name)
    if not inside and (PACKAGE / "skills" / folder.name).is_dir():
        problems.append("the starter already has a skill with this name")

    for path in sorted(folder.rglob("*")):
        if not path.is_file() or path.suffix not in TEXT:
            continue
        shown = path.relative_to(folder).as_posix()
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeError:
            problems.append(f"{shown} is not readable text")
            continue
        prose = re.sub(r"`[^`\n]+`", "", content) if path.suffix == ".md" else content  # Quoted markers are examples.
        problems += [f"{shown} line {line}: unfinished {token}" for line, token in placeholders(prose)]
        for label, pattern in PRIVATE.items():
            for match in pattern.finditer(content):  # Never print the value itself.
                problems.append(f"{shown} line {content.count(chr(10), 0, match.start()) + 1}: {label}")
        if path.suffix == ".md":
            for link in re.findall(r"\]\(([^)\s]+)\)", content):
                if link.startswith("${CLAUDE_PLUGIN_ROOT}") and not inside:
                    problems.append(f"{shown}: a project skill cannot link into the starter; name the skill instead")
                if not re.match(r"[\w+.-]+:|#|\$", link) and not (path.parent / link.split("#")[0]).exists():
                    problems.append(f"{shown}: broken link {link}")
        if path.suffix == ".py":
            try:
                ast.parse(content)
            except SyntaxError as exc:
                problems.append(f"{shown} line {exc.lineno}: Python syntax error")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path, nargs="+", help="Folder that holds SKILL.md")
    failed = False
    for folder in parser.parse_args().folder:
        problems = check(folder)
        failed |= bool(problems)
        print(f"{folder.name}: " + (f"{len(problems)} to fix" if problems else "no automatic problems found"))
        for problem in problems:
            print(f"  - {problem}")
    print("This does not judge fit or quality. The skill auditor does.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
