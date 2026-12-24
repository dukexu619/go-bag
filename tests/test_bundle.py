"""The upload file. Run with: python -m unittest discover tests"""

import contextlib
import io
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "go-bag" / "scripts"))

import bundle  # noqa: E402

SAMPLE = ROOT / "examples" / "sample-handover"


def card(title, scope):
    return (f"---\ntitle: {title}\nstatus: active\nscope: {scope}\nas_of: 2026-03-01\ngoal: g\nnext: n\n---\n\n"
            f"# {title}\n\n- [said 2026-03-01] About {title}.\n")


class Bundle(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.book = self.tmp / "book"
        shutil.copytree(SAMPLE, self.book)
        self.out = self.tmp / "work.md"

    def add(self, name, text):
        path = self.book / name
        old = path.read_text(encoding="utf-8") if path.exists() else ""
        path.write_text(old + text, encoding="utf-8")

    def work(self):
        return bundle.bundle(self.book, "work")

    def listed(self):
        return "\n".join(entry.text for entry in self.work().unclear)

    def run_main(self, *extra):
        said = io.StringIO()
        with mock.patch.object(sys, "argv", ["bundle.py", str(self.book), "--out", str(self.out), *extra]), \
                contextlib.redirect_stdout(said):
            code = bundle.main()
        return code, said.getvalue()

    # ---- what is certainly personal goes, from every file

    def choose(self, name, project, choice="yes"):
        self.add("selection.md", f"| {project} | {choice} | projects/{name} | x | 2026-03 |\n")

    def assert_settled(self, word):
        """The text is left out of the copy, or on the list."""
        result = self.work()
        self.assertTrue(word not in result.text or word in "\n".join(entry.text for entry in result.unclear), word)

    def test_personal_cards_and_their_rows_are_left_out(self):
        result = self.work()
        self.assertEqual(list(result.hidden), ["kitchen.md"])
        self.assertNotIn("itchen", result.text)
        for name in ("projects/reef-survey-paper.md", "voice.md", "glossary.md"):
            self.assertIn(f"FILE: {name}", result.text)

    def test_whole_entry_goes_with_its_indented_lines(self):
        self.add("open-questions.md", "\n9. Is the loan approved?\n   See projects/kitchen.md\n\n   My mortgage is 1200.\n"
                                      "10. A later question about [reef](projects/reef-survey-paper.md)\n")
        text = self.work().text
        self.assertNotIn("loan", text)
        self.assertNotIn("mortgage", text)
        self.assertIn("A later question", text)

    def test_marker_works_in_every_file(self):
        self.add("working-with-me.md", "\n- [said 2026-02-25] Never mention the BUDGET. (personal)\n")
        self.add("glossary.md", "| Dr Bo | my THERAPIST (personal) | |\n")
        self.add("pitfalls.md", "\n- [said 2026-02-25] 不要提体检结果 SECRETA。（personal）\n")
        self.add("toolbox/INDEX.md", "\n- PILLS reminder, daily\n  (personal)\n")
        self.add("projects/reef-survey-paper.md", "\n- [said 2026-02-25] DIVORCE hearing in May. (personal)\n")
        self.add("voice.md", "\n**Letter to the landlord, 2026-01-02** (personal)\n\n> Dear LANDLORD, the tap leaks.\n")
        self.add("START_HERE.md", "\n## Family (personal)\n\nTwo CHILDREN.\n\n### School\n\nTUESDAYS.\n\n## Last\n\nKept words.\n")
        text = self.work().text
        for word in ("BUDGET", "THERAPIST", "SECRETA", "PILLS", "DIVORCE", "LANDLORD", "CHILDREN", "TUESDAYS"):
            self.assertNotIn(word, text)
        self.assertIn("Kept words.", text)

    def test_project_name_in_parentheses_counts(self):
        title = bundle.split_frontmatter((self.book / "projects/kitchen.md").read_text(encoding="utf-8"))[0]["title"]
        self.add("working-with-me.md", f"\n- [said 2026-02-25] The BUDGET is 14000 euros. ({title})\n")
        self.assertNotIn("BUDGET", self.work().text)

    # ---- file names match exactly

    def test_art_does_not_touch_smart(self):
        self.add("projects/art.md", card("Art", "personal"))
        self.add("projects/smart.md", card("Smart", "work"))
        self.choose("art.md", "Art")
        self.choose("smart.md", "Smart")
        self.add("START_HERE.md", "\n| [Smart](projects/smart.md) | active | x | y |\n| [Art](projects/art.md) | active | x | y |\n")
        self.add("pitfalls.md", "\n- [said 2026-03-01] See smart.md for the plan.\n- [said 2026-03-01] See art.md, OILS.\n")
        text = self.work().text
        self.assertIn("| [Smart](projects/smart.md)", text)
        self.assertIn("FILE: projects/smart.md", text)
        self.assertIn("See smart.md for the plan.", text)
        self.assertNotIn("projects/art.md", text)
        self.assertNotIn("OILS", text)

    def test_names_with_spaces_and_chinese(self):
        self.add("projects/my art.md", card("My art", "personal"))
        self.add("projects/厨房.md", card("厨房装修", "personal"))
        self.add("projects/新厨房.md", card("Lab bench", "work"))
        for name in ("my art.md", "厨房.md", "新厨房.md"):
            self.choose(name, name[:-3])
        self.add("pitfalls.md", "\n- [a](projects/my%20art.md) OILS\n- 见 projects/厨房.md TILES\n- [b](projects/新厨房.md) BENCH\n")
        text = self.work().text
        self.assertNotIn("OILS", text)
        self.assertNotIn("TILES", text)
        self.assertIn("BENCH", text)

    # ---- what the script cannot place is put to the user

    def test_sample_question_about_the_kitchen_goes(self):
        self.assertIn("Which firm does the kitchen?", (SAMPLE / "open-questions.md").read_text(encoding="utf-8"))
        text = self.work().text
        self.assertNotRegex(text, "(?i)kitchen|local firm|contact either")
        self.assertIn("Which three regions", text)

    def test_unplaced_lines_are_listed(self):
        self.add("open-questions.md", "\n9. Is the loan approved by the bank?\n   My mortgage is 1200 a month.\n")
        listed = self.listed()
        self.assertIn("loan approved", listed)
        self.assertIn("mortgage", listed)

    def test_nothing_goes_in_without_being_placed_or_listed(self):
        """Every line of the copy is on the list, in a work card, in an entry that names one, or a bare date."""
        result = self.work()
        listed = "\n".join(entry.text for entry in result.unclear)
        for name, text in result.files:
            if name.startswith("projects/"):
                continue
            tied = False
            for line in text.splitlines():
                if line[:1] not in (" ", ""):
                    tied = "projects/reef" in line or "projects/field" in line or "(Reef survey paper)" in line
                harmless = re.fullmatch(r"[-|: ]*|\w+: \d{4}-\d\d-\d\d", line)
                self.assertTrue(tied or harmless or line.strip() in listed, f"{name}: {line}")

    # ---- a private line reaches the copy only after it was shown

    def test_everything_under_a_doubtful_heading_is_listed(self):
        self.add("projects/reef-survey-paper.md", "\n## [Kitchen](kitchen.md)\n\n- [said 2026-02-25] MORTGAGE, 1200.\n\n### Bank\n\nLOAN\n")
        for word in ("MORTGAGE", "LOAN"):
            self.assert_settled(word)

    def test_a_work_link_clears_only_its_own_entry(self):
        work = "(projects/reef-survey-paper.md)"
        for private in ("  - DIVORCE\n", " - DIVORCE\n", "\t* DIVORCE\n", "\n  DIVORCE\n", "\n> DIVORCE\n", "\n```\nDIVORCE\n```\n",
                        "  ```run it```\n\n- DIVORCE\n", "  ```\n\n- DIVORCE\n", "  ````md\n  ```\n  ````\n- DIVORCE\n"):
            with self.subTest(private):
                shutil.copy(SAMPLE / "pitfalls.md", self.book)
                self.add("pitfalls.md", f"\n- [said 2026-02-25] No meetings in May. {work}\n{private}")
                self.assertIn("DIVORCE", self.listed())

    def test_fence_on_a_list_line_ends(self):
        self.add("toolbox/INDEX.md", "\n- ```bash\n  run projects/reef-survey-paper.md\n  ```\n\n## Home\n\n- MORTGAGE\n")
        self.assertIn("MORTGAGE", self.listed())

    def test_what_follows_a_marked_label_is_listed(self):
        for label in ("**Family (personal)**\n", "Family (personal):", "Family (personal)\n---\n", "- [said 2026-02-25] Family. (personal)\n",
                      "Kitchen:\n"):
            for private in ("- [said 2026-02-25] THERAPY\n", "THERAPY\n", "- One\n\nTHERAPY\n"):
                if label.startswith("- ") and private.startswith("- "):
                    continue  # the next item of a list stands on its own
                with self.subTest(label + private):
                    shutil.copy(SAMPLE / "projects/reef-survey-paper.md", self.book / "projects")
                    self.add("projects/reef-survey-paper.md", f"\n{label}\n{private}")
                    self.assert_settled("THERAPY")

    def test_parent_covers_what_is_nested(self):
        self.add("projects/reef-survey-paper.md", "\n- [said 2026-02-25] Family (personal)\n  - SCHOOL\n\n    TEACHER\n\n"
                                                  "| Family (personal) | |\n|---|---|\n| DOCTOR | |\n\nLast words.\n")
        text = self.work().text
        for word in ("SCHOOL", "TEACHER", "DOCTOR"):
            self.assertNotIn(word, text)
        self.assertIn("Last words.", self.listed())

    def test_almost_a_marker_is_listed(self):
        for marker in ("(personal, health)", "[personal]", "（私事）", "（私密）", "(private)", "（个人）", "{Private}", "【个人隐私】"):
            with self.subTest(marker):
                shutil.copy(SAMPLE / "projects/reef-survey-paper.md", self.book / "projects")
                self.add("projects/reef-survey-paper.md", f"\n- [said 2026-02-25] THERAPY {marker}\n")
                self.assertIn("THERAPY", self.listed())

    def test_work_cards_raise_no_needless_questions(self):
        self.assertEqual([entry for entry in self.work().unclear if entry.file.startswith("projects/")], [])

    def test_bare_dates_are_not_listed(self):
        self.assertNotRegex(self.listed(), "as_of:|written:")
        self.add("pitfalls.md", "\nsurgery: 2026-04-02\n")
        self.assertIn("surgery", self.listed())

    def test_every_line_belongs_to_one_entry(self):
        pieces = ["# T", "## T (personal)", "text", "- item", "  - nested", " * odd", "1. one", "   more", "> quote", "```", "```sh", "~~~",
                  "- ```", "```x```", "| a | b |", "|---|---|", "---", "", "", "\tcode", "a: b", "=====", "<!-- x -->"]
        random = __import__("random").Random(1)
        for _ in range(3000):
            lines = [random.choice(pieces) for _ in range(random.randint(1, 14))]
            found, blocks = bundle.split_entries("\n".join(lines))
            covered = [n for block in blocks for n in range(block.start, block.end)]
            self.assertEqual(len(covered), len(set(covered)), lines)
            missed = [found[n] for n in range(len(found)) if n not in covered]
            self.assertFalse([line for line in missed if line.strip(" |-")], lines)

    # ---- only what the user picked

    def test_card_that_was_not_picked_stays_out(self):
        for choice in ("no", "undecided", "是"):
            with self.subTest(choice):
                shutil.copy(SAMPLE / "selection.md", self.book)
                (self.book / "projects/choir.md").write_text(card("Choir website", "work") + "- ANNA\n", encoding="utf-8")
                self.choose("choir.md", "Choir website", choice)
                for scope in ("all", "work"):
                    result = bundle.bundle(self.book, scope)
                    self.assertNotIn("ANNA", result.text)
                    self.assertIn("choir.md", result.hidden)

    def test_card_without_a_row_stays_out(self):
        self.add("projects/extra.md", card("Extra", "work"))
        self.assertIn("extra.md", bundle.bundle(self.book).hidden)

    def test_stops_without_a_usable_selection(self):
        path = self.book / "selection.md"
        for content in (None, b"", b"# Selection\n\nAll of them.\n", "选择".encode("gbk")):
            path.unlink()
            if content is not None:
                path.write_bytes(content)
            for scope in ("all", "work"):
                with self.subTest(content=content, scope=scope), self.assertRaisesRegex(SystemExit, "selection.md"):
                    bundle.bundle(self.book, scope)
            path.write_text("x", encoding="utf-8")

    # ---- secrets

    def test_a_secret_stops_the_copy(self):
        self.add("projects/reef-survey-paper.md", "\n- [said 2026-02-25] The password is tidepool-4821.\n")
        for scope in ("all", "work"):
            with self.assertRaisesRegex(SystemExit, r"reef-survey-paper\.md, line \d+: looks like a password"):
                self.run_main("--scope", scope)
        self.assertFalse(self.out.exists())

    def test_a_possible_password_is_listed_not_refused(self):
        self.add("projects/reef-survey-paper.md", "\n- [record 2026-02-25] Password: 12 characters minimum (work)\n")
        for scope in ("all", "work"):
            self.assertIn("password", [e.why for e in bundle.bundle(self.book, scope).unclear if "12 characters" in e.text][0])

    # ---- odd files

    def test_odd_files_end_with_a_reason(self):
        (self.book / "projects/folder.md").mkdir()
        self.work()
        (self.book / "voice.md").write_bytes("规矩".encode("gbk"))
        with self.assertRaisesRegex(SystemExit, "voice.md: not UTF-8"):
            self.work()

    def test_reminder_to_read_the_copy(self):
        self.assertIn("Read it yourself before you share it", self.run_main()[1])

    def test_accent_typed_as_two_characters(self):
        self.add("projects/kueche.md", card("Küche", "personal"))
        self.choose("kueche.md", "Küche")
        self.add("projects/reef-survey-paper.md", "\n- [said 2026-02-25] Nach der Ku\u0308che weiter.\n")
        self.assertIn("weiter", self.listed())

    def test_mention_inside_a_work_card_is_listed(self):
        self.add("projects/reef-survey-paper.md", "\n- [said 2026-02-25] Pause while the kitchen is being done.\n")
        self.assertIn("Pause while the kitchen", self.listed())

    def test_mention_beside_a_work_link_is_listed(self):
        self.add("open-questions.md", "\n9. Can projects/reef-survey-paper.md wait until projects/kitchen.md is done?\n")
        self.assertIn("wait until", self.listed())

    def test_mention_of_a_project_left_out_is_listed(self):
        self.add("projects/reef-survey-paper.md", "\n- [said 2026-02-25] Same colors as the choir site.\n")
        self.assertIn("Same colors as the choir", self.listed())

    def test_chinese_mention_is_listed(self):
        self.add("projects/chufang.md", card("厨房装修", "personal"))
        self.choose("chufang.md", "厨房装修")
        self.add("projects/reef-survey-paper.md", "\n- [said 2026-02-25] 等厨房弄完再投稿。\n")
        self.assertIn("等厨房弄完", self.listed())

    def test_work_marker_settles_a_line(self):
        self.add("working-with-me.md", "\n- [said 2026-02-25] Use ZENODO for data. (work)\n")
        self.assertNotIn("ZENODO", self.listed())
        self.assertIn("ZENODO", self.work().text)

    def test_refuses_until_the_list_was_reviewed(self):
        code, said = self.run_main("--scope", "work")
        self.assertEqual(code, 1)
        self.assertFalse(self.out.exists())
        self.assertIn("Nothing was written", said)
        self.assertRegex(said, r"working-with-me\.md\n +\[\d+\] ")
        token = re.search(r"--reviewed (\w+)", said).group(1)
        self.assertEqual(self.run_main("--scope", "work", "--reviewed", token)[0], 0)
        self.assertNotIn("itchen", self.out.read_text(encoding="utf-8"))

    def test_lines_under_a_question_about_a_work_project(self):
        self.add("open-questions.md", "\n9. **Which journal?** (projects/reef-survey-paper.md)\n   - The notes say NEXTONE.\n\n     DEEPER text.\n"
                                      "   - A visit to Dr Bo, THERAPY. (personal)\n   - After the kitchen is done, NAMED.\n   - [private] ALMOST.\n"
                                      "   - Password: SWORDFISH\n\n> QUOTED\n\nOUTSIDE\n\n10. LOOSE question?\n    - UNDERLOOSE\n")
        listed, text = self.listed(), self.work().text
        for word in ("NEXTONE", "DEEPER"):
            self.assertIn(word, text)
            self.assertNotIn(word, listed)
        self.assertNotIn("THERAPY", text)
        for word in ("NAMED", "ALMOST", "SWORDFISH", "QUOTED", "OUTSIDE", "LOOSE question", "UNDERLOOSE"):
            self.assertIn(word, listed)

    def test_every_listed_line_is_printed(self):
        """Titles and links stand on one line per file, the rest is numbered. No word is lost."""
        self.add("pitfalls.md", "\n## Divorce hearing\n\n- [Voice](voice.md): how I write\n- THERAPIST on Thursdays, see [voice](voice.md)\n"
                                "\n## " + "A long title that says quite a lot about my private life. " * 2 + "\n")
        said = self.run_main("--scope", "work")[1]
        numbered, also = said.split("ALSO COPIED")
        for entry in self.work().unclear:
            for word in re.findall(r"\w+", re.sub(r"\]\([^)]*\)", "]", entry.text)):
                self.assertIn(word, said)
        self.assertIn("Divorce hearing", also)
        self.assertIn("Voice: how I write", also)
        self.assertRegex(numbered, r"\[\d+\] - THERAPIST")
        self.assertRegex(numbered, r"\[\d+\] ## A long title")
        numbers = [int(n) for n in re.findall(r"^ *\[(\d+)\] ", numbered, re.MULTILINE)]
        self.assertEqual(numbers, list(range(1, len(numbers) + 1)))
        self.assertIn("Which of these numbers", said)

    # ---- a line that was approved is not shown twice

    def approve(self, scope="work"):
        code, said = self.run_main("--scope", scope)
        self.assertEqual(self.run_main("--scope", scope, "--reviewed", re.search(r"--reviewed (\w+)", said).group(1))[0], 0)

    def test_only_new_lines_are_shown_again(self):
        first = self.run_main("--scope", "work")[1]
        token = re.search(r"--reviewed (\w+)", first).group(1)
        self.add("pitfalls.md", "\n- [said 2026-02-25] MORTGAGE\n")
        code, said = self.run_main("--scope", "work", "--reviewed", token)
        self.assertEqual(code, 1)
        self.assertFalse(self.out.exists())
        self.assertIn("MORTGAGE", said)
        self.assertNotIn("site_lookup.csv", said)
        self.assertIn("approved before", said)
        self.assertEqual(self.run_main("--scope", "work", "--reviewed", token)[0], 1)  # the old code does not cover it
        token = re.search(r"--reviewed (\w+)", said).group(1)
        self.assertEqual(self.run_main("--scope", "work", "--reviewed", token)[0], 0)
        self.assertEqual(self.run_main("--scope", "work")[0], 0)

    def test_listing_is_not_approving(self):
        for _ in range(3):
            code, said = self.run_main("--scope", "work", "--reviewed", "12345678")
            self.assertEqual(code, 1)
            self.assertIn("site_lookup.csv", said)

    def test_approval_ends_with_the_line_its_place_or_its_warning(self):
        self.add("pitfalls.md", "\n## Meetings\n\n- Tuesday 10:00\n")
        self.approve()
        name, old = "pitfalls.md", (self.book / "pitfalls.md").read_text(encoding="utf-8")
        for new in (old.replace("Tuesday 10:00", "Tuesday 10:30"), old.replace("## Meetings", "## Therapy"),
                    old + "- Tuesday 10:00\n", old + "\n## Therapy\n\n- Tuesday 10:00\n", old.replace("- Tuesday", "Family (personal)\n\n- Tuesday")):
            with self.subTest(new[-60:]):
                (self.book / name).write_text(new, encoding="utf-8")
                code, said = self.run_main("--scope", "work")
                self.assertEqual(code, 1)
                self.assertIn("Tuesday", said)
        (self.book / name).write_text(old.replace("- Tuesday 10:00\n", ""), encoding="utf-8")
        self.approve() if self.run_main("--scope", "work")[0] else None
        (self.book / name).write_text(old, encoding="utf-8")
        self.assertIn("Tuesday", self.run_main("--scope", "work")[1])  # a line that was gone is new

    def test_approval_is_kept_per_scope_and_a_damaged_file_counts_for_nothing(self):
        self.add("projects/reef-survey-paper.md", "\n- [said 2026-02-25] Same colors as the choir site.\n")
        self.approve()
        self.assertEqual(self.run_main("--scope", "all")[0], 1)
        for damage in (b"", b"{", b"[1]", b'{"work": 3}', b'{"work": {"approved": 5}}', b"\xff"):
            (self.book / bundle.APPROVED).write_bytes(damage)
            self.assertEqual(self.run_main("--scope", "work")[0], 1, damage)

    def test_approvals_hold_no_text_and_stay_home(self):
        self.approve()
        self.assertNotIn("site", (self.book / bundle.APPROVED).read_text(encoding="utf-8"))
        target = self.tmp / "folder"
        self.assertEqual(self.run_main("--scope", "work", "--folder", "--out", str(target))[0], 0)
        self.assertEqual([p for p in target.rglob("*") if p.name == bundle.APPROVED], [])

    def test_review_expires_when_the_book_changes(self):
        token = re.search(r"--reviewed (\w+)", self.run_main("--scope", "work")[1]).group(1)
        self.add("open-questions.md", "\n9. Is the loan approved?\n")
        self.assertEqual(self.run_main("--scope", "work", "--reviewed", token)[0], 1)
        self.assertFalse(self.out.exists())

    # ---- the whole book, and the folder form

    def test_all_scope_lists_mentions_of_projects_left_out(self):
        self.add("pitfalls.md", "\n- [said 2026-02-25] The choir site went down in 2024.\n")
        result = bundle.bundle(self.book)
        self.assertEqual([entry.text for entry in result.unclear], ["- [said 2026-02-25] The choir site went down in 2024."])
        self.assertEqual(self.run_main()[0], 1)
        self.assertFalse(self.out.exists())

    def test_folder_copy_holds_nothing_private(self):
        (self.book / "raw").mkdir()
        self.add("raw/chat.md", "RAWCHAT")
        for scope in ("all", "work"):
            target = self.tmp / scope
            args = ("--folder", "--scope", scope, "--out", str(target))
            code, said = self.run_main(*args)
            if code:
                code, said = self.run_main(*args, "--reviewed", re.search(r"--reviewed (\w+)", said).group(1))
            self.assertEqual(code, 0, said)
            names = {path.relative_to(target).as_posix() for path in target.rglob("*") if path.is_file()}
            self.assertIn("projects/reef-survey-paper.md", names)
            self.assertEqual("projects/kitchen.md" in names, scope == "all")
            self.assertFalse(names & {"selection.md", "selfcheck/answers.md", "raw/chat.md"})
            text = "".join((target / name).read_text(encoding="utf-8") for name in names)
            self.assertNotRegex(text, "(?i)choir|RAWCHAT")

    def test_folder_copy_never_mixes_with_other_files(self):
        target = self.tmp / "full"
        target.mkdir()
        (target / "mine.md").write_text("x", encoding="utf-8")
        with self.assertRaises(SystemExit):
            self.run_main("--folder", "--out", str(target))
        self.assertEqual([path.name for path in target.iterdir()], ["mine.md"])

    # ---- the rest

    def test_card_saved_with_a_byte_order_mark_is_still_work(self):
        path = self.book / "projects/field-camera.md"
        path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
        self.assertEqual(list(self.work().hidden), ["kitchen.md"])

    def test_all_scope_and_no_answers(self):
        result = bundle.bundle(self.book)
        self.assertEqual((result.hidden, result.unclear), ({}, []))
        self.assertIn("FILE: projects/kitchen.md", result.text)
        self.assertNotIn("Do not show this file", result.text)
        self.assertNotIn("Choir", result.text)

    def test_output_survives_a_western_console(self):
        self.add("pitfalls.md", "\n- 注意 → 一\n")
        done = subprocess.run([sys.executable, str(ROOT / "skills/go-bag/scripts/bundle.py"), str(self.book),
                               "--out", str(self.tmp / "手册.md")], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              env={**__import__("os").environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"})
        self.assertEqual((done.returncode, done.stderr), (0, b""))


class Ignored(unittest.TestCase):
    def test_git_ignores_books_and_upload_files(self):
        names = ["handover/START_HERE.md", "handover-work.md", "handover.md", "handover_all.md", "my-handover.md",
                 "sub/handover-work.md", "work/index.md", "交接手册.md"]
        done = subprocess.run(["git", "-C", str(ROOT), "-c", "core.quotePath=false", "check-ignore", "--no-index", *names],
                              stdout=subprocess.PIPE)
        if done.returncode == 128:
            self.skipTest("not a git checkout")
        self.assertEqual(done.stdout.decode("utf-8").split(), names)

    def test_git_keeps_the_examples(self):
        done = subprocess.run(["git", "-C", str(ROOT), "check-ignore", "--no-index",
                               "examples/sample-handover/START_HERE.md", "examples/made-up-export/memories.json"],
                              stdout=subprocess.PIPE)
        self.assertEqual(done.stdout, b"")


if __name__ == "__main__":
    unittest.main()
