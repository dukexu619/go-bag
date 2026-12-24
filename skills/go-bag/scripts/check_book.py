#!/usr/bin/env python3
"""Check a handover book for gaps, stale facts and secrets.

    python check_book.py handover/

Errors must be fixed. Warnings need a look. Exit code 1 if there are errors.
Standard library only.
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import unquote

STATUS = {"active", "paused", "done", "idea"}
SCOPE = {"work", "personal"}
CHOICES = {"yes", "no", "undecided"}
CARD_KEYS = ("title", "status", "scope", "as_of", "goal", "next")
START_LIMIT = 150
STALE_DAYS = 90

TAG = re.compile(r"^\[(said|record|inferred) (undated|\d{4}(?:-\d{2}(?:-\d{2})?)?)\]\s+\S")
FULL_DATE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
CODE = re.compile(r"^[ \t]*(```+|~~~+)[^`\n]*\n.*?^[ \t]*\1|`[^`\n]+`", re.MULTILINE | re.DOTALL)
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")

SECRETS = {
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY(?: BLOCK)?-----"),
    "API key or token": re.compile(
        r"\b(sk-[A-Za-z0-9_\-]{20,}|sk_(?:live|test)_[A-Za-z0-9]{16,}|gsk_[A-Za-z0-9]{30,}|gh[pousr]_[A-Za-z0-9]{30,}"
        r"|github_pat_[A-Za-z0-9_]{30,}|glpat-[A-Za-z0-9_\-]{16,}|npm_[A-Za-z0-9]{30,}|hf_[A-Za-z0-9]{25,}"
        r"|A[KS]IA[0-9A-Z]{16}|AIza[0-9A-Za-z_\-]{30,}|xox[abprs]-[A-Za-z0-9\-]{10,}"
        r"|eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{5,}|Bearer\s+[A-Za-z0-9_\-.=/+]{20,})"
        r"|(?<![A-Za-z])(?:api[ _-]?key|secret[ _-]?(?:access[ _-]?)?key|access[ _-]?(?:token|key)|client[ _-]?secret"
        r"|auth[ _-]?token|token|secret)[\"'`*]*\s*(?:\bis\b|[:=：])\s*[\"'`*]*(?=[^\s\d]*\d)(?=[^\sA-Za-z]*[A-Za-z])"
        r"[A-Za-z0-9_\-/+=]{16,}(?![A-Za-z0-9.\[(])",
        re.IGNORECASE),
    "IBAN": re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,3})?\b"),
    "citizen number": re.compile(r"(?i)(?:\bbsn|\bssn|身份证(?:号码?)?)\D{0,8}\d[\d\- ]{7,17}[\dXx](?!\d)"),
}
CARD_NUMBER = re.compile(r"(?<![\d.\-])[2-6](?:[ -]?\d){12,18}(?![\d.\-])")
CHINESE_ID = re.compile(r"(?<![A-Za-z\d])\d{17}[\dXx](?![A-Za-z\d])")
NOT_CARDS = re.compile(r"\w+://\S+|\b10\.\d{4,}/\S+|\bIMEI\D{0,5}\d+", re.IGNORECASE)

# Passwords. "The password is kept in 1Password" is what a book should say; "password is tidepool-4821" is not.
PASSWORD = re.compile(r"(?<![A-Za-z])(?:pass(?:word|code|phrase|wd)s?|pass(?=[\s*]*[:=])|pwd|pw|wachtwoord|passwort)(?![A-Za-z_])|密码|口令", re.IGNORECASE)
PIN = re.compile(r"\b(?:PIN|pin code|pincode)\s*(is|[:=：是为])?\s*\d{4,8}\b")
IN_URL = re.compile(r"://[^\s/:@]+:(?!(?:password|pass|secret)@|[<$\[{*])[^\s/@]{3,}@")
# Parts of a line that look like a value and are none.
HARMLESS = re.compile(
    r"\w+://\S*|\d{4}-\d{2}(?:-\d{2})?|1Password|KeePass\w*|Bitwarden|LastPass|Dashlane|<[^>]*>|\$\{?[\w.]+\}?|[*•]{3,}"
    r"|[A-Za-z_][\w.]*(?:\[[^\]]*\]|\([^)]*\))|\b(?:sha|aes|md|oauth|wpa|base|utf)-?\d+\b"
    r"|\d+[\s-]*(?:天|年|月|日|号|位|次|个|(?:day|month|year|character|char|digit|letter|word|time)s?\b)", re.IGNORECASE)
SEPARATOR = r"(?:\b(?:is|are|was)\b|[:：=]|是|为)"
FILLER = r"(?:\s*(?:\b(?:now|still|currently|just|again)\b|现在|还|就))*\s*"
POINTS_AWAY = re.compile(
    r"\b(?:keep|keeps|kept|store[ds]?|saved?|written|typed|in|on|at|with|under|from|via|by|inside|see|ask|never|not|nowhere"
    r"|vault|manager|keychain|safe|will|knows?|known|called)\b|本人|知道|存|在|见|问|由|放|写|记|管|没|无|不|未|略|同|找|用|忘|换|请|需|要|默认|统一|待", re.IGNORECASE)
NO_VALUE = set("""none null unknown required needed same changed unchanged forgotten todo secret shared strong weak long short
    expired wrong correct incorrect invalid missing lost gone private optional temporary default different here there mine
    hers theirs fine empty blank hidden encrypted hashed complicated easy hard redacted removed omitted""".split())

# Things that mean nothing outside the old assistant.
# Words that mean something else on the day the book is read.
EXPIRES = re.compile(
    r"\b(recently|soon|yesterday|today|tomorrow|(?:last|next|this) (?:week|month|year))\b"
    r"|最近|近期|昨天|今天|明天|即将|[上下这本]个?[周月]",
    re.IGNORECASE,
)

# "open-questions no. 4" points at the wrong entry as soon as an earlier one is answered.
NUMBERED = re.compile(r"open-questions(?:\.md)?\)?[\s,，]*(?:第|no\.?|nr\.?|number|item|question|#)\s*\d+", re.IGNORECASE)
LEFTOVER = re.compile(r"mcp__\w+|\bmemory_(?:read|write|list)\b|/mnt/[\w/\-]+|\[\[[^\]]+\]\]")


def read_text(path):
    """Read UTF-8, with or without the byte-order mark that some Windows tools add."""
    return path.read_text(encoding="utf-8-sig")


def safe_output():
    """Keep print() from crashing on a console or pipe that cannot show every character."""
    for stream in (sys.stdout, sys.stderr):
        if not hasattr(stream, "reconfigure"):
            continue
        try:
            "\u4e2d\u6587 \u2192 \u00e9".encode(stream.encoding or "ascii")
            stream.reconfigure(errors="replace")
        except (LookupError, UnicodeEncodeError):
            stream.reconfigure(encoding="utf-8", errors="replace")


def luhn(number):
    digits = [int(c) for c in number if c.isdigit()][::-1]
    total = sum(digits[0::2]) + sum(sum(divmod(2 * d, 10)) for d in digits[1::2])
    return len(set(digits)) > 1 and total % 10 == 0


def iban_ok(text):
    s = text.replace(" ", "")
    return int("".join(str(int(c, 36)) for c in s[4:] + s[:4])) % 97 == 1


def chinese_id_ok(number):
    weights = (7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2)
    return "10X98765432"[sum(int(c) * w for c, w in zip(number, weights)) % 11] == number[-1].upper()


def has_password(line):
    """Return "password", "possible password" or "". Saying where a password is kept is fine.

    Letters mixed with digits or symbols, straight after the word, are a password. Anything less clear,
    such as plain words, is only possible: "Password: swordfish" looks like "Password: monthly rotation",
    and "pass: tidepool-4821" like "First pass: v2-draft".
    """
    pins = [match.group(1) for match in PIN.finditer(line)]
    if IN_URL.search(line) or any(pins):
        return "password"
    line = line.replace("->", ":").replace("→", ":")
    keys = list(PASSWORD.finditer(HARMLESS.sub(lambda m: " " * len(m.group()), line)))
    possible = "possible password" if pins else ""
    for key, following in zip(keys, keys[1:] + [None]):
        rest = line[key.end():following.start() if following else None]
        if re.match(r"-[A-Za-z]", rest):  # password-protected
            continue
        clause = re.split(r"[。;；!?！？](?=\s|$)|[.,，](?=\s|$|[^\x00-\x7f])|，", rest, maxsplit=1)[0]
        quoted = re.search(SEPARATOR + FILLER + r"[\"“'‘`]([^\"”'’`]{4,})[\"”'’`]", re.sub(r"^\W*(?=[:：=])", "", clause))
        if quoted and HARMLESS.sub("", quoted.group(1)).strip() and not POINTS_AWAY.search(quoted.group(1)):
            possible = "possible password"
        clause = re.sub(r"[*`|\"“”‘’']", " ", HARMLESS.sub(" ", clause))
        for token in re.finditer(r"[!-~]{4,}", clause):
            value, before = token.group().strip("()[]{}<>,.:;/="), clause[:token.start()]
            glued = re.search(r"[:=]", token.group().rstrip(":="))
            if glued:
                value, before = token.group()[glued.end():].strip("()[]{},.;"), before + token.group()[:glued.end()]
            if re.search(r"[A-Za-z]", value) and re.search(r"[\d!@#$%^&+?~]", value) and len(value) >= 4:
                if key.group().lower() != "pass" and (not before.strip() or re.search(SEPARATOR + FILLER + "$", before)):
                    return "password"
                if not POINTS_AWAY.search(before):
                    possible = "possible password"
        # Plain words or digits count only straight after a separator.
        said = re.match(r"\s*(?:[(（][^)）]*[)）]\s*)?(" + SEPARATOR + ")" + FILLER + r"(.*)$", clause)
        value = said.group(2).strip(" .()") if said else ""
        words = value.lower().split()
        if (len(value) < 4 or len(words) > 5 or POINTS_AWAY.search(value) or len(words) < 4 and NO_VALUE & set(words)
                or key.group().lower() == "pass"):
            continue
        if said.group(1) in ":：=" or len(words) == 1 and (value.isascii() or re.search(r"\d", value)):
            possible = "possible password"
    return possible


def with_labels(lines):
    """Yield each line with a password label that stands above it: a column title, or "Password:" on its own."""
    column, label = None, ""
    for number, line in enumerate(lines):
        cells = line.strip().strip("|").split("|") if line.lstrip().startswith("|") else []
        if not cells:
            column = None
        elif re.match(r"[\s|:-]+$", lines[number + 1] if number + 1 < len(lines) else ""):
            column = next((n for n, cell in enumerate(cells) if PASSWORD.search(cell)), None)
        elif column is not None and column < len(cells) and not re.match(r"[\s|:-]+$", line):
            line = f"password: {cells[column]} | {line}"
        yield f"{label} {line}" if label else line
        if line.strip():
            key = re.search(r"([^\s*]+)[*\s]*[:：][*\s]*$", line)
            label = "password:" if key and PASSWORD.search(key.group(1)) else ""


def find_secrets(text):
    """Yield (line number, kind). A kind that starts with "possible" needs a look; the rest is certain.

    The secret itself is never returned.
    """
    for number, line in enumerate(with_labels(text.splitlines()), 1):
        password = has_password(line)
        if password:
            yield number, password
        if any(chinese_id_ok(m.group()) for m in CHINESE_ID.finditer(line)):
            yield number, "citizen number"
        for kind, pattern in SECRETS.items():
            for match in pattern.finditer(line):
                if kind != "IBAN" or iban_ok(match.group()):
                    # "secret: vault/prod-key-2026" may be the place, not the value.
                    place = kind.startswith("API") and re.search(r"[:=：\s]\S*[a-z]{3}[/-]\S*$", match.group())
                    yield number, f"possible {kind}" if place and not match.group(1) else kind
                    break
        if any(luhn(m.group()) for m in CARD_NUMBER.finditer(NOT_CARDS.sub(" ", line))):
            yield number, "payment card number"


def split_frontmatter(text):
    """Return (dict of top-level keys, body). Handles the flat form in references/format.md."""
    match = re.match(r"\A---\r?\n(.*?)\r?\n---\r?\n?", text, re.DOTALL)
    if not match:
        return {}, text
    data = {}
    for line in match.group(1).splitlines():
        m = re.match(r"([A-Za-z_]+):\s*(.*)$", line)
        if m:
            value = m.group(2).strip()
            if value[:1] in "\"'" and value[-1:] == value[:1] and len(value) > 1:
                value = value[1:-1]
            else:
                value = re.sub(r"\s+#.*$", "", value)
            data[m.group(1)] = value
    return data, text[match.end():]


def read_selection(text):
    """Return [(project, choice, card file name or "")] from the table in selection.md.

    A second column that is none of the three words is returned as it stands, for the caller to report.
    """
    rows, in_table = [], False
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not line.lstrip().startswith("|"):
            in_table = False
        elif re.match(r"[\s|:-]+$", line):
            in_table = True
        elif len(cells) >= 2 and (in_table or cells[1].strip("*").lower() in CHOICES):
            card = re.search(r"projects/([^)\]|]+?\.md)", cells[2]) if len(cells) > 2 else None
            choice = cells[1].strip("* ").lower()
            rows.append((cells[0], choice, unquote(card.group(1)) if card else ""))
    return rows


def parse_day(value):
    match = FULL_DATE.search(value or "")
    try:
        return date(*map(int, match.groups())) if match else None
    except ValueError:
        return None


def bullets(body):
    """Yield (line number, text) of top-level list items outside code blocks."""
    fenced = False
    for number, line in enumerate(body.splitlines(), 1):
        if line.startswith("```"):
            fenced = not fenced
        elif not fenced and re.match(r"([-*+]|\d+[.)]) ", line):
            yield number, line.split(" ", 1)[1].strip()


def check(book, today=None):
    today = today or date.today()
    errors, warnings = [], []
    if not book.is_dir():
        return [f"{book} is not a folder"], []

    unreadable = set()

    def text_of(path):
        """The text, or "" after reporting a file that is not UTF-8."""
        try:
            return read_text(path)
        except UnicodeDecodeError:
            if path not in unreadable:
                unreadable.add(path)
                errors.append(f"{path.relative_to(book).as_posix()}: not UTF-8; save it as UTF-8")
            return ""

    start = book / "START_HERE.md"
    for needed in ("START_HERE.md", "working-with-me.md", "selection.md", "open-questions.md"):
        if not (book / needed).is_file():
            errors.append(f"{needed} is missing")
    if not (book / "glossary.md").is_file():
        warnings.append("glossary.md is missing; explain the user's codes and nicknames there")
    cards = [path for path in sorted((book / "projects").glob("*.md")) if path.is_file()]
    if not cards:
        errors.append("projects/ has no cards")
    if not (book / "selfcheck" / "questions.md").is_file():
        warnings.append("selfcheck/questions.md is missing, so nobody can test the book")

    if (book / "selection.md").is_file():
        rows = read_selection(text_of(book / "selection.md"))
        if not rows and book / "selection.md" not in unreadable:
            errors.append("selection.md: no table rows with yes, no or undecided")
        names = {card.name for card in cards}
        for project, choice, card in rows:
            if choice not in CHOICES:
                errors.append(f"selection.md: {project}: the second column must be yes, no or undecided")
            elif choice == "yes" and card not in names:
                errors.append(f"selection.md: {project} is picked but has no card")
            elif choice != "yes" and card in names:
                errors.append(f"selection.md: {project} has a card but the user has not picked it")
        for name in sorted(names - {card for _, _, card in rows}) if rows else []:
            errors.append(f"projects/{name}: not listed in selection.md")
        waiting = sum(choice == "undecided" for _, choice, _ in rows)
        if waiting:
            warnings.append(f"selection.md: the user still has to choose on {waiting}")

    start_text = text_of(start) if start.is_file() else ""
    if start.is_file() and start not in unreadable:
        meta = split_frontmatter(start_text)[0]
        as_of, written = parse_day(meta.get("as_of")), parse_day(meta.get("written"))
        if not as_of:
            errors.append("START_HERE.md: as_of needs a date (YYYY-MM-DD)")
        if not written:
            warnings.append("START_HERE.md: written (the day the book was made) is missing")
        elif as_of and written < as_of:
            errors.append("START_HERE.md: written is before as_of")
        for name in ("open-questions.md", "pitfalls.md"):
            if (book / name).is_file() and f"]({name})" not in start_text:
                errors.append(f"START_HERE.md: does not link {name}, so its limits may never be read")
        if len(start_text.splitlines()) > START_LIMIT:
            warnings.append(f"START_HERE.md is over {START_LIMIT} lines; move detail into other files")

    asked = unquote(text_of(book / "open-questions.md")) if (book / "open-questions.md").is_file() else ""
    for card in cards:
        name = f"projects/{card.name}"
        text = text_of(card)
        if card in unreadable:
            continue
        meta, _ = split_frontmatter(text)
        for key in CARD_KEYS:
            if not meta.get(key):
                errors.append(f"{name}: {key} is missing")
        if meta.get("status") and meta["status"] not in STATUS:
            errors.append(f"{name}: status must be one of {', '.join(sorted(STATUS))}")
        if meta.get("scope") and meta["scope"] not in SCOPE:
            errors.append(f"{name}: scope must be work or personal")
        if name in asked and "open-questions.md" not in text:
            warnings.append(f"{name}: open-questions.md has a question about it that the card does not mention; "
                            "link it there, and in next if it holds up the next step")
        newest = parse_day(meta.get("as_of"))
        if meta.get("as_of") and not newest:
            errors.append(f"{name}: as_of needs a full date (YYYY-MM-DD)")
        if meta.get("status") == "active":
            if newest and (today - newest).days > STALE_DAYS:
                warnings.append(f"{name}: active, but its newest fact is from {newest}")
            due = [d for d in (parse_day(m.group()) for m in FULL_DATE.finditer(meta.get("next", ""))) if d]
            if due and max(due) < today:
                warnings.append(f"{name}: the next step mentions {max(due)}, which has passed")
        rows = [line for line in start_text.splitlines() if name in unquote(line)]
        if start_text and not rows:
            errors.append(f"{name}: not linked from START_HERE.md")
        for row in rows:
            shown = {cell.strip().lower() for cell in row.split("|")} & STATUS
            if shown and meta.get("status") in STATUS and meta["status"] not in shown:
                errors.append(f"START_HERE.md: shows {name} as {shown.pop()}, but the card says {meta['status']}")

    for path in [book / "working-with-me.md", book / "pitfalls.md", *cards]:
        if not path.is_file():
            continue
        text = text_of(path)
        _, body = split_frontmatter(text)
        offset = len(text.splitlines()) - len(body.splitlines())
        for number, line in bullets(body):
            tag = TAG.match(line)
            if not tag:
                errors.append(f"{path.relative_to(book).as_posix()}:{number + offset}: "
                              "needs a tag such as [said 2026-05-28]")
            elif tag.group(2) != "undated" and not parse_day((tag.group(2) + "-01-01")[:10]):
                errors.append(f"{path.relative_to(book).as_posix()}:{number + offset}: no such date: {tag.group(2)}")
            expires = EXPIRES.search(line)
            if expires:
                warnings.append(f"{path.relative_to(book).as_posix()}:{number + offset}: "
                                f"“{expires.group()}” will mean something else later; use a date")

    for path in sorted(book.rglob("*")):
        rel = path.relative_to(book).as_posix()
        if not path.is_file() or path.suffix.lower() not in {".md", ".txt", ".json", ".yaml", ".yml", ".py", ".sh"}:
            continue
        text = text_of(path)
        for number, kind in find_secrets(text):
            if kind.startswith("possible"):
                warnings.append(f"{rel}:{number}: {kind}; if it is one, write where it is kept instead")
            else:
                errors.append(f"{rel}:{number}: looks like a {kind}; remove it")
        if rel.startswith(("raw/", "toolbox/skills/")) or path.suffix.lower() != ".md":
            continue
        body = split_frontmatter(text)[1]
        for match in NUMBERED.finditer(body):
            warnings.append(f"{rel}: “{match.group()}” will point elsewhere once a question is answered; name the question")
        for word in sorted(set(LEFTOVER.findall(body))):
            warnings.append(f"{rel}: “{word}” means nothing to another assistant")
        for target in LINK.findall(CODE.sub("", body)):
            if re.match(r"[a-z][a-z0-9+.\-]*:|#", target, re.IGNORECASE):
                continue
            if not (path.parent / unquote(target.split("#")[0])).exists():
                errors.append(f"{rel}: broken link to {target}")
    return errors, warnings


def main():
    parser = argparse.ArgumentParser(description="Check a handover book.")
    parser.add_argument("book", type=Path)
    args = parser.parse_args()
    safe_output()
    errors, warnings = check(args.book)
    for line in errors:
        print(f"ERROR    {line}")
    for line in warnings:
        print(f"warning  {line}")
    print(f"{len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
