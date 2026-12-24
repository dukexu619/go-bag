"""Run with: python -m unittest discover tests"""

import io
import json
import shutil
import sys
import tempfile
import unittest
import zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "go-bag" / "scripts"))

import bundle  # noqa: E402
import check_book  # noqa: E402
import read_export  # noqa: E402

SAMPLE = ROOT / "examples" / "sample-handover"
MADE_UP = ROOT / "examples" / "made-up-export"
TODAY = date(2026, 3, 5)


def msg(uid, parent, sender, text, when, **extra):
    return {"uuid": uid, "parent_message_uuid": parent, "sender": sender, "text": "",
            "content": [{"type": "text", "text": text}], "created_at": when, **extra}


CHAT = {
    "uuid": "c1", "name": "Plan: a/b | test", "created_at": "2026-01-01T10:00:00Z",
    "updated_at": "2026-01-02T10:00:00Z",
    "chat_messages": [
        msg("m1", read_export.ROOT_ID, "human", "Please always reply in Dutch. What is next?", "2026-01-01T10:00:00Z"),
        msg("m2", "m1", "assistant", "Old answer", "2026-01-01T10:01:00Z"),
        msg("m3", "m1", "assistant", "New answer", "2026-01-02T10:00:00Z"),
        msg("m4", "m3", "human", "以后不要覆盖我的原件。", "2026-01-02T10:05:00Z",
            attachments=[{"file_name": "notes.txt", "extracted_content": "x" * 50}],
            files=[{"file_name": "notes.txt"}, {"file_name": "photo.png"}]),
    ],
}


class ReadExport(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)

    def export(self, members):
        path = self.tmp / "export.zip"
        with zipfile.ZipFile(path, "w") as z:
            for name, data in members.items():
                z.writestr(name, json.dumps(data, ensure_ascii=False))
        out = self.tmp / "out"
        return out, *read_export.convert([path], out, attachment_limit=10)

    def test_full_export(self):
        out, counts, problems = self.export({
            "conversations.json": [CHAT, {"uuid": "c2", "name": "", "chat_messages": []}],
            "memories.json": [{"account_uuid": "a", "conversations_memory": "Overview",
                               "memory_files": [{"path": "/areas/reef.md", "content": "- fact", "updated_at": "2026-01-01"},
                                                {"path": "../../evil.md", "content": "no"}]}],
            "projects/p1.json": {"uuid": "p1", "name": "Reef", "prompt_template": "Be brief",
                                 "docs": [{"filename": "plan.md", "content": "Plan"}]},
            "users.json": [{"email_address": "lin@example.com"}],
            "login_history.json": [{"ip": "192.0.2.1"}],
            "claude_code_cloud/routines.json": [{"name": "Weekly", "prompt": "Check"}],
        })
        self.assertEqual(problems, [])
        self.assertEqual((counts["conversation"], counts["empty"], counts["memory"], counts["project"], counts["other"]),
                         (1, 1, 3, 1, 1))
        chat = next((out / "conversations").iterdir()).read_text(encoding="utf-8")
        self.assertIn("New answer", chat)
        self.assertNotIn("Old answer", chat)
        self.assertIn("1 messages on other branches", chat)
        self.assertIn("…(cut)", chat)
        self.assertIn("not in the export: photo.png", chat)
        self.assertEqual(chat.count("notes.txt"), 1)
        signals = (out / "signals.md").read_text(encoding="utf-8")
        self.assertIn("always reply in Dutch", signals)
        self.assertIn("以后不要覆盖我的原件", signals)
        self.assertNotIn("What is next", signals)
        self.assertIn("| Reef |", (out / "projects.md").read_text(encoding="utf-8"))
        everything = "".join(p.read_text(encoding="utf-8") for p in out.rglob("*") if p.is_file())
        self.assertNotIn("lin@example.com", everything)
        self.assertNotIn("192.0.2.1", everything)
        self.assertFalse((self.tmp / "evil.md").exists())
        self.assertFalse((self.tmp.parent / "evil.md").exists())

    def test_made_up_export(self):
        out = self.tmp / "work"
        counts, problems = read_export.convert([MADE_UP], out)
        self.assertEqual(problems, [])
        self.assertEqual((counts["conversation"], counts["memory"], counts["project"], counts["other"]), (11, 5, 1, 1))
        signals = (out / "signals.md").read_text(encoding="utf-8")
        for wish in ("ask me first", "not how i write", "always reply in English", "don't suggest cheaper parts"):
            self.assertIn(wish, signals)
        plan = next((out / "conversations").glob("*Revision-plan.md")).read_text(encoding="utf-8")
        self.assertNotIn("Should we switch", plan)
        self.assertIn("artifact: Interactive site map",
                      next((out / "conversations").glob("*Site-map.md")).read_text(encoding="utf-8"))

    def test_unknown_memory_shape_is_kept(self):
        out, counts, _ = self.export({"memories/x.json": {"entries": ["fact"]}})
        self.assertEqual(counts["memory"], 0)
        self.assertIn("fact", (out / "other" / "memory.json").read_text(encoding="utf-8"))

    def test_broken_parent_links_keep_all(self):
        messages = [msg("a", "gone", "human", "1", "2026-01-01"), msg("b", "a", "assistant", "2", "2026-01-02")]
        self.assertEqual(read_export.active_branch(messages), (messages, 0))

    def test_streaming_with_tiny_buffer(self):
        items = [{"text": "héé 中文 " * n, "n": n} for n in range(30)]
        raw = json.dumps(items, ensure_ascii=False, indent=1).encode()
        self.assertEqual(list(read_export.iter_array(io.BytesIO(raw), first_read=7)), items)

    def test_truncated_file_is_reported(self):
        path = self.tmp / "conversations.json"
        path.write_text(json.dumps([CHAT, CHAT])[:-40], encoding="utf-8")
        counts, problems = read_export.convert([path], self.tmp / "o")
        self.assertEqual(counts["conversation"], 1)
        self.assertEqual(len(problems), 1)

    def test_refuses_to_mix_with_existing_files(self):
        (self.tmp / "o").mkdir()
        (self.tmp / "o" / "keep.md").write_text("x", encoding="utf-8")
        with self.assertRaises(SystemExit):
            read_export.convert([], self.tmp / "o")


class CheckBook(unittest.TestCase):
    def setUp(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        self.book = tmp / "book"
        shutil.copytree(SAMPLE, self.book)

    def edit(self, name, old, new):
        path = self.book / name
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1), encoding="utf-8")

    def check(self, today=TODAY):
        return check_book.check(self.book, today)

    def test_sample_is_clean(self):
        self.assertEqual(self.check(), ([], []))

    def test_missing_tag(self):
        self.edit("working-with-me.md", "[said 2025-12-02] ", "")
        errors, _ = self.check()
        self.assertEqual(len(errors), 1)
        self.assertIn("needs a tag", errors[0])

    def test_line_number_counts_frontmatter(self):
        self.edit("projects/kitchen.md", "- [said 2026-02-25] ", "- ")
        line = (self.book / "projects/kitchen.md").read_text(encoding="utf-8").splitlines().index(
            "- Two quotes are in. The local firm is slower but does the plumbing too.") + 1
        self.assertIn(f"kitchen.md:{line}:", self.check()[0][0])

    def test_stale_and_passed_deadline(self):
        self.edit("projects/reef-survey-paper.md", "then update Table 2.\nsources", "due 2026-04-01.\nsources")
        warnings = self.check(date(2026, 7, 1))[1]
        self.assertTrue(any("newest fact" in w for w in warnings))
        self.assertTrue(any("has passed" in w for w in warnings))

    def test_unlinked_card_and_broken_link(self):
        self.edit("START_HERE.md", "projects/kitchen.md", "projects/nope.md")
        errors = "\n".join(self.check()[0])
        self.assertIn("projects/kitchen.md: not linked", errors)
        self.assertIn("broken link to projects/nope.md", errors)

    def test_words_that_expire(self):
        self.edit("working-with-me.md", "Save a new file next to it.", "I said so last week.")
        warnings = self.check()[1]
        self.assertEqual(len(warnings), 1)
        self.assertIn("last week", warnings[0])

    def test_status_must_match_the_card(self):
        self.edit("projects/field-camera.md", "status: paused", "status: done")
        self.assertEqual(self.check()[0],
                         ["START_HERE.md: shows projects/field-camera.md as paused, but the card says done"])

    def test_selection(self):
        self.edit("selection.md", "| Choir website | no |", "| Choir website | undecided |")
        errors, warnings = self.check()
        self.assertEqual(errors, [])
        self.assertIn("still has to choose on 1", warnings[0])
        self.edit("selection.md", "| Kitchen renovation | yes |", "| Kitchen renovation | no |")
        self.assertIn("has not picked it", self.check()[0][0])
        self.edit("selection.md", "| Reef survey paper | yes | projects/reef-survey-paper.md", "| Reef survey paper | yes | ")
        errors = "\n".join(self.check()[0])
        self.assertIn("Reef survey paper is picked but has no card", errors)
        self.assertIn("reef-survey-paper.md: not listed in selection.md", errors)

    def test_selection_is_required(self):
        (self.book / "selection.md").unlink()
        self.assertEqual(self.check()[0], ["selection.md is missing"])

    def test_secrets(self):
        samples = {
            "API key": "ghp_" + "a1B2" * 9,
            "password": "密码是 hunter2hunter2",
            "IBAN": "NL91 ABNA 0417 1643 00",
            "card": "4111 1111 1111 1111",
            "citizen": "BSN: 123456782",
        }
        for kind, text in samples.items():
            self.assertTrue(list(check_book.find_secrets(text)), kind)
        for text in ("Job 10203040/10203041 on 2026-06-02", "keep passwords in the manager",
                     "ref ABCD-01234-2026, 0.1234567890123456", "budget 1234567_89"):
            self.assertEqual(list(check_book.find_secrets(text)), [], text)

    def test_secret_is_not_echoed(self):
        key = "sk-" + "z9" * 15
        self.edit("pitfalls.md", "Use `site_lookup.csv`.", key)
        errors = "\n".join(self.check()[0])
        self.assertIn("API key", errors)
        self.assertNotIn(key, errors)

    def test_numbered_references_to_open_questions(self):
        for text in ("see open-questions.md, item 3", "见 open-questions 第 3 条", "see [open](open-questions.md) no. 3"):
            self.assertRegex(check_book.NUMBERED.search(text).group(), r"3$")
        self.assertIsNone(check_book.NUMBERED.search("see open-questions.md, the days in the log"))

    def test_leftovers(self):
        self.edit("pitfalls.md", "Use `site_lookup.csv`.", "See [[reef]] and /mnt/skills/user.")
        self.assertEqual(len(self.check()[1]), 2)


class Bundle(unittest.TestCase):
    def test_work_scope_hides_personal(self):
        text, hidden = bundle.bundle(SAMPLE, "work")
        self.assertEqual(hidden, ["kitchen.md"])
        self.assertNotIn("itchen", text)
        for name in ("projects/reef-survey-paper.md", "voice.md", "glossary.md"):
            self.assertIn(f"FILE: {name}", text)

    def test_all_scope_and_no_answers(self):
        text, hidden = bundle.bundle(SAMPLE)
        self.assertEqual(hidden, [])
        self.assertIn("Kitchen renovation", text)
        self.assertNotIn("Do not show this file", text)
        self.assertNotIn("Choir", text)


if __name__ == "__main__":
    unittest.main()
