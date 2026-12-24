# Changelog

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
