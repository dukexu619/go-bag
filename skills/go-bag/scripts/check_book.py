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

STATUS = {"active", "paused", "done", "idea"}
SCOPE = {"work", "personal"}
CHOICES = {"yes", "no", "undecided"}
CARD_KEYS = ("title", "status", "scope", "as_of", "goal", "next")
START_LIMIT = 150
STALE_DAYS = 90

TAG = re.compile(r"^\[(said|record|inferred) (undated|\d{4}(?:-\d{2}(?:-\d{2})?)?)\]\s+\S")
FULL_DATE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")

SECRETS = {
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "API key or token": re.compile(
        r"\b(sk-[A-Za-z0-9_\-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}"
        r"|hf_[A-Za-z0-9]{25,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_\-]{30,}|xox[abprs]-[A-Za-z0-9\-]{10,}"
        r"|eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{5,})"
    ),
    "password": re.compile(r"(?i)(?:password|passwd|passcode|密码|口令)\s*(?:is|=|:|：|是|为)\s*[^\s,，。;；]{4,}"),
    "IBAN": re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,3})?\b"),
    "citizen number": re.compile(r"(?i)\b(?:bsn|ssn|身份证号?)\D{0,8}\d[\d\- ]{7,17}[\dXx]\b"),
}
CARD_NUMBER = re.compile(r"(?<![\d.\-])\d(?:[ -]?\d){12,18}(?![\d.\-])")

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


def luhn(number):
    digits = [int(c) for c in number if c.isdigit()][::-1]
    total = sum(digits[0::2]) + sum(sum(divmod(2 * d, 10)) for d in digits[1::2])
    return len(set(digits)) > 1 and total % 10 == 0


def iban_ok(text):
    s = text.replace(" ", "")
    return int("".join(str(int(c, 36)) for c in s[4:] + s[:4])) % 97 == 1


def find_secrets(text):
    """Yield (line number, kind). The secret itself is never returned."""
    for number, line in enumerate(text.splitlines(), 1):
        for kind, pattern in SECRETS.items():
            for match in pattern.finditer(line):
                if kind != "IBAN" or iban_ok(match.group()):
                    yield number, kind
                    break
        if any(luhn(m.group()) for m in CARD_NUMBER.finditer(line)):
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
    """Return [(project, choice, card file name or "")] from the table in selection.md."""
    rows = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.lstrip().startswith("|") and len(cells) >= 3 and cells[1].lower() in CHOICES:
            card = re.search(r"projects/([^)\s\]]+\.md)", cells[2])
            rows.append((cells[0], cells[1].lower(), card.group(1) if card else ""))
    return rows


def parse_day(value):
    match = FULL_DATE.search(value or "")
    try:
        return date(*map(int, match.groups())) if match else None
    except ValueError:
        return None


def bullets(body):
    """Yield (line number, text) of top-level bullets outside code blocks."""
    fenced = False
    for number, line in enumerate(body.splitlines(), 1):
        if line.startswith("```"):
            fenced = not fenced
        elif not fenced and re.match(r"[-*] ", line):
            yield number, line[2:].strip()


def check(book, today=None):
    today = today or date.today()
    errors, warnings = [], []
    if not book.is_dir():
        return [f"{book} is not a folder"], []

    def text_of(path):
        return path.read_text(encoding="utf-8")

    start = book / "START_HERE.md"
    for needed in ("START_HERE.md", "working-with-me.md", "selection.md", "open-questions.md"):
        if not (book / needed).is_file():
            errors.append(f"{needed} is missing")
    if not (book / "glossary.md").is_file():
        warnings.append("glossary.md is missing; explain the user's codes and nicknames there")
    cards = sorted((book / "projects").glob("*.md"))
    if not cards:
        errors.append("projects/ has no cards")
    if not (book / "selfcheck" / "questions.md").is_file():
        warnings.append("selfcheck/questions.md is missing, so nobody can test the book")

    if (book / "selection.md").is_file():
        rows = read_selection(text_of(book / "selection.md"))
        if not rows:
            errors.append("selection.md: no table rows with yes, no or undecided")
        names = {card.name for card in cards}
        for project, choice, card in rows:
            if choice == "yes" and card not in names:
                errors.append(f"selection.md: {project} is picked but has no card")
            elif choice != "yes" and card in names:
                errors.append(f"selection.md: {project} has a card but the user has not picked it")
        for name in sorted(names - {card for _, _, card in rows}):
            errors.append(f"projects/{name}: not listed in selection.md")
        waiting = sum(choice == "undecided" for _, choice, _ in rows)
        if waiting:
            warnings.append(f"selection.md: the user still has to choose on {waiting}")

    start_text = text_of(start) if start.is_file() else ""
    if start_text:
        if not parse_day(split_frontmatter(start_text)[0].get("as_of", "")):
            errors.append("START_HERE.md: as_of needs a date (YYYY-MM-DD)")
        if len(start_text.splitlines()) > START_LIMIT:
            warnings.append(f"START_HERE.md is over {START_LIMIT} lines; move detail into other files")

    for card in cards:
        name = f"projects/{card.name}"
        meta, _ = split_frontmatter(text_of(card))
        for key in CARD_KEYS:
            if not meta.get(key):
                errors.append(f"{name}: {key} is missing")
        if meta.get("status") and meta["status"] not in STATUS:
            errors.append(f"{name}: status must be one of {', '.join(sorted(STATUS))}")
        if meta.get("scope") and meta["scope"] not in SCOPE:
            errors.append(f"{name}: scope must be work or personal")
        newest = parse_day(meta.get("as_of"))
        if meta.get("as_of") and not newest:
            errors.append(f"{name}: as_of needs a full date (YYYY-MM-DD)")
        if meta.get("status") == "active":
            if newest and (today - newest).days > STALE_DAYS:
                warnings.append(f"{name}: active, but its newest fact is from {newest}")
            due = [d for d in (parse_day(m.group()) for m in FULL_DATE.finditer(meta.get("next", ""))) if d]
            if due and max(due) < today:
                warnings.append(f"{name}: the next step mentions {max(due)}, which has passed")
        rows = [line for line in start_text.splitlines() if name in line]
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
            if not TAG.match(line):
                errors.append(f"{path.relative_to(book).as_posix()}:{number + offset}: "
                              "needs a tag such as [said 2026-05-28]")
            expires = EXPIRES.search(line)
            if expires:
                warnings.append(f"{path.relative_to(book).as_posix()}:{number + offset}: "
                                f"“{expires.group()}” will mean something else later; use a date")

    for path in sorted(book.rglob("*")):
        rel = path.relative_to(book).as_posix()
        if not path.is_file() or path.suffix.lower() not in {".md", ".txt", ".json", ".yaml", ".yml", ".py", ".sh"}:
            continue
        try:
            text = text_of(path)
        except UnicodeDecodeError:
            errors.append(f"{rel}: not UTF-8")
            continue
        for number, kind in find_secrets(text):
            errors.append(f"{rel}:{number}: looks like a {kind}; remove it")
        if rel.startswith(("raw/", "toolbox/skills/")) or path.suffix.lower() != ".md":
            continue
        body = split_frontmatter(text)[1]
        for match in NUMBERED.finditer(body):
            warnings.append(f"{rel}: “{match.group()}” will point elsewhere once a question is answered; name the question")
        for word in sorted(set(LEFTOVER.findall(body))):
            warnings.append(f"{rel}: “{word}” means nothing to another assistant")
        for target in LINK.findall(body):
            if re.match(r"[a-z][a-z0-9+.\-]*:|#", target, re.IGNORECASE):
                continue
            if not (path.parent / target.split("#")[0]).exists():
                errors.append(f"{rel}: broken link to {target}")
    return errors, warnings


def main():
    parser = argparse.ArgumentParser(description="Check a handover book.")
    parser.add_argument("book", type=Path)
    args = parser.parse_args()
    errors, warnings = check(args.book)
    for line in errors:
        print(f"ERROR    {line}")
    for line in warnings:
        print(f"warning  {line}")
    print(f"{len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
