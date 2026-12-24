#!/usr/bin/env python3
"""Turn an official Claude export into readable Markdown.

    python read_export.py EXPORT.zip [MORE.zip | FOLDER ...] --out work/

Reads the data export (JSON) and the memory export (a ZIP of Markdown files). Writes to --out:
    index.md         every chat, newest first
    projects.md      every project, newest first
    signals.md       sentences where the user seems to state a standing wish
    skipped.md       records that could not be read, if there were any
    conversations/   one Markdown file per chat
    artifacts/       text of artifacts and files that the chats contain, one file per version
    memory/          saved memory files
    projects/        project descriptions, instructions and documents
    other/           scheduled tasks and anything not recognised, as JSON

A second run into the same folder replaces what the first one wrote and leaves other files alone.
If there is nothing to read, it says why, writes nothing and exits with code 1.

Standard library only. Archives are read in place, never unpacked, and account
and sign-in files are skipped.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import shutil
import sys
import tempfile
import zipfile
from collections import namedtuple
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_book import safe_output  # noqa: E402

SKIP = {"login_history.json", "users.json"}
ROOT_ID = "00000000-0000-4000-8000-000000000000"
OWN_FILES = ".read_export.json"  # names what a run wrote, so that the next run may replace it

# Phrases that often mark a standing wish. Candidates only: a person or a model
# still has to read them.
SIGNALS = re.compile(
    r"\b(always|never(?! ?mind)|don'?t(?! (?:know|worry|mind|think))|do not|please remember|please use|from now on|"
    r"next time|in future|in all my|i prefer|i hate|i dislike|i told you|stop \w+ing|make sure|ask me|tell me first|"
    r"check with me|not how i)\b"
    r"|^no (?!problem|need|worries|idea|that|this|it|i\b)\w"
    r"|记住|以后|下次|不要|(?<![特区分级类性个识告差鉴辨派])别(?![的人墅名扭称致处针])|一定要|务必|始终|一律"
    r"|我希望|我更喜欢|我不喜欢|每次|默认|先.{0,6}(问|确认)",
    re.IGNORECASE,
)

Report = namedtuple("Report", "counts problems skipped notes")


# ---------------------------------------------------------------- reading


def iter_array(stream, first_read=1 << 20):
    """Yield the items of a top-level JSON array without loading all of it.

    Exports can hold hundreds of megabytes in one array. The read size doubles
    while an item is incomplete, so one very large chat stays affordable.
    Any other top-level value is yielded as a single item.
    """
    text = io.TextIOWrapper(stream, encoding="utf-8-sig")
    try:
        decoder = json.JSONDecoder()
        buf = text.read(first_read)
        size = first_read
        pos = len(buf) - len(buf.lstrip())
        if buf[pos : pos + 1] != "[":
            yield json.loads(buf + text.read())
            return
        pos += 1
        while True:
            while pos < len(buf) and buf[pos] in " \t\r\n,":
                pos += 1
            if pos < len(buf):
                if buf[pos] == "]":
                    return
                try:
                    item, end = decoder.raw_decode(buf, pos)
                except json.JSONDecodeError:
                    pass
                else:
                    # A bare number at the edge of the buffer may be cut short.
                    if end < len(buf) or not isinstance(item, (int, float)):
                        yield item
                        pos = end
                        size = first_read
                        continue
            more = text.read(size)
            if not more:
                raise ValueError("the JSON array ends unexpectedly; the file may be cut off")
            buf = buf[pos:] + more
            pos = 0
            size *= 2
    finally:
        text.detach()


def sources(paths, problems, notes):
    """Yield (name, "json" or "memory", open_function) for every file to read in ZIPs, folders or files."""

    def pick(names, label):
        """JSON if there is any. Markdown alone is the memory export, documented as a ZIP of Markdown files."""
        data = [n for n in names if n.lower().endswith(".json")]
        notes_md = [n for n in names if n.lower().endswith(".md")]
        zips = [n for n in names if n.lower().endswith(".zip")]
        if notes_md and (data or zips):
            notes.append(f"{label}: {len(notes_md)} Markdown files beside the data were not read. "
                         "If they are your memory export, name that ZIP or folder separately.")
        return [(n, "json") for n in data] or [(n, "memory") for n in notes_md if not zips], zips

    def from_zip(file, label):
        try:
            with zipfile.ZipFile(file) as archive:
                chosen, zips = pick(sorted(archive.namelist()), label)
                for name, kind in chosen:
                    yield name.replace("\\", "/"), kind, (lambda n=name: archive.open(n))
                for name in zips:
                    yield from from_zip(io.BytesIO(archive.read(name)), name)
        except (zipfile.BadZipFile, OSError, RuntimeError, NotImplementedError) as error:
            problems.append(f"{label}: {error}")

    for path in paths:
        if path.is_dir():
            names = sorted(f.relative_to(path).as_posix() for f in path.rglob("*") if f.is_file())
            chosen, zips = pick(names, path.name)
            for name, kind in chosen:
                yield name, kind, (lambda f=path / name: f.open("rb"))
            for name in zips:
                yield from from_zip(path / name, name)
        elif path.suffix.lower() == ".zip" or zipfile.is_zipfile(path):
            yield from from_zip(path, path.name)
        elif path.suffix.lower() in (".json", ".md"):
            yield path.name, "json" if path.suffix.lower() == ".json" else "memory", (lambda f=path: f.open("rb"))
        else:
            problems.append(f"{path.name}: not a ZIP, folder, JSON or Markdown file")


def kind_of(name, item):
    parts = PurePosixPath(name).parts
    if parts[-1] == "manifest.json" or parts[-1].endswith(".files.json"):
        return "ignore"
    if isinstance(item, dict):
        if "chat_messages" in item:
            return "conversation"
        if "mapping" in item:
            return "ChatGPT"
        if str(item.get("header", "")).startswith("Gemini"):
            return "Gemini"
        if "memory_files" in item or "conversations_memory" in item:
            return "memory"
        if "prompt_template" in item or "docs" in item:
            return "project"
    if any(p.startswith("memor") for p in parts):
        return "memory"
    return "other"


# ---------------------------------------------------------------- writing


def slug(text, limit=60):
    text = re.sub(r"[^\w\- ]+", " ", text or "", flags=re.UNICODE)
    text = re.sub(r"\s+", "-", text).strip("-_")
    text = text[:limit].rstrip("-") or "untitled"
    return text + "_" if re.fullmatch(r"(?i)con|prn|aux|nul|(com|lpt)\d", text) else text  # reserved on Windows


def day(value):
    return value[:10] if isinstance(value, str) else ""


def first(d, *keys):
    for key in keys:
        value = d.get(key)
        if value:
            return value
    return ""


def dicts(value):
    """The records in a list. Anything else in it is left to the caller to count."""
    return [entry for entry in value if isinstance(entry, dict)] if isinstance(value, list) else []


def odd(value):
    """How many entries dicts() would lose."""
    return 0 if value is None else len(value) - len(dicts(value)) if isinstance(value, list) else 1


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    stem, n = path.stem, 2
    while path.exists():
        path = path.with_name(f"{stem}-{n}{path.suffix}")
        n += 1
    path.write_text(text, encoding="utf-8", errors="replace")  # half an emoji becomes "?"
    return path


def active_branch(messages):
    """Return the branch ending in the newest message, and how many were left out.

    Edits and retries stay in the file as extra branches. If the parent links
    do not resolve, keep every message in file order.
    """
    by_id = {m.get("uuid"): m for m in messages if m.get("uuid")}
    if len(by_id) != len(messages) or not any(m.get("parent_message_uuid") for m in messages):
        return messages, 0
    newest = max(enumerate(messages), key=lambda p: (str(p[1].get("created_at") or ""), p[0]))[1]
    chain, seen, current = [], set(), newest
    while True:
        chain.append(current)
        seen.add(current["uuid"])
        parent = current.get("parent_message_uuid")
        if not parent or parent == ROOT_ID:
            break
        if parent not in by_id or parent in seen:
            return messages, 0
        current = by_id[parent]
    return chain[::-1], len(messages) - len(chain)


SUFFIX = {"text/markdown": ".md", "text/html": ".html", "image/svg+xml": ".svg",
          "application/vnd.ant.react": ".jsx", "application/vnd.ant.mermaid": ".mmd"}


def save_artifact(tool, made, out, known):
    """Save the text an artifact or file command carries and return the line for the chat.

    known maps the artifact to (title, suffix, newest text), so that an update gives a whole new version.
    """
    made = made if isinstance(made, dict) else {}
    path = str(made.get("path") or "")
    key = str(first(made, "id", "path", "title") or "untitled")
    title, suffix, newest = known.get(key, ("", "", None))
    title = str(made.get("title") or title or PurePosixPath(path).stem or key)
    ending = PurePosixPath(path).suffix
    suffix = suffix or (ending if re.fullmatch(r"\.\w{1,8}", ending) else SUFFIX.get(str(made.get("type")), ".txt"))
    text = first(made, "content", "file_text")
    old, new = made.get("old_str"), made.get("new_str")
    if isinstance(text, str) and text:
        newest = text
    elif isinstance(old, str) and old:
        new = new if isinstance(new, str) else ""
        if newest and newest.count(old) == 1:
            newest = text = newest.replace(old, new)
        else:
            text = f"Replace:\n\n{old}\n\nWith:\n\n{new}"
    else:
        text = ""
    known[key] = (title, suffix, newest)
    what = "artifact" if tool == "artifacts" else "file"
    if not text:
        return f"*[{what}: {title}, its text is not in the export]*"
    saved = write(out / "artifacts" / (slug(title) + suffix), text if text.endswith("\n") else text + "\n")
    return f"*[{what}: {title}, saved as artifacts/{saved.name}]*"


def message_text(message, attachment_limit, out, known):
    parts = []
    for block in dicts(message.get("content")):
        if block.get("type") == "text" and isinstance(block.get("text"), str):
            parts.append(block["text"])
        elif block.get("type") == "tool_use" and block.get("name") in ("artifacts", "create_file", "str_replace"):
            parts.append(save_artifact(block["name"], block.get("input"), out, known))
    if not any(parts) and message.get("text"):
        parts.append(str(message["text"]))
    named = set()
    for a in dicts(message.get("attachments")):
        name = str(first(a, "file_name") or "pasted text")
        named.add(name)
        body = str(a.get("extracted_content") or "")
        cut = " …(cut)" if len(body) > attachment_limit else ""
        quoted = body[:attachment_limit].replace("\n", "\n> ")
        parts.append(f"*[attachment: {name}]*" + (f"\n> {quoted}{cut}" if body else ""))
    for f in dicts(message.get("files")):
        name = str(first(f, "file_name") or "file")
        if name not in named:
            parts.append(f"*[file, not in the export: {name}]*")
    return "\n\n".join(part for part in parts if part).strip()


def spoken_text(message):
    """What the user typed, without attachments."""
    texts = [b["text"] for b in dicts(message.get("content")) if b.get("type") == "text" and isinstance(b.get("text"), str)]
    return "\n".join(texts) or str(message.get("text") or "")


def signal_sentences(text):
    for sentence in re.split(r"(?<=[.!?。！？；])\s*|\n+", text):
        sentence = sentence.strip()
        if 6 <= len(sentence) <= 300 and SIGNALS.search(sentence.replace("\u2019", "'")):
            yield sentence


def memory_path(out, name):
    parts = [slug(p) for p in PurePosixPath(name).with_suffix("").parts if p not in ("/", "..", ".")]
    return out.joinpath("memory", *(parts or ["memory"])).with_suffix(".md")


def write_memory(item, out):
    """Memory key names are not documented, so try the likely ones and keep the rest as JSON."""
    count = 0
    if isinstance(item, dict):
        overview = item.get("conversations_memory")
        if isinstance(overview, str) and overview.strip():
            write(out / "memory" / "overview.md", overview + "\n")
            count += 1
        files = item.get("memory_files")
        if isinstance(files, dict):
            files = [{"path": k, "content": v} for k, v in files.items()]
        for f in files if isinstance(files, list) else []:
            if not isinstance(f, dict):
                continue
            body = first(f, "content", "text", "body")
            if not isinstance(body, str) or not body:
                continue
            name = str(first(f, "path", "file_path", "name", "title") or "memory")
            updated = day(first(f, "updated_at", "updated", "created_at"))
            write(memory_path(out, name),
                  f"<!-- {name} · updated {updated or 'unknown'} -->\n\n{body}\n")
            count += 1
    known = {"account_uuid", "conversations_memory", "memory_files"}
    rest = {key: value for key, value in item.items() if value and key not in known} if isinstance(item, dict) else item
    if rest or not count:
        write(out / "other" / "memory.json", json.dumps(rest or item, ensure_ascii=False, indent=2))
    return count, bool(rest or not count)


def write_project(item, out):
    """Return (day, name, first words of the description, its file, instructions)."""
    name = " ".join(str(first(item, "name", "title") or "untitled").split())
    changed = day(first(item, "updated_at", "created_at"))
    rules = str(item.get("prompt_template") or "")
    folder = out / "projects" / slug(name)
    head = [f"# {name}", "", f"Updated: {changed or 'unknown'}", ""]
    if item.get("description"):
        head += ["## Description", "", str(item["description"]), ""]
    if rules:
        head += ["## Instructions", "", rules, ""]
    saved = write(folder / "project.md", "\n".join(head))
    for doc in dicts(item.get("docs")):
        if doc.get("content"):
            title = str(first(doc, "filename", "file_name", "title") or "document")
            write(folder / "docs" / (slug(PurePosixPath(title).stem) + ".md"), str(doc["content"]) + "\n")
    about = " ".join(str(item.get("description") or "").split())[:120]
    return changed, name.replace("|", "/"), about.replace("|", "/"), saved.relative_to(out).as_posix(), rules


def write_chat(item, out, attachment_limit):
    """Return (index row, standing wishes), or None for a chat without text."""
    messages, dropped = active_branch(dicts(item.get("chat_messages")))
    title = " ".join(str(first(item, "name") or "Untitled").split())
    updated = day(first(item, "updated_at", "created_at"))
    parts, wishes, known = [], [], {}
    for m in messages:
        who = "User" if m.get("sender") == "human" else "Assistant"
        body = message_text(m, attachment_limit, out, known)
        if body:
            parts.append(f"### {who} · {day(m.get('created_at')) or 'undated'}\n\n{body}")
        if who == "User":
            wishes += [(day(m.get("created_at")), s) for s in signal_sentences(spoken_text(m))]
    if not parts:
        return None
    note = f"\n{dropped} messages on other branches left out." if dropped else ""
    path = write(
        out / "conversations" / f"{updated or 'undated'}_{slug(title)}.md",
        f"# {title}\n\nCreated {day(item.get('created_at')) or 'unknown'}, updated {updated or 'unknown'}.{note}\n\n"
        + "\n\n".join(parts) + "\n",
    )
    name = f"conversations/{path.name}"
    return (updated, title.replace("|", "/"), len(parts), name), [(d, s, name) for d, s in wishes]


def read_all(paths, out, since, attachment_limit):
    """Write everything readable to out. One odd record costs that record, not the run."""
    rows, signals, projects = [], [], []
    counts = dict.fromkeys(("conversation", "empty", "older", "memory", "raw memory", "project", "other", "ChatGPT", "Gemini"), 0)
    problems, skipped, notes = [], [], []

    def take(name, item, where):
        kind = kind_of(name, item)
        if kind == "conversation":
            updated = day(first(item, "updated_at", "created_at"))
            if since and updated and updated < since:
                counts["older"] += 1
                return
            messages = item.get("chat_messages")
            lost = odd(messages) + sum(odd(m.get("attachments")) + odd(m.get("files")) for m in dicts(messages))
            if lost:
                skipped.append(f"{where}: {lost} unreadable parts left out, the rest of the chat kept")
            done = write_chat(item, out, attachment_limit)
            if not done:
                counts["empty"] += 1
                return
            rows.append(done[0])
            signals.extend(done[1])
            counts["conversation"] += 1
        elif kind == "memory":
            files, raw = write_memory(item, out)
            counts["memory"] += files
            if raw:
                counts["raw memory"] += 1
                notes.append("part of the memory has a layout this script does not know; it is kept as it was in other/memory.json.")
        elif kind == "project":
            if odd(item.get("docs")):
                skipped.append(f"{where}: {odd(item['docs'])} unreadable documents left out")
            changed, title, about, file, rules = write_project(item, out)
            projects.append((changed, title, about))
            signals.extend((changed, s, file) for s in signal_sentences(rules))
            counts["project"] += 1
        elif kind in counts:
            if not isinstance(item, dict) and PurePosixPath(name).name.lower().startswith("conversations"):
                raise TypeError("not a chat")
            counts[kind] += 1
            if kind == "other":
                label = first(item, "name", "title", "uuid") if isinstance(item, dict) else ""
                base = slug(PurePosixPath(name).stem + ("-" + str(label) if label else ""), 80)
                write(out / "other" / f"{base}.json", json.dumps(item, ensure_ascii=False, indent=2))

    for name, form, open_file in sources(paths, problems, notes):
        base = PurePosixPath(name).name.lower()
        if base in SKIP:
            continue
        if base == "manifest.json":
            notes.append("manifest.json lists download links; check that you have the file behind each one.")
            continue
        try:
            with open_file() as stream:
                if form == "memory":
                    write(memory_path(out, name), stream.read().decode("utf-8-sig"))
                    counts["memory"] += 1
                    continue
                for number, item in enumerate(iter_array(stream), 1):
                    where = f"{name}, item {number}"
                    try:
                        take(name, item, where)
                    except (AttributeError, IndexError, KeyError, TypeError, ValueError) as error:
                        skipped.append(f"{where}: skipped, {type(error).__name__}: {error}")
        except (ValueError, OSError, RuntimeError, NotImplementedError, zipfile.BadZipFile) as error:
            problems.append(f"{name}: {error}")

    counts["artifact"] = len(list((out / "artifacts").glob("*")))
    counts["skipped"] = len(skipped)

    rows.sort(reverse=True)
    index = ["# Chats, newest first", "", "| Updated | Title | Messages | File |", "|---|---|---|---|"]
    index += [f"| {d} | {t} | {n} | {f} |" for d, t, n, f in rows]
    write(out / "index.md", "\n".join(index) + "\n")

    projects.sort(reverse=True)
    table = ["# Projects, newest first", "", "| Updated | Project | Description |", "|---|---|---|"]
    table += [f"| {d} | {n} | {a} |" for d, n, a in projects]
    write(out / "projects.md", "\n".join(table) + "\n")

    signals.sort(reverse=True)
    lines = ["# Possible standing wishes, newest first", "",
             "Found by keyword. Read each where it was said before turning it into a rule.", ""]
    seen = set()
    for d, sentence, file in signals:
        if sentence not in seen:
            seen.add(sentence)
            lines.append(f"- {d} · {sentence} — {file}")
    write(out / "signals.md", "\n".join(lines) + "\n")
    if skipped or problems:
        write(out / "skipped.md", "\n".join(["# Not read", "", *(f"- {line}" for line in problems + skipped)]) + "\n")
    return Report(counts, problems, skipped, notes)


def why_nothing(report):
    """The reason why an export gave nothing to work with, or "" if it did."""
    counts = report.counts
    if any(counts[kind] for kind in ("conversation", "older", "memory", "raw memory", "project")):
        return ""
    for maker, hint in (("ChatGPT", "the ZIP also holds an HTML viewer"), ("Gemini", "Takeout can also export HTML")):
        if counts[maker]:
            return (f"This is a {maker} export. The script reads Claude exports only. Any assistant that can open files "
                    f"can still work from it ({hint}).")
    if report.problems or report.skipped:
        return "Nothing could be read:\n  " + "\n  ".join(report.problems + report.skipped)
    if any(note.startswith("manifest.json") for note in report.notes):
        return ("Only manifest.json is here, not your data. Open it and, signed in to the same account, download the links "
                "in it one at a time. They expire 24 hours after the export was made. Then run this again on those files.")
    if counts["empty"]:
        return f"All {counts['empty']} chats in this export are empty."
    if counts["other"]:
        return "The files were not recognised: no chats, memory or projects in them. Is this the ZIP from Claude?"
    return "There are no chats, memory files or projects in here. Is this the ZIP from Claude?"


def earlier_files(out):
    """What an earlier run wrote here. Refuses a folder that holds anything else."""
    if not out.exists() or out.is_dir() and not any(out.iterdir()):
        return []
    try:
        names = json.loads((out / OWN_FILES).read_text(encoding="utf-8"))
        return [name for name in names if not PurePosixPath(name).is_absolute() and ".." not in PurePosixPath(name).parts]
    except (OSError, ValueError, TypeError):
        raise SystemExit(f"{out} is not empty and not from an earlier run; choose a new folder.") from None


def convert(paths, out, since="", attachment_limit=2000):
    earlier = earlier_files(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    # Build beside the target and move at the end: a run that fails leaves the target as it was.
    building = Path(tempfile.mkdtemp(prefix=".read_export-", dir=str(out.parent)))
    try:
        report = read_all(paths, building, since, attachment_limit)
        reason = why_nothing(report)
        if reason:
            raise SystemExit(reason)
        names = sorted(path.relative_to(building).as_posix() for path in building.rglob("*") if path.is_file())
        for name in names:
            if (out / name).exists() and name not in earlier:
                raise SystemExit(f"{out / name} is not from an earlier run; choose a new folder.")
        for name in earlier:
            if (out / name).is_file():
                (out / name).unlink()
        for name in names:
            (out / name).parent.mkdir(parents=True, exist_ok=True)
            os.replace(building / name, out / name)
        (out / OWN_FILES).write_text(json.dumps(names, ensure_ascii=False, indent=0), encoding="utf-8")
        for folder in sorted((path for path in out.rglob("*") if path.is_dir()), reverse=True):
            if not any(folder.iterdir()):
                folder.rmdir()
        return report
    finally:
        shutil.rmtree(building, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(description="Turn a Claude export into readable Markdown.")
    parser.add_argument("paths", nargs="+", type=Path, help="export ZIPs, folders or JSON files")
    parser.add_argument("--out", type=Path, required=True, help="a new folder, or the one from an earlier run")
    parser.add_argument("--since", default="", help="skip chats last updated before this date (YYYY-MM-DD); chats only")
    parser.add_argument("--attachment-limit", type=int, default=2000, help="characters kept per attachment")
    args = parser.parse_args()
    safe_output()
    for path in args.paths:
        if not path.exists():
            raise SystemExit(f"Not found: {path}")
    counts, problems, skipped, notes = convert(args.paths, args.out, args.since, args.attachment_limit)
    older = f", {counts['older']} older ones left out" if counts["older"] else ""
    print(f"{counts['conversation']} chats ({counts['empty']} empty ones skipped{older}), {counts['memory']} memory files, "
          f"{counts['project']} projects, {counts['artifact']} artifact files, {counts['other']} other items in {args.out}")
    for line in dict.fromkeys(notes):
        print(f"note: {line}")
    for line in skipped:
        print(f"left out {line}")
    for line in problems:
        print(f"could not read {line}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
