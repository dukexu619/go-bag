"""The export reader. Run with: python -m unittest discover tests"""

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "go-bag" / "scripts"))

import read_export  # noqa: E402

MADE_UP = ROOT / "examples" / "made-up-export"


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
        return (out, *read_export.convert([path], out, attachment_limit=10)[:2])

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
        counts, problems = read_export.convert([MADE_UP], out)[:2]
        self.assertEqual(problems, [])
        self.assertEqual((counts["conversation"], counts["memory"], counts["project"], counts["other"]), (11, 5, 1, 1))
        signals = (out / "signals.md").read_text(encoding="utf-8")
        for wish in ("ask me first", "not how i write", "always reply in English", "don't suggest cheaper parts"):
            self.assertIn(wish, signals)
        plan = next((out / "conversations").glob("*Revision-plan.md")).read_text(encoding="utf-8")
        self.assertNotIn("Should we switch", plan)
        self.assertIn("artifact: Interactive site map, saved as artifacts/Interactive-site-map.html",
                      next((out / "conversations").glob("*Site-map.md")).read_text(encoding="utf-8"))
        self.assertEqual((out / "artifacts/Interactive-site-map.html").read_text(encoding="utf-8"), "<p>map</p>\n")

    def test_unknown_memory_shape_is_kept(self):
        out, counts, _ = self.export({"memories/x.json": {"entries": ["fact"]}})
        self.assertEqual(counts["memory"], 0)
        self.assertIn("fact", (out / "other" / "memory.json").read_text(encoding="utf-8"))

    def test_unknown_keys_beside_known_memory_are_kept(self):
        out, counts, _ = self.export({"memories.json": [{"account_uuid": "a", "conversations_memory": "Overview",
                                                         "project_memories": {"p1": "23 sites"}}]})
        self.assertEqual(counts["memory"], 1)
        self.assertIn("23 sites", (out / "other" / "memory.json").read_text(encoding="utf-8"))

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
        counts, problems = read_export.convert([path], self.tmp / "o")[:2]
        self.assertEqual(counts["conversation"], 1)
        self.assertEqual(len(problems), 1)

    def test_refuses_to_mix_with_existing_files(self):
        (self.tmp / "o").mkdir()
        (self.tmp / "o" / "keep.md").write_text("x", encoding="utf-8")
        with self.assertRaises(SystemExit):
            read_export.convert([MADE_UP], self.tmp / "o")
        self.assertEqual([path.name for path in (self.tmp / "o").iterdir()], ["keep.md"])

    # ---- odd records

    def test_one_odd_record_does_not_stop_the_rest(self):
        good = {**CHAT, "name": "Good"}
        odd = [
            None, 7, "text",
            {**CHAT, "name": 5},
            {**CHAT, "name": "No list", "chat_messages": "oops"},
            {**CHAT, "name": "Null message", "chat_messages": [None, *CHAT["chat_messages"]]},
            {**CHAT, "name": "Bad parts", "chat_messages": [
                {"uuid": "a", "sender": "human", "created_at": 3, "text": "kept text", "content": None,
                 "attachments": ["str"], "files": "f"}]},
            {**CHAT, "name": "Bad dates", "created_at": 5, "updated_at": None},
        ]
        out, counts, problems = self.export({
            "conversations.json": [*odd, good],
            "projects/p.json": {"name": "Odd", "docs": 5, "description": 3},
            "projects/q.json": {"name": "Fine", "docs": ["x", {"filename": "a.md", "content": "doc"}]},
        })
        text = "".join(p.read_text(encoding="utf-8") for p in (out / "conversations").iterdir())
        for title in ("# Good", "# 5", "# Null message", "# Bad parts", "# Bad dates"):
            self.assertIn(title, text)
        self.assertIn("kept text", text)
        for name in ("index.md", "projects.md", "signals.md"):
            self.assertTrue((out / name).is_file(), name)
        self.assertIn("| Fine |", (out / "projects.md").read_text(encoding="utf-8"))
        self.assertEqual(problems, [])
        skipped = (out / "skipped.md").read_text(encoding="utf-8")
        self.assertIn("conversations.json, item 1", skipped)
        self.assertGreaterEqual(counts["skipped"], 5)

    def test_odd_record_is_reported_and_the_rerun_works(self):
        (self.tmp / "conversations.json").write_text(json.dumps([None, CHAT]), encoding="utf-8")
        for _ in range(2):
            done = self.run_script(self.tmp / "conversations.json", "--out", self.tmp / "work")
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("1 chats", done.stdout)
            self.assertIn("item 1", done.stdout)
            self.assertEqual(len(list((self.tmp / "work/conversations").iterdir())), 1)

    def test_rerun_keeps_files_it_did_not_write(self):
        out = self.tmp / "work"
        read_export.convert([MADE_UP], out)
        (out / "conversations/mine.md").write_text("mine", encoding="utf-8")
        (self.tmp / "conversations.json").write_text(json.dumps([CHAT]), encoding="utf-8")
        read_export.convert([self.tmp / "conversations.json"], out)
        self.assertEqual(sorted(path.name for path in (out / "conversations").iterdir()),
                         ["2026-01-02_Plan-a-b-test.md", "mine.md"])
        self.assertFalse((out / "memory").exists())

    def test_rerun_never_overwrites_a_file_from_elsewhere(self):
        out = self.tmp / "work"
        read_export.convert([MADE_UP], out)
        name = "2026-01-02_Plan-a-b-test.md"
        (out / "conversations" / name).write_text("mine", encoding="utf-8")
        (self.tmp / "conversations.json").write_text(json.dumps([CHAT]), encoding="utf-8")
        with self.assertRaisesRegex(SystemExit, "not from an earlier run"):
            read_export.convert([self.tmp / "conversations.json"], out)
        self.assertEqual((out / "conversations" / name).read_text(encoding="utf-8"), "mine")

    def test_half_an_emoji_does_not_lose_the_chat(self):
        chat = {**CHAT, "chat_messages": [msg("m1", read_export.ROOT_ID, "human", "Hello \ud83d there", "2026-01-01T10:00:00Z")]}
        (self.tmp / "conversations.json").write_text(json.dumps([chat]), encoding="utf-8")
        out = self.tmp / "work"
        read_export.convert([self.tmp / "conversations.json"], out)
        text = next((out / "conversations").glob("2026*.md")).read_text(encoding="utf-8")
        self.assertIn("Hello ? there", text)

    def test_failed_run_leaves_the_earlier_result_alone(self):
        out = self.tmp / "work"
        read_export.convert([MADE_UP], out)
        before = sorted(path.name for path in out.rglob("*"))
        (self.tmp / "manifest.json").write_text("{}", encoding="utf-8")
        with self.assertRaises(SystemExit):
            read_export.convert([self.tmp / "manifest.json"], out)
        self.assertEqual(sorted(path.name for path in out.rglob("*")), before)

    # ---- exports that hold nothing to read

    def run_script(self, *args, encoding="utf-8"):
        script = ROOT / "skills" / "go-bag" / "scripts" / "read_export.py"
        return subprocess.run([sys.executable, str(script), *map(str, args)], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              env={**os.environ, "PYTHONIOENCODING": encoding, "PYTHONUTF8": "0"},
                              encoding="utf-8", errors="replace")

    def test_unusable_exports_fail_with_a_reason(self):
        chatgpt = [{"title": "Trip", "create_time": 1.0, "mapping": {"a": {}}}]
        cases = {
            "manifest": ({"manifest.json": {"files": ["https://example.com/x"]}}, "manifest.json"),
            "empty array": ({"conversations.json": []}, "no chats"),
            "only empty chats": ({"conversations.json": [{"name": "", "chat_messages": []}]}, "empty"),
            "chatgpt": ({"conversations.json": chatgpt}, "ChatGPT"),
            "gemini": ({"MyActivity.json": [{"header": "Gemini Apps", "title": "Prompted x"}]}, "Gemini"),
            "other json": ({"something.json": {"a": 1}}, "not recognised"),
        }
        for label, (members, reason) in cases.items():
            path = self.tmp / f"{label}.zip"
            with zipfile.ZipFile(path, "w") as z:
                for name, data in members.items():
                    z.writestr(name, json.dumps(data))
            done = self.run_script(path, "--out", self.tmp / "out")
            self.assertEqual(done.returncode, 1, label)
            self.assertIn(reason, done.stderr, label)
            self.assertNotIn("Traceback", done.stderr, label)
            self.assertNotIn("example.com", done.stderr + done.stdout)
            self.assertFalse((self.tmp / "out").exists(), label)

    def test_empty_broken_and_foreign_files(self):
        with zipfile.ZipFile(self.tmp / "empty.zip", "w"):
            pass
        with zipfile.ZipFile(self.tmp / "html.zip", "w") as z:
            z.writestr("conversations.html", "<html>")
        (self.tmp / "broken.zip").write_bytes(b"PK\x03\x04junk")
        (self.tmp / "folder").mkdir()
        (self.tmp / "utf16.json").write_text(json.dumps([CHAT]), encoding="utf-16")
        for name in ("empty.zip", "html.zip", "broken.zip", "folder", "utf16.json"):
            done = self.run_script(self.tmp / name, "--out", self.tmp / "out")
            self.assertEqual(done.returncode, 1, name)
            self.assertNotIn("Traceback", done.stderr, name)
            self.assertTrue(done.stderr.strip(), name)

    def test_since_may_leave_nothing(self):
        done = self.run_script(MADE_UP / "conversations.json", "--since", "2030-01-01", "--out", self.tmp / "out")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("11 older", done.stdout)

    def test_manifest_beside_data_is_mentioned(self):
        (self.tmp / "conversations.json").write_text(json.dumps([CHAT]), encoding="utf-8")
        (self.tmp / "manifest.json").write_text("{}", encoding="utf-8")
        done = self.run_script(self.tmp, "--out", self.tmp / "out")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("manifest.json", done.stdout)

    def test_zip_inside_a_zip(self):
        inner = io.BytesIO()
        with zipfile.ZipFile(inner, "w") as z:
            z.writestr("conversations.json", json.dumps([CHAT]))
        with zipfile.ZipFile(self.tmp / "outer.zip", "w") as z:
            z.writestr("part 1.zip", inner.getvalue())
        self.assertEqual(read_export.convert([self.tmp / "outer.zip"], self.tmp / "out")[0]["conversation"], 1)

    def test_account_files_are_skipped_whatever_the_spelling(self):
        out, _, _ = self.export({"conversations.json": [CHAT], "data\\Users.json": [{"email_address": "lin@example.com"}],
                                 "LOGIN_HISTORY.JSON": [{"ip": "192.0.2.1"}]})
        everything = "".join(p.read_text(encoding="utf-8") for p in out.rglob("*") if p.is_file())
        self.assertNotIn("lin@example.com", everything)
        self.assertNotIn("192.0.2.1", everything)

    def test_every_console_encoding(self):
        chat = {**CHAT, "name": "论文 🎒 é"}
        (self.tmp / "conversations.json").write_text(json.dumps([None, chat]), encoding="utf-8")
        for encoding in ("cp1252", "cp437", "cp936", "ascii", "utf-8"):
            out = self.tmp / f"导出 → {encoding}"
            done = self.run_script(self.tmp / "conversations.json", "--out", out, encoding=encoding)
            self.assertEqual((done.returncode, done.stderr), (0, ""), encoding)
            self.assertTrue((out / "index.md").is_file())

    # ---- artifacts

    def artifact_chat(self, *inputs, name="artifacts"):
        blocks = [{"type": "tool_use", "name": name, "input": data} for data in inputs]
        return {**CHAT, "chat_messages": [{**msg("a", read_export.ROOT_ID, "assistant", "Here", "2026-01-01"),
                                          "content": [{"type": "text", "text": "Here"}, *blocks]}]}

    def saved(self, out):
        return {p.name: p.read_text(encoding="utf-8").strip() for p in (out / "artifacts").iterdir()}

    def test_artifact_text_is_kept_through_its_versions(self):
        out, counts, _ = self.export({"conversations.json": [self.artifact_chat(
            {"id": "plan", "title": "The plan", "type": "text/markdown", "command": "create", "content": "Step one\nStep two"},
            {"id": "plan", "command": "update", "old_str": "Step two", "new_str": "Step 2"},
            {"id": "plan", "command": "update", "old_str": "NOT THERE", "new_str": "LOST?"},
            {"id": "plan", "command": "rewrite", "content": "All new"},
        )]})
        self.assertEqual(self.saved(out), {
            "The-plan.md": "Step one\nStep two", "The-plan-2.md": "Step one\nStep 2",
            "The-plan-3.md": "Replace:\n\nNOT THERE\n\nWith:\n\nLOST?", "The-plan-4.md": "All new"})
        chat = next((out / "conversations").iterdir()).read_text(encoding="utf-8")
        self.assertIn("saved as artifacts/The-plan-4.md", chat)
        self.assertEqual(counts["artifact"], 4)

    def test_file_text_written_with_a_tool_is_kept(self):
        out, _, _ = self.export({"conversations.json": [self.artifact_chat(
            {"path": "/home/x/report.py", "file_text": "print(1)"}, name="create_file")]})
        self.assertEqual(self.saved(out), {"report.py": "print(1)"})

    def test_artifact_without_text_is_named(self):
        out, _, _ = self.export({"conversations.json": [self.artifact_chat({"title": "Gone"}, {"title": 5, "content": ["x"]})]})
        chat = next((out / "conversations").iterdir()).read_text(encoding="utf-8")
        self.assertIn("[artifact: Gone, its text is not in the export]", chat)

    # ---- the memory export: a ZIP of Markdown files

    def test_memory_zip_of_markdown(self):
        path = self.tmp / "memory.zip"
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("preferences.md", "- Short answers\n")
            z.writestr("areas/reef.md", "- 23 sites\n")
            z.writestr("../../evil.md", "no")
            z.writestr("photo.png", "x")
        counts, problems = read_export.convert([path, MADE_UP / "conversations.json"], self.tmp / "out")[:2]
        self.assertEqual((counts["memory"], counts["conversation"], problems), (3, 11, []))
        self.assertIn("- 23 sites", (self.tmp / "out/memory/areas/reef.md").read_text(encoding="utf-8"))
        self.assertFalse((self.tmp.parent / "evil.md").exists())

    def test_markdown_beside_json_is_not_taken_for_memory(self):
        counts = read_export.convert([MADE_UP], self.tmp / "out").counts  # its README.md is no memory file
        self.assertEqual(counts["memory"], 5)

    # ---- standing wishes

    def test_signals(self):
        for wish in ("Don’t use Python.", "Please use metric units.", "No em dashes, ever.", "I hate bullet points.",
                     "for code: R. No Python unless there is no other way.", "别用 Python 写", "请始终用英文回答", "I don’t like tables"):
            self.assertTrue(list(read_export.signal_sentences(wish)), wish)
        for noise in ("never mind", "I don't know yet", "don't worry about it", "What is next?", "No, thanks", "特别好用的方法"):
            self.assertEqual(list(read_export.signal_sentences(noise)), [], noise)

    def test_project_instructions_are_signals(self):
        read_export.convert([MADE_UP], self.tmp / "out")
        signals = (self.tmp / "out/signals.md").read_text(encoding="utf-8")
        self.assertIn("Never overwrite raw data. — projects/Reef-survey-paper/project.md", signals)
        self.assertIn("No Python unless there is no other way", signals)

if __name__ == "__main__":
    unittest.main()
