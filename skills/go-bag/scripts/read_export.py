#!/usr/bin/env python3
"""Turn an official Claude data export into readable Markdown.

    python read_export.py EXPORT.zip [MORE.zip | FOLDER ...] --out work/

Writes to --out:
    index.md         every chat, newest first
    projects.md      every project, newest first
    signals.md       sentences where the user seems to state a standing wish
    conversations/   one Markdown file per chat
    memory/          saved memory files
    projects/        project descriptions, instructions and documents
    other/           scheduled tasks and anything not recognised, as JSON

Standard library only. Archives are read in place, never unpacked, and account
and sign-in files are skipped.
"""

from __future__ import annotations

import argparse
import io
import json
import re
import sys
import zipfile
from pathlib import Path, PurePosixPath

SKIP = {"login_history.json", "users.json"}
ROOT_ID = "00000000-0000-4000-8000-000000000000"

# Phrases that often mark a standing wish. Candidates only: a person or a model
# still has to read them.
SIGNALS = re.compile(
    r"\b(always|never|don'?t|do not|please remember|from now on|next time|"
    r"in future|i prefer|i told you|stop \w+ing|make sure|ask me|tell me first|"
    r"check with me|not how i)\b"
    r"|记住|以后|下次|不要|别再|一定要|务必|我希望|我更喜欢|每次|默认|先.{0,6}(问|确认)",
    re.IGNORECASE,
)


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


def json_files(paths):
    """Yield (name, open_function) for every JSON file in ZIPs, folders or files."""
    for path in paths:
        if path.is_dir():
            for f in sorted(path.rglob("*.json")):
                yield f.relative_to(path).as_posix(), (lambda f=f: f.open("rb"))
            for z in sorted(path.rglob("*.zip")):
                yield from json_files([z])
        elif zipfile.is_zipfile(path):
            archive = zipfile.ZipFile(path)
            for name in sorted(archive.namelist()):
                if name.endswith(".json"):
                    yield name, (lambda a=archive, n=name: a.open(n))
        elif path.suffix == ".json":
            yield path.name, (lambda path=path: path.open("rb"))
        else:
            raise SystemExit(f"Not a ZIP, folder or JSON file: {path}")


def kind_of(name, item):
    parts = PurePosixPath(name).parts
    if parts[-1] == "manifest.json" or parts[-1].endswith(".files.json"):
        return "ignore"
    if isinstance(item, dict):
        if "chat_messages" in item:
            return "conversation"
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
    return text[:limit].rstrip("-") or "untitled"


def day(value):
    return value[:10] if isinstance(value, str) else ""


def first(d, *keys):
    for key in keys:
        value = d.get(key)
        if value:
            return value
    return ""


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    stem, n = path.stem, 2
    while path.exists():
        path = path.with_name(f"{stem}-{n}{path.suffix}")
        n += 1
    path.write_text(text, encoding="utf-8")
    return path


def active_branch(messages):
    """Return the branch ending in the newest message, and how many were left out.

    Edits and retries stay in the file as extra branches. If the parent links
    do not resolve, keep every message in file order.
    """
    by_id = {m.get("uuid"): m for m in messages if m.get("uuid")}
    if len(by_id) != len(messages) or not any(m.get("parent_message_uuid") for m in messages):
        return messages, 0
    newest = max(enumerate(messages), key=lambda p: (p[1].get("created_at") or "", p[0]))[1]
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


def message_text(message, attachment_limit):
    out = []
    blocks = message.get("content")
    if isinstance(blocks, list):
        for block in blocks:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "text" and block.get("text"):
                out.append(block["text"])
            elif block.get("type") == "tool_use" and block.get("name") == "artifacts":
                made = block.get("input") or {}
                out.append(f"*[artifact: {first(made, 'title', 'id') or 'untitled'}]*")
    if not out and message.get("text"):
        out.append(message["text"])
    named = set()
    for a in message.get("attachments") or []:
        name = first(a, "file_name") or "pasted text"
        named.add(name)
        body = a.get("extracted_content") or ""
        cut = " …(cut)" if len(body) > attachment_limit else ""
        quoted = body[:attachment_limit].replace("\n", "\n> ")
        out.append(f"*[attachment: {name}]*" + (f"\n> {quoted}{cut}" if body else ""))
    for f in message.get("files") or []:
        name = first(f, "file_name") or "file"
        if name not in named:
            out.append(f"*[file, not in the export: {name}]*")
    return "\n\n".join(out).strip()


def spoken_text(message):
    """What the user typed, without attachments."""
    blocks = message.get("content")
    if isinstance(blocks, list):
        texts = [b["text"] for b in blocks if isinstance(b, dict) and b.get("type") == "text" and b.get("text")]
        if texts:
            return "\n".join(texts)
    return message.get("text") or ""


def signal_sentences(text):
    for sentence in re.split(r"(?<=[.!?。！？；])\s*|\n+", text):
        sentence = sentence.strip()
        if 6 <= len(sentence) <= 300 and SIGNALS.search(sentence):
            yield sentence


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
            parts = [slug(p) for p in PurePosixPath(name).with_suffix("").parts if p not in ("/", "..", ".")]
            updated = day(first(f, "updated_at", "updated", "created_at"))
            write(out.joinpath("memory", *(parts or ["memory"])).with_suffix(".md"),
                  f"<!-- {name} · updated {updated or 'unknown'} -->\n\n{body}\n")
            count += 1
    if not count:
        write(out / "other" / "memory.json", json.dumps(item, ensure_ascii=False, indent=2))
    return count


def write_project(item, out):
    name = first(item, "name", "title") or "untitled"
    folder = out / "projects" / slug(name)
    head = [f"# {name}", "", f"Updated: {day(first(item, 'updated_at', 'created_at')) or 'unknown'}", ""]
    if item.get("description"):
        head += ["## Description", "", str(item["description"]), ""]
    if item.get("prompt_template"):
        head += ["## Instructions", "", str(item["prompt_template"]), ""]
    write(folder / "project.md", "\n".join(head))
    for doc in item.get("docs") or []:
        if isinstance(doc, dict) and doc.get("content"):
            title = str(first(doc, "filename", "file_name", "title") or "document")
            write(folder / "docs" / (slug(PurePosixPath(title).stem) + ".md"), str(doc["content"]) + "\n")
    about = " ".join(str(item.get("description") or "").split())[:120]
    return day(first(item, "updated_at", "created_at")), str(name).replace("|", "/"), about.replace("|", "/")


def convert(paths, out, since="", attachment_limit=2000):
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"{out} is not empty; choose a new folder.")
    out.mkdir(parents=True, exist_ok=True)
    rows, signals, projects = [], [], []
    counts = {"conversation": 0, "memory": 0, "project": 0, "other": 0, "empty": 0}
    problems = []
    for name, open_file in json_files(paths):
        if PurePosixPath(name).name in SKIP:
            continue
        try:
            with open_file() as stream:
                for item in iter_array(stream):
                    kind = kind_of(name, item)
                    if kind == "conversation":
                        updated = day(first(item, "updated_at", "created_at"))
                        if since and updated and updated < since:
                            continue
                        messages, dropped = active_branch(item.get("chat_messages") or [])
                        title = first(item, "name") or "Untitled"
                        parts, wishes = [], []
                        for m in messages:
                            who = "User" if m.get("sender") == "human" else "Assistant"
                            body = message_text(m, attachment_limit)
                            if body:
                                parts.append(f"### {who} · {day(m.get('created_at'))}\n\n{body}")
                            if who == "User":
                                wishes += [(day(m.get("created_at")), s) for s in signal_sentences(spoken_text(m))]
                        if not parts:
                            counts["empty"] += 1
                            continue
                        note = f"\n{dropped} messages on other branches left out." if dropped else ""
                        path = write(
                            out / "conversations" / f"{updated or 'undated'}_{slug(title)}.md",
                            f"# {title}\n\nCreated {day(item.get('created_at'))}, updated {updated}.{note}\n\n"
                            + "\n\n".join(parts) + "\n",
                        )
                        rows.append((updated, title.replace("|", "/"), len(parts), path.name))
                        signals += [(d, s, path.name) for d, s in wishes]
                        counts["conversation"] += 1
                    elif kind == "memory":
                        counts["memory"] += write_memory(item, out)
                    elif kind == "project":
                        projects.append(write_project(item, out))
                        counts["project"] += 1
                    elif kind == "other":
                        label = first(item, "name", "title", "uuid") if isinstance(item, dict) else ""
                        base = slug(PurePosixPath(name).stem + ("-" + str(label) if label else ""), 80)
                        write(out / "other" / f"{base}.json", json.dumps(item, ensure_ascii=False, indent=2))
                        counts["other"] += 1
        except (ValueError, UnicodeDecodeError) as error:
            problems.append(f"{name}: {error}")

    rows.sort(reverse=True)
    index = ["# Chats, newest first", "", "| Updated | Title | Messages | File |", "|---|---|---|---|"]
    index += [f"| {d} | {t} | {n} | conversations/{f} |" for d, t, n, f in rows]
    (out / "index.md").write_text("\n".join(index) + "\n", encoding="utf-8")

    projects.sort(reverse=True)
    table = ["# Projects, newest first", "", "| Updated | Project | Description |", "|---|---|---|"]
    table += [f"| {d} | {n} | {a} |" for d, n, a in projects]
    (out / "projects.md").write_text("\n".join(table) + "\n", encoding="utf-8")

    signals.sort(reverse=True)
    lines = ["# Possible standing wishes, newest first", "",
             "Found by keyword. Read each in its chat before turning it into a rule.", ""]
    seen = set()
    for d, sentence, file in signals:
        if sentence not in seen:
            seen.add(sentence)
            lines.append(f"- {d} · {sentence} — conversations/{file}")
    (out / "signals.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return counts, problems


def main():
    parser = argparse.ArgumentParser(description="Turn a Claude data export into readable Markdown.")
    parser.add_argument("paths", nargs="+", type=Path, help="export ZIPs, folders or JSON files")
    parser.add_argument("--out", type=Path, required=True, help="new or empty folder")
    parser.add_argument("--since", default="", help="skip chats last updated before this date (YYYY-MM-DD)")
    parser.add_argument("--attachment-limit", type=int, default=2000, help="characters kept per attachment")
    args = parser.parse_args()
    for path in args.paths:
        if not path.exists():
            raise SystemExit(f"Not found: {path}")
    counts, problems = convert(args.paths, args.out, args.since, args.attachment_limit)
    print(f"{counts['conversation']} chats ({counts['empty']} empty ones skipped), "
          f"{counts['memory']} memory files, {counts['project']} projects, {counts['other']} other items → {args.out}")
    for problem in problems:
        print(f"could not read {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
