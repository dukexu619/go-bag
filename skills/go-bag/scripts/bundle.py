#!/usr/bin/env python3
"""Join a handover book into one Markdown file to upload to another assistant.

    python bundle.py handover/ --out handover-work.md --scope work

Leaves out raw/, selection.md, the self-check and copied skills. With --scope work, personal
project cards are left out too, together with every line that links to them.
Refuses to write if a secret is found. Standard library only.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_book import find_secrets, split_frontmatter  # noqa: E402

ORDER = {"active": 0, "paused": 1, "idea": 2, "done": 3}


def bundle(book, scope="all"):
    cards, hidden = [], []
    for path in sorted((book / "projects").glob("*.md")):
        meta, _ = split_frontmatter(path.read_text(encoding="utf-8"))
        # A card without a clear scope is treated as personal: safer to leave out.
        if scope == "work" and meta.get("scope") != "work":
            hidden.append(path.name)
        else:
            cards.append((ORDER.get(meta.get("status"), 9), path.name, path))
    files = [book / "START_HERE.md", book / "working-with-me.md", book / "voice.md", book / "pitfalls.md",
             book / "glossary.md"]
    files += [path for _, _, path in sorted(cards)]
    files += [book / "open-questions.md", book / "toolbox" / "INDEX.md"]

    parts = ["This file is a whole handover book in one piece. A link such as `projects/x.md` "
             "refers to the part marked `FILE: projects/x.md` below."]
    for path in files:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8").strip()
        if hidden:
            text = "\n".join(line for line in text.splitlines() if not any(name in line for name in hidden))
        rel = path.relative_to(book).as_posix()
        for number, kind in find_secrets(text):
            raise SystemExit(f"{rel}, line {number}: looks like a {kind}. Nothing was written.")
        parts.append(f"<!-- ===== FILE: {rel} ===== -->\n\n{text}")
    return "\n\n".join(parts) + "\n", hidden


def rough_tokens(text):
    """Rough size: about one token per Chinese character, one per four others."""
    wide = len(re.findall(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]", text))
    return wide + (len(text) - wide) // 4


def main():
    parser = argparse.ArgumentParser(description="Join a handover book into one file.")
    parser.add_argument("book", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--scope", choices=("all", "work"), default="all")
    args = parser.parse_args()
    if not (args.book / "START_HERE.md").is_file():
        raise SystemExit(f"{args.book} has no START_HERE.md")
    text, hidden = bundle(args.book, args.scope)
    args.out.write_text(text, encoding="utf-8")
    print(f"{args.out}: {len(text):,} characters, roughly {rough_tokens(text):,} tokens")
    if hidden:
        print(f"left out {len(hidden)} personal cards")
        print("Mentions of them in other text are not detected; read the file once before sharing it.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
