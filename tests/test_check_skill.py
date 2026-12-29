"""The automatic skill check, and proof that the starter's own skills pass it."""

from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import check_skill  # noqa: E402

GOOD = """---
name: webinar-kit
description: Plan the invitations and reminders for a webinar. Use when someone announces a webinar. Not for a single post.
---

# Webinar kit

Read `brand/`, then hand each piece to the `marketing-lead` skill.
"""


class CheckSkillTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def problems(self, text=GOOD, name="webinar-kit", **extra) -> str:
        folder = self.root / name
        folder.mkdir()
        (folder / "SKILL.md").write_text(text, encoding="utf-8")
        for file, content in extra.items():
            (folder / file.replace("_", ".")).write_text(content, encoding="utf-8")
        return "\n".join(check_skill.check(folder))

    def test_a_good_project_skill_passes(self):
        self.assertEqual(self.problems(), "")

    def test_a_folded_description_is_read(self):
        self.assertEqual(self.problems(GOOD.replace("description: Plan", "description: >\n  Plan")), "")

    def test_the_starters_own_skills_pass(self):
        for folder in sorted((ROOT / "skills").iterdir()):
            if folder.name != "feature-launch-workshop":  # A separate exercise.
                with self.subTest(skill=folder.name):
                    self.assertEqual(check_skill.check(folder), [])

    def test_a_missing_skill_is_explained(self):
        self.assertIn("does not exist", check_skill.check(self.root / "nothing")[0])

    def test_naming_and_description(self):
        found = self.problems("---\nname: other\ndescription: Short.\n---\n", name="Webinar_Kit")
        for expected in ("but the folder is", "lowercase and hyphenated", "description has 6"):
            self.assertIn(expected, found)

    def test_a_name_already_in_the_starter_is_refused(self):
        self.assertIn("already has a skill", self.problems(GOOD.replace("webinar-kit", "onboarding"), name="onboarding"))

    def test_leftovers_broken_links_and_bad_scripts(self):
        found = self.problems(GOOD + "\n{{CHANNEL_NAME}} [guide](missing.md)\n", run_py="def broken(:\n")
        for expected in ("unfinished {{CHANNEL_NAME}}", "broken link missing.md", "run.py line 1: Python syntax error"):
            self.assertIn(expected, found)

    def test_a_project_skill_cannot_link_into_the_starter(self):
        self.assertIn("name the skill instead", self.problems(GOOD + "\n[x](${CLAUDE_PLUGIN_ROOT}/skills/a.md)\n"))

    def test_private_details_are_found_without_being_repeated(self):
        secret = "abcd1234" * 3
        found = self.problems(GOOD + "\nOpen /Users/" + "dana/list.csv\n", run_py=f'API_KEY = "{secret}"\n')
        self.assertIn("personal folder path", found)
        self.assertIn("run.py line 1: possible password or key", found)
        self.assertNotIn(secret, found)

    def test_a_skill_the_lead_cannot_reach_is_reported(self):
        self.assertEqual(len(check_skill.reachable("webinar-kit")), 2)
        self.assertEqual(check_skill.reachable("create-skill"), [])


if __name__ == "__main__":
    unittest.main()
