"""The campaign engine and hooks, run the way people and Claude run them."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
BRAND = ROOT / "data/examples/fieldnote/brand"


class Project(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def run_script(self, script, *args, **options):
        env = {**os.environ, "CLAUDE_PROJECT_DIR": str(self.root)}
        return subprocess.run([sys.executable, str(ROOT / script), *args],
                              capture_output=True, text=True, cwd=self.root, env=env, **options)

    def ok(self, *args):
        result = self.run_script("scripts/campaign.py", *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def refused(self, *args, saying):
        result = self.run_script("scripts/campaign.py", *args)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn(saying, result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def hook(self, event):
        result = self.run_script("hooks/guard.py", input=json.dumps(event))
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)["hookSpecificOutput"] if result.stdout else None

    def file(self, name):
        return self.root / "data/local/demo" / name

    def fill(self, *names):
        for name in names:
            path = self.file(name)
            path.write_text(re.sub(r"\{\{[A-Z_]+\}\}", "filled", path.read_text()))

    def status(self):
        return json.loads(self.ok("status", "demo", "--json"))

    def start(self, *filled):
        shutil.copytree(BRAND, self.root / "brand")
        self.ok("new", "demo", "--channel", "linkedin")
        self.fill(*filled)

    def ready(self):
        self.start("sources.md", "brief.md", "draft.md")

    def review(self, gate, verdict="pass", score="9", version=None):
        version = version or self.status()["fingerprint"]
        self.file(f"review-{gate}.md").write_text(
            f"- Fingerprint: {version}\n- Verdict: {verdict}\n- Score: {score}\n\nFindings: none\n")
        return ("review", "demo", gate)

    def pass_all(self):
        for gate in ("facts", "voice", "completeness"):
            self.ok(*self.review(gate))


class EngineTests(Project):
    def test_box_is_added_empty_and_never_overwrites(self):
        self.ok("init")
        voice = self.root / "brand/voice-guide.md"
        self.assertEqual(voice.read_bytes(), (ROOT / "brand/voice-guide.md").read_bytes())
        voice.write_text("ours")
        (self.root / "brand/rules.md").unlink()
        self.ok("init")
        self.assertEqual(voice.read_text(), "ours")
        self.assertTrue((self.root / "brand/rules.md").is_file())
        self.assertEqual((self.root / "data/local/.gitignore").read_text(), "*\n")

    def test_full_path_to_publication(self):
        self.start()
        self.assertEqual(self.status()["phase"], "brief")
        self.fill("sources.md", "brief.md")
        self.assertEqual(self.status()["phase"], "draft")
        self.fill("draft.md")
        self.assertEqual(self.status()["phase"], "review")
        self.pass_all()
        self.assertEqual(self.status()["phase"], "decision")
        self.ok("decide", "demo", "approved", "--by", "Dana")
        self.assertEqual(self.status()["phase"], "approved")
        self.ok("publish", "demo", "--url", "https://example.com/post")
        self.assertEqual(self.status()["phase"], "published")
        self.assertIn("approved by Dana", (self.root / "activity-log.md").read_text())

    def test_empty_brand_blocks_everything(self):
        self.ok("init")
        self.ok("new", "demo", "--channel", "email")
        self.assertEqual(self.status()["phase"], "setup")
        self.refused("review", "demo", "facts", saying="Not ready for review")
        self.refused("decide", "demo", "approved", "--by", "Dana", saying="Cannot approve")

    def test_any_input_change_cancels_reviews_and_approval(self):
        self.ready()
        self.pass_all()
        self.ok("decide", "demo", "approved", "--by", "Dana")
        for path in (self.file("draft.md"), self.file("brief.md"), self.file("sources.md"),
                     self.root / "brand/rules.md", self.root / "brand/DESIGN.md"):
            with self.subTest(path=path.name):
                original = path.read_bytes()
                path.write_bytes(original + b" ")
                status = self.status()
                self.assertEqual(status["phase"], "review")
                self.assertEqual(set(status["reviews"].values()), {"stale"})
                self.refused("publish", "demo", "--url", "https://example.com", saying="Cannot record")
                path.write_bytes(original)
        self.assertEqual(self.status()["phase"], "approved")

    def test_old_review_cannot_be_recorded_for_a_new_draft(self):
        self.ready()
        command = self.review("facts")
        self.file("draft.md").write_text("a new draft")
        self.refused(*command, saying="different version")

    def test_findings_are_kept_and_the_next_reviewer_starts_clean(self):
        self.ready()
        first = self.status()["fingerprint"]
        self.ok(*self.review("facts", "needs_changes"))
        self.assertFalse(self.file("review-facts.md").exists())
        self.file("draft.md").write_text("second try")
        self.ok(*self.review("facts"))
        self.assertEqual(len(list(self.file("reviews").glob("*-facts.md"))), 2)
        self.assertIn("needs_changes", self.file(f"reviews/{first}-facts.md").read_text())

    def test_review_rules(self):
        self.ready()
        self.refused(*self.review("voice", score="8.5"), saying="at least 9/10")
        for score in ("nan", "11", "great"):
            self.refused(*self.review("voice", score=score), saying="0 to 10")
        self.refused(*self.review("facts", verdict="probably"), saying="Verdict must be")
        self.file("review-facts.md").write_text("- Verdict: {{REVIEW_VERDICT}}")
        self.refused("review", "demo", "facts", saying="Unfinished review")
        self.ok(*self.review("facts"))
        self.refused("decide", "demo", "approved", "--by", "Dana", saying="Cannot approve")

    def test_a_blocked_review_goes_to_the_person_not_the_writer(self):
        self.ready()
        self.ok(*self.review("facts", "blocked"))
        self.assertEqual(self.status()["phase"], "review")
        self.ok(*self.review("voice"))
        self.ok(*self.review("completeness"))
        self.assertEqual(self.status()["phase"], "escalate")
        self.assertIn("only the person has", self.status()["next"])
        self.refused("decide", "demo", "approved", "--by", "Dana", saying="Cannot approve")

    def test_three_failed_versions_go_to_the_person(self):
        self.ready()
        self.ok(*self.review("facts", "needs_changes"))
        self.ok(*self.review("voice"))
        self.ok(*self.review("completeness"))
        self.assertEqual(self.status()["phase"], "revise")
        self.file("draft.md").write_text("second try")
        self.ok(*self.review("facts", "needs_changes"))
        self.ok(*self.review("voice"))
        self.ok(*self.review("completeness"))
        self.assertEqual(self.status()["phase"], "revise")
        self.file("draft.md").write_text("third try")
        self.ok(*self.review("facts", "needs_changes"))
        self.assertEqual(self.status()["phase"], "escalate")
        self.ok("decide", "demo", "changes_requested", "--by", "Dana", "--note", "Cut the claim")
        status = self.status()
        self.assertEqual((status["phase"], status["problems"]), ("revise", ["Cut the claim"]))
        self.file("draft.md").write_text("fourth try")
        self.pass_all()
        self.assertEqual(self.status()["phase"], "decision")

    def test_editing_the_draft_does_not_get_around_the_stop(self):
        self.ready()
        for number in range(3):
            self.file("draft.md").write_text(f"version {number}")
            self.ok(*self.review("facts", "needs_changes"))
        self.file("draft.md").write_text("one more try")
        self.assertEqual(self.status()["phase"], "escalate")
        self.refused(*self.review("facts"), saying="person")
        self.ok("decide", "demo", "changes_requested", "--by", "Dana", "--note", "Shorter")
        self.file("draft.md").write_text("what Dana asked for")
        self.pass_all()
        self.assertEqual(self.status()["phase"], "decision")

    def test_bad_input_is_explained(self):
        self.start()
        for slug in ("../escape", "Has Space", "/tmp/x", "a--b"):
            self.refused("new", slug, "--channel", "email", saying="Invalid campaign name")
        self.refused("new", "demo", "--channel", "email", saying="already exists")
        self.refused("status", "ghost", saying="No campaign named")
        self.file("campaign.json").write_text("{broken")
        self.refused("status", "demo", saying="Cannot read")
        self.assertIn("demo: error", self.ok("status"))

    def test_publication_needs_a_real_link(self):
        self.ready()
        self.pass_all()
        self.ok("decide", "demo", "approved", "--by", "Dana")
        for url in ("posted it", "javascript:alert(1)", "https://", "https://[bad"):
            self.refused("publish", "demo", "--url", url, saying="full public link")


class HookTests(Project):
    def write(self, path):
        return self.hook({"hook_event_name": "PreToolUse", "tool_name": "Write",
                          "tool_input": {"file_path": str(path)}})

    def bash(self, command):
        return self.hook({"hook_event_name": "PreToolUse", "tool_name": "Bash",
                          "tool_input": {"command": command}})

    def test_draft_waits_for_brand_and_brief(self):
        self.start()
        self.assertEqual(self.write(self.file("draft.md"))["permissionDecision"], "deny")
        self.assertEqual(self.write("data/local/demo/draft.md")["permissionDecision"], "deny")
        self.assertIsNone(self.write(self.file("brief.md")))
        self.assertIsNone(self.write(self.root / "docs/draft.md"))
        self.fill("sources.md", "brief.md")
        self.assertIsNone(self.write(self.file("draft.md")))

    def test_human_decisions_ask_first(self):
        for command in ("decide demo approved --by Dana", "publish demo --url https://example.com"):
            self.assertEqual(self.bash(f'python3 "/x/campaign.py" {command}')["permissionDecision"], "ask")
        self.assertEqual(self.bash("python3 campaign.py --root . decide demo approved --by D")["permissionDecision"], "ask")
        for command in ("python3 campaign.py status demo", "npm publish", "git status"):
            self.assertIsNone(self.bash(command))

    def test_session_start_is_silent_elsewhere_and_useful_here(self):
        event = {"hook_event_name": "SessionStart"}
        self.assertIsNone(self.hook(event))
        self.start()
        self.assertIn("demo: brief", self.hook(event)["additionalContext"])


if __name__ == "__main__":
    unittest.main()
