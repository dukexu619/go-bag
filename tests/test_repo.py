"""Keeps the skill small, its links alive and its versions in step."""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "go-bag"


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


class Repository(unittest.TestCase):
    def test_links(self):
        for path in ROOT.rglob("*.md"):
            for target in re.findall(r"\]\(([^)\s]+)\)", path.read_text(encoding="utf-8")):
                if not re.match(r"[a-z]+:|#", target):
                    self.assertTrue((path.parent / target.split("#")[0]).exists(), f"{path.name}: {target}")

    def test_named_scripts_exist(self):
        for path in ROOT.rglob("*.md"):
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

    def test_patterns_are_numbered_and_complete(self):
        text = (SKILL / "references" / "patterns.md").read_text(encoding="utf-8")
        parts = re.split(r"^### (\d+)\. ", text, flags=re.MULTILINE)[1:]
        self.assertEqual([int(n) for n in parts[::2]], list(range(1, len(parts) // 2 + 1)))
        for body in parts[1::2]:
            self.assertIn("**Before**", body)
            self.assertIn("**After**", body)


if __name__ == "__main__":
    unittest.main()
