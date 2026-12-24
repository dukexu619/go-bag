"""The book checker. Run with: python -m unittest discover tests"""

import shutil
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "go-bag" / "scripts"))

import check_book  # noqa: E402

SAMPLE = ROOT / "examples" / "sample-handover"
TODAY = date(2026, 3, 5)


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
        self.edit("working-with-me.md", "[said 2025-11-03] ", "")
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
        self.edit("selection.md", "| Kitchen | yes |", "| Kitchen | no |")
        self.assertIn("has not picked it", self.check()[0][0])
        self.edit("selection.md", "| Reef survey paper | yes | projects/reef-survey-paper.md", "| Reef survey paper | yes | ")
        errors = "\n".join(self.check()[0])
        self.assertIn("Reef survey paper is picked but has no card", errors)
        self.assertIn("reef-survey-paper.md: not listed in selection.md", errors)

    def test_selection_is_required(self):
        (self.book / "selection.md").unlink()
        self.assertEqual(self.check()[0], ["selection.md is missing"])

    def assert_kind(self, kind, lines):
        for line in lines:
            with self.subTest(caught=line):
                self.assertIn(kind, [found.replace("possible ", "") for _, found in check_book.find_secrets(line)])

    def assert_clean(self, lines):
        for line in lines:
            with self.subTest(passes=line):
                self.assertEqual(list(check_book.find_secrets(line)), [])

    def test_password_values_are_caught(self):
        self.assert_kind("password", [
            "password: hunter22", "Password = hunter22", "password is tidepool-4821", "login is lin, password is tidepool-4821.",
            "password tidepool-4821", "pw: tidepool-4821", "pwd: hunter22", "passcode: 482113", "**Password:** hunter22",
            "**Password**: `hunter22`", "| Password | hunter22 |", "| server | password: hunter22 |", "Password: swordfish",
            "The password is swordfish.", "The password is now hunter22", "The password for the server is hunter22",
            "The password is still \"correct horse battery\"", "password: correct horse battery staple",
            "DB_PASSWORD=s3cretpass", "The password is kept safe: hunter22x!", "Passwords: hunter22, tidepool-4821",
            "Wachtwoord: hunter22", "PIN: 4821", "Password (server): hunter22",
            "The wifi password at the station is Coral2024!", '{"password": "hunter22"}', "password was changed to tidepool-4821", "password->hunter22",
        ])

    def test_password_values_are_caught_in_chinese(self):
        self.assert_kind("password", [
            "密码是 hunter2hunter2", "密码：hunter22", "密码: hunter22", "密码 hunter22", "密码hunter22", "登录密码为hunter22",
            "用户名 lin / 密码 hunter22", "服务器的密码是tidepool-4821，别外传", "| 密码 | hunter22 |", "**密码**：hunter22",
            "口令：芝麻开门", "密码：小猪佩奇123", "密码改成了 hunter22", "密码还是 hunter22", "密码（服务器）：hunter22", "密码是“芝麻开门”",
        ])

    def test_plain_words_are_only_a_warning(self):
        for line in ("Password: 12 characters minimum", "Passwords: rotated every 90 days", "Password: the IT helpdesk", "pw = p-wave",
                     "Never write a password: use env var REEF_DB_PASS2.", "secret: vault/reef/prod-key-2026-long", "Password: swordfish",
                     "First pass: v2-draft", "Boarding pass: KL1234", "The M12 connector has PIN 1234 wiring"):
            with self.subTest(line):
                self.assertNotIn(False, [found.startswith("possible ") for _, found in check_book.find_secrets(line)])
        self.assert_kind("password", ["pass: tidepool-4821", "PIN 4821"])
        self.edit("pitfalls.md", "Use `site_lookup.csv`.", "Password: 12 characters minimum")
        errors, warnings = self.check()
        self.assertEqual(errors, [])
        self.assertIn("possible password", warnings[0])

    def test_clear_passwords_are_errors(self):
        for line in ("password: hunter22", "password is tidepool-4821", "Passwort: tidepool-4821", "PIN: 4821",
                     "| Password | hunter22 |", "密码 hunter22", "| Site | Password |\n|---|---|\n| Zotero | tidepool-4821 |",
                     "Password:\ntidepool-4821", "- Password:\n\n  tidepool-4821", "api_key=abcd1234abcd1234"):
            with self.subTest(line):
                self.assertIn(False, [found.startswith("possible ") for _, found in check_book.find_secrets(line)])
        self.assert_kind("password", ["密码是潮池4821"])

    def test_where_a_password_is_kept_passes(self):
        self.assert_clean([
            "The server password is kept in 1Password.", "- [said 2026-02-25] The password is stored in Bitwarden.",
            "Password: ask Lin", "Password: kept in 1Password", "password: see the vault", "Password: Lin keeps it in the safe",
            "The password is never written here.", "The password is not in this book.", "The password is in 1Password, under Station.",
            "Password: 1Password", "| Password | in KeePassXC |", "| Password | |", "keep passwords in the manager",
            "Where does Lin keep the station server password?", "The password was typed into a chat on 2026-01-18.",
            "The password expires every 90 days.", "The password is at least 12 characters long.", "password-protected file",
            "Use the password manager 1Password.", "Password: <ask the user>", "Password: ********", "password=${DB_PASSWORD}",
            "password = os.environ[\"STATION_PW\"]", "password = getpass.getpass()", "The password is required.",
            "The password is on the note in the lab, room 2.14.", "Password last changed: 2026-03-04", "password: null",
            "Password reset: https://example.com/reset", "Pin the version to 3.12", "The password is with IT.",
            "The password: Lin will type it.", "Password: known to Lin only", "The password field is called user_password_2.",
        ])

    def test_where_a_password_is_kept_passes_in_chinese(self):
        self.assert_clean([
            "密码存在 1Password 里。", "密码在 Bitwarden", "密码: 存在 1Password 里", "密码：见 1Password", "密码：问 Lin",
            "服务器的密码保存在钥匙串里。", "密码由管理员保管", "密码是 IT 部门统一管理的", "密码不写在这里", "密码每 90 天换一次",
            "密码是默认的", "密码：略", "密码 2026 年 3 月换过", "密码在2026年3月换过", "密码用 1Password 管", "密码写在实验室的本子上",
            "密码放在哪里？", "| 密码 | 在 1Password |", "忘记密码时找管理员", "密码：******",
            "密码：本人知道", "密码请找 Lin 要",
        ])

    def test_other_secrets_are_caught(self):
        self.assert_kind("API key or token", [
            "ghp_" + "a1B2" * 9, "sk-ant-api03-" + "aB3_" * 12, "gsk_" + "aB3x" * 13, "glpat-" + "aB3x" * 5,
            "sk_live_" + "aB3x" * 6, "npm_" + "aB3x" * 9, "ASIA" + "ABCD" * 4, "Authorization: Bearer " + "aB3x" * 10,
            "aws_secret_access_key = " + "aB3/" * 10, "api_key=abcd1234abcd1234", "API key: `abcd1234abcd1234`",
        ])
        self.assert_kind("password", ["postgres://lin:hunter22@db.example.com/x", "https://lin:hunter22@example.com"])
        self.assert_kind("private key", ["-----BEGIN PGP PRIVATE KEY BLOCK-----", "-----BEGIN RSA PRIVATE KEY-----"])
        self.assert_kind("IBAN", ["NL91 ABNA 0417 1643 00"])
        self.assert_kind("payment card number", ["4111 1111 1111 1111", "卡号4111111111111111"])
        self.assert_kind("citizen number", ["BSN: 123456782", "11010519491231002X", "我的身份证号是11010519491231002X",
                                            "身份证：11010519491231002X"])

    def test_ordinary_numbers_pass(self):
        self.assert_clean([
            "Job 10203040/10203041 on 2026-06-02", "ref ABCD-01234-2026, 0.1234567890123456", "budget 1234567_89",
            "IMEI 490154203237518", "doi 10.1000/4111111111111111", "https://docs.example.com/d/4111111111111111",
            "timestamp 1700000000000", "orcid 0000-0002-1825-0097", "tel +31 20 1234567", "job 110105194912310021",
            "https://example.com/a:b@c", "git@github.com:lin/reef.git", "The API key is kept in 1Password.",
            "NL92 ABNA 0417 1643 00", "The tests pass: 14 of 16", "| Site | Password |\n|---|---|\n| Zotero | in 1Password |\n\nM3x40 screws",
            "api_key = os.environ[\"KEY\"]", "token: the word after [said",
        ])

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

    # ---- limits have to be reachable

    def test_start_here_links_the_limits(self):
        for name in ("open-questions.md", "pitfalls.md"):
            self.edit("START_HERE.md", f"]({name})", "](voice.md)")
            text = (self.book / "START_HERE.md").read_text(encoding="utf-8").replace(f"]({name})", "](voice.md)")
            (self.book / "START_HERE.md").write_text(text, encoding="utf-8")
            self.assertIn(f"START_HERE.md: does not link {name}, so its limits may never be read", self.check()[0])

    def test_card_mentions_its_open_question(self):
        path = self.book / "projects/field-camera.md"
        with (self.book / "open-questions.md").open("a", encoding="utf-8") as file:
            file.write("\n9. **Did the grant come through?** (projects/field-camera.md)\n   Until I answer: keep it paused.\n")
        warnings = self.check()[1]
        self.assertEqual(len(warnings), 1)
        self.assertIn("projects/field-camera.md: open-questions.md has a question about it", warnings[0])
        path.write_text(path.read_text(encoding="utf-8") + "\nSee [open questions](../open-questions.md).\n", encoding="utf-8")
        self.assertEqual(self.check()[1], [])

    def test_both_dates(self):
        self.edit("START_HERE.md", "written: 2026-03-02\n", "")
        self.assertIn("START_HERE.md: written (the day the book was made) is missing", self.check()[1][0])
        self.edit("START_HERE.md", "as_of: 2026-03-01\n", "as_of: 2026-03-01\nwritten: 2026-02-01\n")
        self.assertIn("START_HERE.md: written is before as_of", self.check()[0])

    # ---- files saved by other tools

    def test_byte_order_mark_is_accepted(self):
        for path in self.book.rglob("*.md"):
            path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
        self.assertEqual(self.check(), ([], []))

    def test_other_encodings_are_reported_once(self):
        for name in ("working-with-me.md", "selection.md", "START_HERE.md", "projects/kitchen.md", "open-questions.md"):
            (self.book / name).write_bytes("规矩：先问我".encode("gbk"))
        errors = self.check()[0]
        for name in ("working-with-me.md", "selection.md", "START_HERE.md", "projects/kitchen.md"):
            self.assertEqual([e for e in errors if e.startswith(name)], [f"{name}: not UTF-8; save it as UTF-8"])

    def test_rules_in_other_list_styles_need_a_tag(self):
        self.edit("pitfalls.md", "# Pitfalls\n", "# Pitfalls\n\n1. First\n+ Second\n")
        self.assertEqual(sum("needs a tag" in e for e in self.check()[0]), 2)

    def test_impossible_date(self):
        self.edit("working-with-me.md", "[said 2025-09-14]", "[said 2025-19-44]")
        self.assertIn("no such date", self.check()[0][0])

    def test_selection_with_another_word(self):
        self.edit("selection.md", "| Reef survey paper | yes |", "| Reef survey paper | **yes** |")
        self.assertEqual(self.check(), ([], []))
        self.edit("selection.md", "| Reef survey paper | **yes** |", "| Reef survey paper | 是 |")
        self.assertIn("selection.md: Reef survey paper: the second column must be yes, no or undecided", self.check()[0])

    def test_empty_files_are_reported(self):
        for name in ("selection.md", "START_HERE.md"):
            for text in ("", "\n"):
                with self.subTest(name, text=text):
                    (self.book / name).write_text(text, encoding="utf-8")
                    self.assertTrue([e for e in self.check()[0] if e.startswith(f"{name}: ")])

    def test_link_to_a_name_with_a_space(self):
        (self.book / "projects/kitchen.md").rename(self.book / "projects/my kitchen.md")
        for name in ("START_HERE.md", "selection.md", "open-questions.md"):
            path = self.book / name
            path.write_text(path.read_text(encoding="utf-8").replace("projects/kitchen.md", "projects/my%20kitchen.md"), encoding="utf-8")
        self.assertEqual(self.check()[0], [])

    def test_links_in_code_are_not_checked(self):
        self.edit("toolbox/INDEX.md", "## Save by hand", "```\n[x](nope.md)\n```\n\nand `[y](nope.md)`\n\n## Save by hand")
        self.assertEqual(self.check()[0], [])

    def test_folder_named_like_a_card(self):
        (self.book / "projects/x.md").mkdir()
        self.assertEqual(self.check(), ([], []))

    def test_leftovers(self):
        self.edit("pitfalls.md", "Use `site_lookup.csv`.", "See [[reef]] and /mnt/skills/user.")
        self.assertEqual(len(self.check()[1]), 2)

if __name__ == "__main__":
    unittest.main()
