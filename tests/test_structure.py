"""The package holds together: links, intents, agents and brand neutrality."""

import json
import os
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parent.parent
WORKSHOP = ROOT / "skills/feature-launch-workshop"
SKIP = (WORKSHOP, ROOT / "data/local", ROOT / ".claude", ROOT / ".git")
sys.path.insert(0, str(ROOT / "scripts"))
import check_setup  # noqa: E402


def files(*patterns):
    return [path for pattern in patterns for path in sorted(ROOT.rglob(pattern))
            if not any(path.is_relative_to(skipped) for skipped in SKIP)]


def frontmatter(path):
    match = re.match(r"---\n(.*?)\n---\n", path.read_text(encoding="utf-8"), re.DOTALL)
    return dict(re.findall(r"^(\w+): *(.*)$", match.group(1), re.MULTILINE)) if match else {}


class StructureTests(unittest.TestCase):
    def test_links_resolve(self):
        for path in files("*.md"):
            for link in re.findall(r"\]\(([^)\s]+)\)", path.read_text(encoding="utf-8")):
                if re.match(r"\w+:", link) or link.startswith("#"):
                    continue
                with self.subTest(file=str(path.relative_to(ROOT)), link=link):
                    self.assertTrue((path.parent / link.split("#")[0]).exists())

    def test_skills_and_agents_are_named_and_described(self):
        found = [(path, path.parent.name) for path in files("SKILL.md")]
        found += [(path, path.stem) for path in sorted((ROOT / "agents").glob("*.md"))]
        self.assertGreater(len(found), 10)
        for path, name in found:
            with self.subTest(name=name):
                self.assertEqual(frontmatter(path).get("name"), name)
                self.assertGreater(len(frontmatter(path).get("description", "")), 60)

    def test_every_intent_reaches_a_workflow(self):
        lead = ROOT / "skills/marketing-lead"
        routing = json.loads((lead / "routing.json").read_text(encoding="utf-8"))
        table = (lead / "SKILL.md").read_text(encoding="utf-8")
        ids = [intent["id"] for intent in routing["intents"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn(routing["default"], ids)
        for intent in routing["intents"]:
            with self.subTest(intent=intent["id"]):
                self.assertTrue(intent["when"] and intent["not_when"])
                self.assertGreaterEqual(len(intent["examples"]), 3)
                self.assertIn(f"| {intent['workflow']} |", table)
                if intent["workflow"] != "status":
                    self.assertTrue((ROOT / "skills" / intent["workflow"] / "SKILL.md").is_file())
        cases = json.loads((ROOT / "tests/routing_cases.json").read_text(encoding="utf-8"))
        self.assertEqual({case["expected"] for case in cases}, {*ids, "out_of_scope"})

    def test_every_channel_guide_is_offered(self):
        skill = (ROOT / "skills/create-content/SKILL.md").read_text(encoding="utf-8")
        for guide in (ROOT / "skills/create-content/channels").glob("*.md"):
            self.assertIn(f"channels/{guide.name}", skill)

    def test_reviewers_cannot_edit_the_draft_or_run_commands(self):
        for name in ("fact-checker", "brand-guardian", "completeness-reviewer"):
            tools = frontmatter(ROOT / f"agents/{name}.md")["tools"].split(", ")
            self.assertFalse({"Edit", "Bash", "Agent"} & set(tools), name)

    def test_the_auditor_only_reads(self):
        self.assertEqual(frontmatter(ROOT / "agents/skill-auditor.md")["tools"], "Read, Glob, Grep")

    def test_working_files_name_no_real_brand(self):
        pattern = re.compile(r"base\s?44|\bwix\b|base ?grow|ask_grow|monday\.com", re.IGNORECASE)
        for folder in ("agents", "brand", "hooks", "memory", "scripts", "skills", "data/templates"):
            for path in sorted((ROOT / folder).rglob("*")):
                if path.suffix in (".md", ".json", ".py") and not path.is_relative_to(WORKSHOP):
                    with self.subTest(file=str(path.relative_to(ROOT))):
                        self.assertIsNone(pattern.search(path.read_text(encoding="utf-8")))

    @unittest.skipUnless(os.environ.get("EMPTY_BOX"), "forks fill their box; set EMPTY_BOX=1 to check the original")
    def test_box_ships_empty(self):
        for path in sorted((ROOT / "brand").glob("*.md")):
            with self.subTest(file=path.name):
                self.assertTrue(check_setup.inspect_file(path))
        self.assertIn("No lessons have been selected yet", (ROOT / "memory/patterns.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
