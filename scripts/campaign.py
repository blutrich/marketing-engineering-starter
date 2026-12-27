#!/usr/bin/env python3
"""Local campaign engine: tracks each campaign and enforces the order of work.

It binds reviews and approval to a fingerprint of the exact draft, brief, sources
and brand files. Change any of them and earlier reviews stop counting.

Python 3.10+, standard library only. It never calls a model, uses the network or
publishes. It cannot judge whether a claim is true or prove who approved it.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
from urllib.parse import urlparse

import check_setup

PACKAGE = Path(__file__).resolve().parent.parent
CAMPAIGNS = Path("data/local")
GATES = ("facts", "voice", "completeness")
VERDICTS = ("pass", "needs_changes", "blocked")
VOICE_PASS = 9.0
MAX_FAILED_VERSIONS = 3
OPTIONAL_BRAND = ("brand/channels.md", "brand/DESIGN.md")
TEMPLATES = {
    "brief.md": "campaign-brief.md",
    "sources.md": "source-register.md",
    "draft.md": "content-draft.md",
}
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


class CampaignError(Exception):
    """A problem the operator can fix. Shown without a traceback."""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def write_atomic(path: Path, text: str) -> None:
    """Replace a file in one step, so an interrupted run never leaves half a record."""
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(text)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def folder(root: Path, slug: str) -> Path:
    if not SLUG.fullmatch(slug):
        raise CampaignError(
            f"Invalid campaign name {slug!r}. Use lowercase words joined by hyphens, such as spring-launch."
        )
    return root / CAMPAIGNS / slug


def load(root: Path, slug: str) -> dict:
    path = folder(root, slug) / "campaign.json"
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise CampaignError(f"No campaign named {slug!r}. Create it with: campaign.py new {slug}") from None
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise CampaignError(f"Cannot read {path}: {exc}") from exc
    if not isinstance(state, dict) or not isinstance(state.get("reviews"), dict) \
            or not isinstance(state.get("failed_versions"), list):
        raise CampaignError(f"{path} is not a valid campaign record.")
    return state


def save(root: Path, slug: str, state: dict) -> None:
    write_atomic(
        folder(root, slug) / "campaign.json",
        json.dumps(state, indent=2, ensure_ascii=False) + "\n",
    )


def log(root: Path, slug: str, event: str) -> None:
    path = root / "activity-log.md"
    if not path.exists():
        path.write_text(
            "# Activity log\n\nWritten by the campaign engine.\n\n"
            "| Time (UTC) | Campaign | Event |\n|---|---|---|\n",
            encoding="utf-8",
        )
    cell = " ".join(event.split()).replace("|", "\\|")
    with path.open("a", encoding="utf-8") as stream:
        stream.write(f"| {now()} | {slug} | {cell} |\n")


def gaps(root: Path, names: list[str]) -> list[str]:
    return [f"{name}: {finding}" for name in names for finding in check_setup.inspect_file(root / name)]


def brand_gaps(root: Path) -> list[str]:
    return gaps(root, list(check_setup.REQUIRED_FILES))


def campaign_gaps(root: Path, slug: str, names: tuple[str, ...]) -> list[str]:
    return gaps(root, [str(CAMPAIGNS / slug / name) for name in names])


def fingerprint(root: Path, slug: str) -> str:
    """Hash names and exact bytes, length-prefixed so contents cannot shift between files."""
    names = [str(CAMPAIGNS / slug / name) for name in TEMPLATES]
    names += check_setup.REQUIRED_FILES
    names += [name for name in OPTIONAL_BRAND if (root / name).is_file()]
    digest = hashlib.sha256()
    for name in names:
        try:
            content = (root / name).read_bytes()
        except OSError as exc:
            raise CampaignError(f"Cannot read {name}: {exc.strerror}") from exc
        for part in (name.encode(), content):
            digest.update(len(part).to_bytes(8, "big") + part)
    return digest.hexdigest()[:16]


def inspect(root: Path, slug: str) -> dict:
    """Work out where a campaign stands from its files, never from a stored phase."""
    state = load(root, slug)
    result = {"campaign": slug, "channel": state.get("channel"), "fingerprint": None, "problems": []}

    def at(phase: str, action: str, problems: list[str] | None = None) -> dict:
        return {**result, "phase": phase, "next": action, "problems": problems or []}

    if problems := brand_gaps(root):
        return at("setup", "Fill the brand box with the onboarding workflow.", problems)
    if problems := campaign_gaps(root, slug, ("sources.md", "brief.md")):
        return at("brief", "Complete sources.md and brief.md.", problems)
    if problems := campaign_gaps(root, slug, ("draft.md",)):
        return at("draft", "Have the writer complete draft.md.", problems)

    current = fingerprint(root, slug)
    result["fingerprint"] = current
    reviews = {
        gate: review for gate, review in state["reviews"].items()
        if review["fingerprint"] == current
    }
    result["reviews"] = {
        gate: reviews[gate]["verdict"] if gate in reviews
        else "stale" if gate in state["reviews"] else "missing"
        for gate in GATES
    }
    failed = [gate for gate, review in reviews.items() if review["verdict"] != "pass"]
    missing = [gate for gate in GATES if gate not in reviews]
    decision = state.get("decision")
    decided = decision and decision["fingerprint"] == current

    if decided and decision["decision"] == "changes_requested":
        return at("revise", "Apply the requested changes, then review again.", [decision["note"] or "No note given."])
    stopped = len(state["failed_versions"]) >= MAX_FAILED_VERSIONS
    if stopped and current not in state["failed_versions"]:
        return at("escalate", f"{MAX_FAILED_VERSIONS} versions failed, so a new one needs a person's direction. "
                  "Show them the latest findings in reviews/ and record what they want with decide changes_requested.")
    if failed and stopped:
        return at("escalate", "Stop revising. Show the findings to the person and ask what to change.",
                  [f"{gate}: {reviews[gate]['verdict']}" for gate in failed])
    if missing:
        return at("review", f"Run these reviews on fingerprint {current}: {', '.join(missing)}.")
    if any(reviews[gate]["verdict"] == "blocked" for gate in failed):
        return at("escalate", f"A reviewer needs a fact or decision that only the person has. Show the findings in "
                  f"reviews/{current}-*.md and ask. If nobody can answer, stop here.",
                  [f"{gate}: {reviews[gate]['verdict']}" for gate in failed])
    if failed:
        return at("revise", f"Send the findings in reviews/{current}-*.md to the writer, then run all three reviews again.",
                  [f"{gate}: {reviews[gate]['verdict']}" for gate in failed])
    if not decided:
        return at("decision", "All three reviews pass. Show the exact copy to the person and ask for a decision.")
    publication = state.get("publication")
    if publication and publication["fingerprint"] == current:
        return at("published", "Measure the result with the weekly-pulse workflow.")
    return at("approved", "Approved, not published. The person publishes it, then record the link.")


def initialize(root: Path) -> list[str]:
    """Copy the box into a project. Existing files are never replaced."""
    created = []
    for name in ("brand", "memory"):
        for source in sorted((PACKAGE / name).glob("*.md")):
            target = root / name / source.name
            if not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
                created.append(f"{name}/{source.name}")
    local = root / CAMPAIGNS
    local.mkdir(parents=True, exist_ok=True)
    ignore = local / ".gitignore"
    if not ignore.exists():
        ignore.write_text("*\n", encoding="utf-8")
        created.append(str(CAMPAIGNS / ".gitignore"))
    return created


def create(root: Path, slug: str, channel: str) -> Path:
    path = folder(root, slug)
    if not channel.strip():
        raise CampaignError("Name the channel, such as linkedin.")
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        path.mkdir()
    except FileExistsError:
        raise CampaignError(f"{slug!r} already exists. Resume it, or choose another name.") from None
    for name, template in TEMPLATES.items():
        text = (PACKAGE / "data/templates" / template).read_text(encoding="utf-8")
        (path / name).write_text(text.replace("{{CAMPAIGN_ID}}", slug), encoding="utf-8")
    save(root, slug, {
        "version": 1, "channel": channel.strip(), "created": now(),
        "reviews": {}, "failed_versions": [], "decision": None, "publication": None,
    })
    log(root, slug, f"created for {channel}")
    return path


def field(text: str, label: str) -> str:
    values = re.findall(rf"^- {label}:[ \t]*(.*?)[ \t]*$", text, re.MULTILINE)
    if len(values) != 1 or not values[0]:
        raise CampaignError(f"The review needs exactly one filled '- {label}:' line.")
    return values[0].strip("`")


def record_review(root: Path, slug: str, gate: str) -> str:
    current = inspect(root, slug)
    if not current["fingerprint"]:
        raise CampaignError(f"Not ready for review. {current['next']}")
    if current["phase"] == "escalate" and current["fingerprint"] not in load(root, slug)["failed_versions"]:
        raise CampaignError(f"Not reviewed. {current['next']}")
    name = f"review-{gate}.md"
    if problems := campaign_gaps(root, slug, (name,)):
        raise CampaignError("Unfinished review: " + "; ".join(problems))
    path = folder(root, slug) / name
    text = path.read_text(encoding="utf-8")
    if field(text, "Fingerprint") != current["fingerprint"]:
        raise CampaignError(
            f"{name} covers a different version. Review the current one: {current['fingerprint']}."
        )
    verdict = field(text, "Verdict")
    if verdict not in VERDICTS:
        raise CampaignError(f"Verdict must be one of: {', '.join(VERDICTS)}.")
    score = None
    if gate == "voice":
        try:
            score = float(field(text, "Score").removesuffix("/10"))
        except ValueError:
            raise CampaignError("The voice score must be a number from 0 to 10.") from None
        if not 0 <= score <= 10:
            raise CampaignError("The voice score must be a number from 0 to 10.")
        if verdict == "pass" and score < VOICE_PASS:
            raise CampaignError(f"A voice pass needs at least {VOICE_PASS:g}/10. This review scored {score:g}.")
    state = load(root, slug)
    state["reviews"][gate] = {
        "verdict": verdict, "score": score, "fingerprint": current["fingerprint"], "at": now(),
    }
    if verdict != "pass" and current["fingerprint"] not in state["failed_versions"]:
        state["failed_versions"].append(current["fingerprint"])
    # Keep every version's findings, and leave the next reviewer a clean start.
    archive = folder(root, slug) / "reviews" / f"{current['fingerprint']}-{gate}.md"
    archive.parent.mkdir(exist_ok=True)
    write_atomic(archive, text)
    save(root, slug, state)
    path.unlink()
    log(root, slug, f"{gate} review: {verdict}")
    return verdict


def decide(root: Path, slug: str, decision: str, by: str, note: str) -> None:
    current = inspect(root, slug)
    if not by.strip():
        raise CampaignError("Name the person who made the decision.")
    if decision == "approved" and current["phase"] != "decision":
        raise CampaignError(f"Cannot approve during the {current['phase']} phase. {current['next']}")
    if not current["fingerprint"]:
        raise CampaignError(f"There is no finished draft to decide on. {current['next']}")
    state = load(root, slug)
    state["decision"] = {
        "decision": decision, "by": by.strip(), "note": note.strip(),
        "fingerprint": current["fingerprint"], "at": now(),
    }
    if decision == "changes_requested":
        state["failed_versions"] = []
    save(root, slug, state)
    log(root, slug, f"{decision} by {by}")


def publish(root: Path, slug: str, url: str) -> None:
    current = inspect(root, slug)
    if current["phase"] != "approved":
        raise CampaignError(f"Cannot record publication during the {current['phase']} phase. {current['next']}")
    try:
        parsed = urlparse(url)
        valid = parsed.scheme in ("http", "https") and parsed.hostname and not re.search(r"\s", url)
    except ValueError:
        valid = False
    if not valid:
        raise CampaignError("Give the full public link, starting with https://.")
    state = load(root, slug)
    state["publication"] = {"url": url, "fingerprint": current["fingerprint"], "at": now()}
    save(root, slug, state)
    log(root, slug, f"published: {url}")


def names(root: Path) -> list[str]:
    return sorted(path.parent.name for path in (root / CAMPAIGNS).glob("*/campaign.json"))


def overview(root: Path) -> dict:
    campaigns = []
    for slug in names(root):
        try:
            campaigns.append(inspect(root, slug))
        except CampaignError as exc:
            campaigns.append({"campaign": slug, "phase": "error", "next": str(exc), "problems": []})
    return {"brand_ready": not brand_gaps(root), "brand_gaps": brand_gaps(root), "campaigns": campaigns}


def show(result: dict) -> None:
    print(f"{result['campaign']}: {result['phase']}")
    if result.get("fingerprint"):
        print(f"  fingerprint: {result['fingerprint']}")
    if result.get("reviews"):
        print("  reviews: " + ", ".join(f"{gate} {value}" for gate, value in result["reviews"].items()))
    for problem in result["problems"][:8]:
        print(f"  - {problem}")
    if len(result["problems"]) > 8:
        print(f"  - and {len(result['problems']) - 8} more")
    print(f"  next: {result['next']}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--root", type=Path, default=Path(os.environ.get("CLAUDE_PROJECT_DIR") or "."),
                        help="Project holding brand/ and data/local/ (default: the current project).")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="Add the empty box to a project without replacing files.")
    command = commands.add_parser("new", help="Start a campaign.")
    command.add_argument("slug")
    command.add_argument("--channel", required=True)
    command = commands.add_parser("status", help="Show the phase and next action.")
    command.add_argument("slug", nargs="?")
    command.add_argument("--json", action="store_true")
    command = commands.add_parser("review", help="Record a completed review-<gate>.md.")
    command.add_argument("slug")
    command.add_argument("gate", choices=GATES)
    command = commands.add_parser("decide", help="Record a decision a person actually made.")
    command.add_argument("slug")
    command.add_argument("decision", choices=("approved", "changes_requested"))
    command.add_argument("--by", required=True)
    command.add_argument("--note", default="")
    command = commands.add_parser("publish", help="Record the link after a person published.")
    command.add_argument("slug")
    command.add_argument("--url", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = args.root.expanduser().resolve()
    try:
        if not root.is_dir():
            raise CampaignError(f"Not a folder: {root}")
        if args.command == "init":
            created = initialize(root)
            print("Added: " + ", ".join(created) if created else "The box is already here. Nothing replaced.")
            return 0
        if args.command == "status":
            result = inspect(root, args.slug) if args.slug else overview(root)
            if args.json:
                print(json.dumps(result, indent=2, ensure_ascii=False))
            elif args.slug:
                show(result)
            else:
                missing = len(result["brand_gaps"])
                print("Brand box: ready" if result["brand_ready"] else f"Brand box: {missing} gaps to fill")
                for campaign in result["campaigns"]:
                    show(campaign)
                if not result["campaigns"]:
                    print("No campaigns yet.")
            return 0
        if args.command == "new":
            create(root, args.slug, args.channel)
        elif args.command == "review":
            record_review(root, args.slug, args.gate)
        elif args.command == "decide":
            decide(root, args.slug, args.decision, args.by, args.note)
        elif args.command == "publish":
            publish(root, args.slug, args.url)
        show(inspect(root, args.slug))
        return 0
    except (CampaignError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
