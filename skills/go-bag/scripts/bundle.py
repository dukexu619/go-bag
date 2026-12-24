#!/usr/bin/env python3
"""Make the copy of a handover book that goes to another assistant.

    python bundle.py handover/ --out handover-work.md --scope work
    python bundle.py handover/ --out handover-work/ --scope work --folder

One Markdown file, or a folder with --folder. The rules:

1. Only cards marked yes in selection.md are copied; with --scope work, only those with scope: work.
   Without a selection.md that says so, nothing is. raw/, selection.md, the self-check and copied
   skills always stay out.
2. With --scope work, an entry marked (personal) stays out, with everything nested in it or under that
   heading. So does an entry outside the cards that names a personal card and no work card.
3. With --scope work, an entry outside the cards that names no work card is listed. Only in
   open-questions.md does a question that names a work card also speak for the lines nested in it.
4. In every file, an entry that names a private project, has something like the marker, stands under or
   right after such an entry, or may hold a password is listed too.

If anything is listed, nothing is written and the exit code is 1. Mark the entries (personal) or
(work), and run again with the --reviewed code once the user has read the list. The code covers the
lines that were listed and nothing else: a line that is new, changed or moved to another heading is
listed again. What was approved is kept in the book as .bundle-reviewed, which holds no text; without
that file every line is listed. A secret stops the copy altogether.

An entry in a work card, or one that names a work card, is copied without being shown unless rule 4
applies. No script can recognize all private text: read the copy before sharing it.
Standard library only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from collections import namedtuple
from pathlib import Path
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_book import find_secrets, read_selection, read_text, safe_output, split_frontmatter  # noqa: E402

ORDER = {"active": 0, "paused": 1, "idea": 2, "done": 3}
SHARED = ("START_HERE.md", "working-with-me.md", "voice.md", "pitfalls.md", "glossary.md")
LAST = ("open-questions.md", "toolbox/INDEX.md")
APPROVED = ".bundle-reviewed"

PERSONAL = re.compile(r"[(（]\s*personal\s*[)）]", re.IGNORECASE)
WORK = re.compile(r"[(（]\s*work\s*[)）]", re.IGNORECASE)
# Close to the marker, but not it: (personal, health), [private], （私事）
ALMOST = re.compile(r"[(（\[【{][^)）\]】}]*(?:\bpersonal\b|\bprivate\b|个人|個人|私人|私事|私密|隐私|隱私)[^)）\]】}]*[)）\]】}]"
                    r"|\bscope:\s*personal\b", re.IGNORECASE)

DATE_LINE = re.compile(r"(?:as_of|written): \d{4}-\d{2}-\d{2}$")
CJK = "\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af"
LATIN = "A-Za-z0-9\u00c0-\u024f"
# Words in a title that say nothing about which project it is.
COMMON = set("the and for with new old project projects website site paper plan work notes app personal my".split()
             + "项目 网站 论文 计划 工作 个人 我的".split())

Block = namedtuple("Block", "start end kind depth")  # depth: heading level, or how far it is indented
Entry = namedtuple("Entry", "file line text why kind key", defaults=("", ""))
Result = namedtuple("Result", "files text hidden dropped unclear")


# ---------------------------------------------------------------- splitting a file into entries


def split_entries(text):
    """Return (lines, blocks). A block is one heading, table row, frontmatter line, paragraph, list item, quote
    or code block. The deeper a block, the more it belongs to the one before it: a quote or code block to the
    text above, a table row to the table's title row.
    """
    lines = text.splitlines()
    blocks, number, gap = [], 0, True

    def add(end, kind, depth):
        blocks.append(Block(number, end, kind, depth))
        return end

    closing = lines.index("---", 1) if lines[:1] == ["---"] and "---" in lines[1:] else 0
    if all(re.match(r"\w+:|[ \t]|$", line) for line in lines[1:closing]):  # frontmatter; an indented line goes on
        starts = [n for n in range(1, closing) if n == 1 or lines[n][:1] not in ("", " ", "\t")]
        for number, end in zip(starts, starts[1:] + [closing]):
            add(end, "front", 0)
        number = closing
    while number < len(lines):
        line = lines[number]
        bare = line.strip()
        depth = len(line.expandtabs(4)) - len(line.expandtabs(4).lstrip())
        last = blocks[-1] if blocks else None
        attached = last.depth + (last.kind not in ("quote", "code")) if last and last.kind in ("item", "text", "quote", "code") else depth
        item = re.match(r"([-*+]|\d+[.)])\s", bare)
        fence = re.match(r"(?:(?:[-*+]|\d+[.)])\s+)?(```+(?=[^`]*$)|~~~+)", bare)
        end = fence and next((n + 1 for n in range(number + 1, len(lines)) if re.match(
            rf"\s*{re.escape(fence.group(1))}{re.escape(fence.group(1)[0])}*\s*$", lines[n])), None)
        heading = re.match(r" {0,3}(#{1,6})(?:\s|$)", line)
        rule = re.match(r"\|?[\s:|-]*-{3}[\s:|-]*$", bare)
        if bare and end:  # a code block; one that never closes is ordinary text
            number = add(end, "item" if item else "code", depth if item else max(depth, attached))
        elif heading:
            number = add(number + 1, "heading", len(heading.group(1)))
        elif rule and last and last.kind == "row" and last.end == number:
            blocks[-1] = last._replace(kind="title")
            number += 1
        elif not bare or rule:
            number += 1
        elif item:
            number = add(number + 1, "item", depth)
        elif bare.startswith("|"):
            table = not gap and last and last.kind in ("title", "row")
            number = add(number + 1, "row", last.depth + (last.kind == "title") if table else depth)
        elif not gap and last and last.kind in ("item", "text", "quote") and (last.kind == "quote" or bare[0] != ">"):
            blocks[-1] = last._replace(end=number + 1)
            number += 1
        else:
            number = add(number + 1, "quote" if bare[0] == ">" else "text", max(depth, attached) if bare[0] == ">" else depth)
        gap = not bare or bool(heading) or bool(end)
    return lines, blocks


# ---------------------------------------------------------------- which project does a text name?


def same_accents(text):
    """An ü typed as two characters becomes one."""
    return unicodedata.normalize("NFC", text)


def names_file(text, names):
    """Return the card file names used in the text. Longest first, so art.md is not found in "my art.md"."""
    text, found = same_accents(unquote(text)), set()
    for name in sorted(names, key=len, reverse=True):
        before = f"{LATIN}_./\\-" + ("" if name[:1].isascii() else CJK)
        pattern = re.compile(rf"(?:projects/|(?<![{before}])){re.escape(same_accents(name))}(?![{LATIN}_])")
        text, count = pattern.subn(" ", text)
        if count:
            found.add(name)
    return found


def in_parentheses(text, titles):
    said = {part.strip().casefold() for part in re.findall(r"[(（]([^()（）]+)[)）]", text)}
    return any(title.casefold() in said for title in titles if title)


def words_of(title):
    words = {word.lower() for word in re.findall(rf"[{LATIN}]{{3,}}", title) if not word.isdigit()}
    for run in re.findall(rf"[{CJK}]{{2,}}", title):
        words |= {run[i:i + 2] for i in range(len(run) - 1)}
    return words - COMMON


def telling_words(private, shared):
    """Words that point to a private project and to no shared one."""
    known = set().union(*map(words_of, shared)) if shared else set()
    found = set()
    for title in private:
        title = same_accents(title)
        own = words_of(title) - known
        found |= own or ({title.lower()} if title.strip() else set())
    return found


def mentions(text, words):
    text = same_accents(unquote(text)).lower()
    for word in sorted(words):
        if re.search(rf"[{CJK}]", word):
            if word in text:
                return word
        elif re.search(rf"(?<![{LATIN}]){re.escape(word)}(?:s|es)?(?![{LATIN}])", text):
            return word
    return ""


# ---------------------------------------------------------------- building


def read(book, rel):
    try:
        return read_text(book / rel)
    except UnicodeDecodeError:
        raise SystemExit(f"{rel}: not UTF-8; save it as UTF-8. Nothing was written.") from None


def step_out(under, block):
    """Take from `under`, a list of (block, ...), whatever `block` no longer stands under."""
    heading = block.kind == "heading"
    while under and (under[-1][0].depth >= block.depth if (under[-1][0].kind == "heading") == heading else heading):
        under.pop()


def judge(blocks, look):
    """Yield (block, "drop", "ask" or "", why). `look` judges a block by its own text; here its surroundings count too."""
    under = []  # the headings and entries around this one, each with its verdict
    after = ""  # a private paragraph may be the title of what follows, a private item may go on in the next paragraph
    for block in blocks:
        step_out(under, block)
        if block.kind == "heading" or after == "item" and block.kind == "item":
            after = ""
        around = [verdict for _, verdict in under]
        verdict, why = look(block)
        if "drop" in around:
            verdict = "drop"
        elif verdict != "drop" and not why and verdict != "work" and ("ask" in around or after):
            verdict, why = "ask", "stands under or after a line that may be private"
        yield block, verdict, why
        spreads = verdict if verdict == "drop" or why and "password" not in why else ""
        under.append((block, spreads))
        if spreads and block.kind in ("item", "text"):
            after = "text" if block.kind == "text" or after == "text" else "item"


def under_work_questions(blocks, lines, is_work):
    """The first lines of the blocks that are indented under a top-level question that names a work card."""
    tied, question = set(), False
    for block in blocks:
        if block.kind != "heading" and lines[block.start][:1] in (" ", "\t"):
            if question:
                tied.add(block.start)
        else:
            question = block.kind == "item" and is_work(block)
    return tied


def keys_of(rel, blocks, lines):
    """Return {first line: what identifies the block}: its text, what it stands under, and which copy of it this is."""
    keys, under, seen = {}, [], {}
    for block in blocks:
        step_out(under, block)
        text = "\n".join(lines[block.start:block.end]).strip()
        path = (rel, *(text for _, text in under), text)
        seen[path] = seen.get(path, 0) + 1
        keys[block.start] = (*path, seen[path])
        under.append((block, text))
    return keys


def bundle(book, scope="all"):
    if not (book / "selection.md").is_file():
        raise SystemExit("selection.md is missing. It says which projects may be copied, so nothing was written.")
    rows = read_selection(read(book, "selection.md"))
    if not rows:
        raise SystemExit("selection.md has no table rows with yes, no or undecided, so nothing was written.")
    picked = {card for _, choice, card in rows if choice == "yes"} - {card for _, choice, card in rows if choice != "yes"}

    cards, titles, hidden = [], {}, {}
    for path in sorted((book / "projects").glob("*.md")):
        if not path.is_file():
            continue
        meta, _ = split_frontmatter(read(book, f"projects/{path.name}"))
        titles[path.name] = meta.get("title", "")
        if path.name not in picked:
            hidden[path.name] = "not marked yes in selection.md"
        elif scope == "work" and meta.get("scope") != "work":
            hidden[path.name] = "not marked scope: work"
        else:
            cards.append((ORDER.get(meta.get("status"), 9), path.name))
    shown = [name for _, name in sorted(cards)]
    left_out = [project for project, choice, _ in rows if choice != "yes"]
    private = [titles[name] for name in hidden] + [Path(name).stem for name in hidden] + left_out
    words = telling_words(private, [titles[name] for name in shown] + [Path(name).stem for name in shown])

    files, dropped, unclear = [], [], []
    for rel in (*SHARED, *(f"projects/{name}" for name in shown), *LAST):
        if not (book / rel).is_file():
            continue
        content = read(book, rel)
        lines, blocks = split_entries(content)
        in_card = rel.startswith("projects/")
        secrets = dict(sorted(find_secrets(content), key=lambda found: not found[1].startswith("possible")))

        def text_of(block):
            return "\n".join(lines[block.start:block.end]).strip()

        def work_named(text):
            return names_file(text, titles) - set(hidden) or in_parentheses(text, [titles[name] for name in shown])

        tied = under_work_questions(blocks, lines, lambda block: work_named(text_of(block))) if rel == "open-questions.md" else ()
        keys = keys_of(rel, blocks, lines)

        def look(block):
            """Return ("drop", "ask", "work" or "", why)."""
            text = text_of(block)
            named = names_file(text, titles)
            private_name = named & set(hidden) or in_parentheses(text, [titles[name] for name in hidden])
            work_name = work_named(text)
            word = mentions(text, words)
            if scope == "work" and (PERSONAL.search(text) or private_name and not (work_name or in_card)):
                return "drop", ""
            for number in range(block.start + 1, block.end + 1):
                if number in secrets:
                    return "ask", f"may hold a {secrets[number].replace('possible ', '')}"
            if private_name:
                return "ask", "names a private project"
            if WORK.search(text):
                return "work", ""
            if word:
                return "ask", f"contains “{word}”"
            if scope == "work" and ALMOST.search(text):
                return "ask", "write (personal) to leave it out, (work) to keep it"
            if scope == "work" and not (in_card or work_name or block.start in tied or DATE_LINE.match(text)):
                return "ask", ""
            return "", ""

        gone = set()
        for block, verdict, why in judge(blocks, look):
            if verdict == "drop":
                gone.update(range(block.start, block.end))
                dropped.append(Entry(rel, block.start + 1, text_of(block), ""))
            elif verdict == "ask":
                key = hashlib.sha256(repr((why, keys[block.start])).encode("utf-8", "replace")).hexdigest()[:16]
                unclear.append(Entry(rel, block.start + 1, text_of(block), why, block.kind, key))
        for number, kind in secrets.items():
            if number - 1 not in gone and not kind.startswith("possible"):
                raise SystemExit(f"{rel}, line {number}: looks like a {kind}. Nothing was written.")
        kept = "\n".join(line for number, line in enumerate(lines) if number not in gone)
        files.append((rel, re.sub(r"\n{3,}", "\n\n", kept).strip()))

    parts = ["This file is a whole handover book in one piece. A link such as `projects/x.md` "
             "refers to the part marked `FILE: projects/x.md` below."]
    parts += [f"<!-- ===== FILE: {rel} ===== -->\n\n{text}" for rel, text in files]
    return Result(files, "\n\n".join(parts) + "\n", hidden, dropped, unclear)


def review_code(entries):
    return hashlib.sha256("\n".join(e.key for e in entries).encode("utf-8")).hexdigest()[:8]


def read_approved(book, scope):
    """Return (keys approved, keys listed last, code of that list). Anything odd in the file counts as nothing approved."""
    try:
        kept = json.loads((book / APPROVED).read_text(encoding="utf-8"))[scope]
        return set(kept["approved"]), set(kept["listed"]), str(kept["code"])
    except (OSError, ValueError, KeyError, TypeError):
        return set(), set(), ""


def save_approved(book, scope, approved, listed=(), code=""):
    try:
        kept = json.loads((book / APPROVED).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        kept = {}
    kept = kept if isinstance(kept, dict) else {}
    kept[scope] = {"approved": sorted(approved), "listed": sorted(listed), "code": code}
    try:
        (book / APPROVED).write_text(json.dumps(kept), encoding="utf-8")
    except OSError:
        pass  # a book that cannot be written to: everything is listed again next time


def to_be_shown(book, scope, unclear, code):
    """Return the entries the user has not approved. `code` approves the list it was printed under, and no other line."""
    approved, listed, last = read_approved(book, scope)
    if code and code == last:
        approved |= listed
    left = [entry for entry in unclear if entry.key not in approved]
    if left and code == review_code(left):
        left = []
        approved |= {entry.key for entry in unclear}
    approved &= {entry.key for entry in unclear}  # a line that is gone and comes back is new
    if unclear or last:
        save_approved(book, scope, approved, [entry.key for entry in left], review_code(left) if left else "")
    return left


def short_form(entry):
    """A title, a table's title row or a link to another file of the book as a few words; "" for anything else."""
    own = r"\[([^\]]*)\]\((?:\.{1,2}/)*(?:" + "|".join(map(re.escape, SHARED + LAST)) + r")(?:#[^)\s]*)?\)"
    link = entry.kind == "item" and re.match(r"(?:[-*+]|\d+[.)])\s+" + own, entry.text)
    if entry.why or not (link or entry.kind in ("heading", "title")) or len(entry.text) > 100 or "\n" in entry.text:
        return ""
    return re.sub(own, r"\1", re.sub(r"^(?:#+|[-*+]|\d+[.)])\s+", "", entry.text)).strip("| ")


def print_review(entries, scope, skipped=0):
    print("Nothing was written. The script cannot tell whether these lines may be shared.")
    if skipped:
        print(f"{skipped} lines you approved before are not repeated. To see them all, delete {APPROVED} in the book.")
    short, number = {}, 0
    for entry in entries:
        if short_form(entry):
            short.setdefault(entry.file, []).append(short_form(entry))
    rest = [entry for entry in entries if not short_form(entry)]
    for title, part in (("LOOK HERE FIRST", [e for e in rest if e.why]), ("NOT TIED TO A WORK PROJECT", [e for e in rest if not e.why])):
        file = None
        if part:
            print(f"\n{title}")
        for entry in part:
            if file != entry.file:
                file = entry.file
                print(f"\n{file}")
            number += 1
            print(f"{f'[{number}]':>5} " + re.sub(r"\n\s*", "\n      ", entry.text) + (f"\n      ^ {entry.why}" if entry.why else ""))
    if short:
        print("\nALSO COPIED: titles and links\n")
        for file, texts in short.items():
            print(f"{file}: {' · '.join(texts)}")
    print("\nShow the user this list as it is and ask: Which of these numbers or titles are private?")
    print("End those entries with (personal) in the book." if scope == "work" else "Take those out of the book.")
    print(f"Then run this again with: --reviewed {review_code(entries)}")
    print("It approves the other lines listed here. New or changed lines will be shown.")


def rough_tokens(text):
    """Rough size: about one token per Chinese character, one per four others."""
    wide = len(re.findall(rf"[{CJK}]", text))
    return wide + (len(text) - wide) // 4


def main():
    parser = argparse.ArgumentParser(description="Make the copy of a handover book that goes to another assistant.")
    parser.add_argument("book", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--scope", choices=("all", "work"), default="all")
    parser.add_argument("--folder", action="store_true", help="write a folder instead of one file")
    parser.add_argument("--reviewed", default="", metavar="CODE", help="the code printed under the list the user has read")
    args = parser.parse_args()
    safe_output()
    if not (args.book / "START_HERE.md").is_file():
        raise SystemExit(f"{args.book} has no START_HERE.md")
    if args.folder and args.out.exists() and (not args.out.is_dir() or any(args.out.iterdir())):
        raise SystemExit(f"{args.out} is not an empty folder; choose a new one.")
    result = bundle(args.book, args.scope)
    left = to_be_shown(args.book, args.scope, result.unclear, args.reviewed)
    if left:
        print_review(left, args.scope, len(result.unclear) - len(left))
        return 1
    if args.folder:
        for rel, text in result.files:
            target = args.out / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text + "\n", encoding="utf-8")
    else:
        args.out.write_text(result.text, encoding="utf-8")
    print(f"{args.out}: {len(result.text):,} characters, roughly {rough_tokens(result.text):,} tokens")
    for name, why in result.hidden.items():
        print(f"left out projects/{name}: {why}")
    for entry in result.dropped:
        print(f"left out {entry.file}:{entry.line}: {entry.text.splitlines()[0][:70]}")
    if (args.book / "toolbox" / "skills").is_dir():
        print("not included: toolbox/skills/. Hand those over separately if they may be shared.")
    if args.scope == "work":
        print("Lines that belong to a work project were not shown to you.")
    print("Read it yourself before you share it: this script cannot recognize everything that is private.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
