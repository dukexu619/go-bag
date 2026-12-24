"""Keeps the skill small, its links alive and its versions in step."""

import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "go-bag"


def markdown_files():
    """Tracked Markdown only, so that somebody's own book in the clone is never read."""
    try:
        listed = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "*.md"],
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True).stdout
    except (OSError, subprocess.CalledProcessError):  # a downloaded copy without git
        return sorted(ROOT.rglob("*.md"))
    return [path for path in (ROOT / name for name in listed.decode("utf-8").split("\0") if name) if path.is_file()]


class Skill(unittest.TestCase):
    def setUp(self):
        self.text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.head, self.body = self.text.split("---\n", 2)[1:]

    def field(self, name):
        return re.search(rf"^{name}: (.+)$", self.head, re.MULTILINE).group(1)

    def test_frontmatter(self):
        self.assertEqual(self.field("name"), SKILL.name)
        description = self.field("description")
        self.assertIn("Use when", description)
        self.assertLessEqual(len(description), 1024)
        self.assertNotRegex(description, r"[<>]|: ")

    def test_stays_short(self):
        self.assertLess(len(self.body.split()), 1000)

    def test_every_step_says_when_it_is_done(self):
        steps = re.split(r"^### \d+\. ", self.body, flags=re.MULTILINE)[1:]
        self.assertGreater(len(steps), 5)
        for step in steps:
            self.assertIn("**Done when**", step, step.splitlines()[0])


class Sample(unittest.TestCase):
    """The sample book may say nothing that the made-up export does not."""

    def setUp(self):
        def strings(value):
            if isinstance(value, str):
                yield value
            elif isinstance(value, (list, dict)):
                for part in value.values() if isinstance(value, dict) else value:
                    yield from strings(part)
        files = sorted((ROOT / "examples" / "made-up-export").rglob("*.json"))
        self.export = "\n".join(s for f in files for s in strings(json.loads(f.read_text(encoding="utf-8"))))
        folder = ROOT / "examples" / "sample-handover"
        self.book = {p.relative_to(folder).as_posix(): p.read_text(encoding="utf-8") for p in folder.rglob("*.md")}

    def test_tag_dates_are_in_the_export(self):
        for name, text in self.book.items():
            for day in re.findall(r"\[(?:said|record|inferred) (\d{4}-[\d-]+)\]", text):
                self.assertIn(day, self.export, name)

    def test_quotes_are_exact(self):
        for name, text in self.book.items():
            if name.startswith("selfcheck/"):
                continue
            for quote in re.findall(r'"([^"\n]{12,})"|^> (.+)$', text, re.MULTILINE):
                self.assertIn("".join(quote).rstrip("."), self.export, name)

    def test_samples_of_the_users_voice_were_typed_by_the_user(self):
        chats = json.loads((ROOT / "examples/made-up-export/conversations.json").read_text(encoding="utf-8"))
        typed = "\n".join(b["text"] for c in chats for m in c["chat_messages"] if m["sender"] == "human"
                          for b in m["content"] if b["type"] == "text")
        for quote in re.findall(r"^> (.+)$", self.book["voice.md"], re.MULTILINE):
            self.assertIn(quote, typed)


class Repository(unittest.TestCase):
    def test_links(self):
        for path in markdown_files():
            for target in re.findall(r"\]\(([^)\s]+)\)", path.read_text(encoding="utf-8")):
                if not re.match(r"[a-z]+:|#", target):
                    self.assertTrue((path.parent / target.split("#")[0]).exists(), f"{path.name}: {target}")

    def test_named_scripts_exist(self):
        for path in markdown_files():
            for name in re.findall(r"scripts/(\w+\.py)", path.read_text(encoding="utf-8")):
                self.assertTrue((SKILL / "scripts" / name).exists(), f"{path.name}: {name}")

    def test_versions_match(self):
        plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        newest = re.search(r"^## (\S+)", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.MULTILINE).group(1)
        skill = re.search(r'version: "(.+)"', (SKILL / "SKILL.md").read_text(encoding="utf-8")).group(1)
        self.assertEqual({plugin["version"], market["plugins"][0]["version"], skill}, {newest})

    def test_names_match(self):
        plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual({plugin["name"], market["name"], market["plugins"][0]["name"]}, {SKILL.name})
        self.assertTrue(plugin["repository"].endswith("/" + SKILL.name))

    def test_readmes_link_the_same_files(self):
        def links(name):
            found = re.findall(r"\]\(([^)\s]+)\)", (ROOT / name).read_text(encoding="utf-8"))
            return {t for t in found if not re.match(r"[a-z]+:|#", t)} - {"README.md", "README.zh-CN.md", "assets/before-after.svg", "assets/before-after.zh-CN.svg",
                                                               "assets/go-bag.webp", "assets/go-bag.zh-CN.webp"}
        self.assertEqual(links("README.md") ^ links("README.zh-CN.md"), set())

    def test_no_spoilers(self):
        """The made-up export is also a test, so nothing a tested model reads may hold its answers."""
        files = [ROOT / "README.md", ROOT / "README.zh-CN.md", *(ROOT / "assets").glob("*.svg"), *SKILL.rglob("*.md")]
        for path in files:
            self.assertNotRegex(path.read_text(encoding="utf-8"), r"(?i)\bM3\b|\breefs?\b|site 7|7 号点|Joost|choir|Reef Studies", path.name)

    def test_patterns_are_numbered_and_complete(self):
        text = (SKILL / "references" / "patterns.md").read_text(encoding="utf-8")
        parts = re.split(r"^### (\d+)\. ", text, flags=re.MULTILINE)[1:]
        self.assertEqual([int(n) for n in parts[::2]], list(range(1, len(parts) // 2 + 1)))
        for body in parts[1::2]:
            self.assertIn("**Before**", body)
            self.assertIn("**After**", body)


if __name__ == "__main__":
    unittest.main()
