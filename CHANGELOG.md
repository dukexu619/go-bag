# Changelog

## 0.5.0

Two independent trials of 0.4.0 led to this version.

- **Private content stays out of the work-only copy.** `bundle.py` drops every entry marked `(personal)`, with everything nested in it or under that heading, and every entry outside the cards that belongs to a personal project. Entries it cannot tie to a work project, and doubtful ones anywhere, are listed, and nothing is written until the user has decided. It cannot recognize all private text, so it ends with a reminder to read the copy.
- **The list is shorter.** The lines are numbered under one question; titles and links stand on one line per file. What the user has approved is remembered, and only new or changed lines are shown again. Before, an open question about a private project went along, and leaving out `art.md` also removed `smart.md`.
- **Only what was picked is copied.** `bundle.py` stops if `selection.md` is missing or has no rows, and leaves out every card not marked `yes`.
- `bundle.py --folder` makes the same filtered copy as a folder. The working folder names the projects left out, so it should not be handed over.
- `read_export.py` skips an odd record and reports it, can be run again into the same folder, and no longer crashes on Western Windows consoles. An empty, manifest-only, ChatGPT or Gemini export ends with a reason and exit code 1.
- Artifact text in an export is kept, one file per version. The memory export, a ZIP of Markdown files, can be read too; this was not tested on a real one.
- The secret check accepts "kept in 1Password" and catches `password tidepool-4821`, in English and Chinese. It also knows more key formats, passwords in URLs, in tables and on the next line. Plain words after "password:" are a warning, not an error.
- `START_HERE.md` states how far the sources reach and when the book was written, and sends the reader to open questions and pitfalls. `check_book.py` reports an empty `START_HERE.md` or `selection.md`, accepts links to names with spaces, and warns when a card does not mention an open question about it.
- A tag now travels with its statement into the glossary and other files.
- The sample book says only what the made-up export contains, and tests compare the two. Examples in the README and the skill use another project, so they no longer give away the test.
- `sources.md` covers both official exports as documented in December 2026, and how to export from ChatGPT and Gemini.
- Smaller animations: 1.0 MB instead of 2.9 MB each.

**Updating a book from 0.4.0:** add `written:` to `START_HERE.md`, link `open-questions.md` and `pitfalls.md` there, and mark private lines `(personal)`.

## 0.4.0

- Updates now check the user's rules and habits too, not only the projects.
- Every project in the book is checked for progress, paused and finished ones included, and each is reported as changed, unchanged or not reached.
- What counts as new is judged per card, and the day of the last update counts. Before, a change made later on that same day was missed.
- `check_book.py` warns about "open-questions, item 4": the number is wrong as soon as an earlier question is answered.

## 0.3.0

- New name: Go Bag, 跑路包 in Chinese. The skill, the plugin and the repository are now `go-bag` (before: `handover-book`). What it writes is still called a handover book.

## 0.2.0

- The user picks the projects before anything is summarized; the choice is kept in `selection.md`.
- `patterns.md`: eight ways a handover goes wrong, each with a before and after.
- `voice.md`: samples of the user's own writing, so the successor can draft in their voice.
- `glossary.md`: the codes and nicknames the user never explains.
- "What to protect" now comes first in the skill.
- `check_book.py` finds time words that expire ("soon", "last week") and a status in `START_HERE.md` that differs from the card.
- A summary written by an assistant no longer counts as a `record` until it is checked.
- `read_export.py` lists projects, and catches "ask me first" and similar phrases.
- A made-up export to try the skill on, with a list of the traps in it.

## 0.1.0

- The skill, three scripts, a sample book and tests.
