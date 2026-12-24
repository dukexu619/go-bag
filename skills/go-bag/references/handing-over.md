# Handing over

The working folder stays with the user. `selection.md` names the projects they left out, `selfcheck/answers.md` holds the key to the exam, and `raw/` holds everything. What goes to another assistant is a copy.

## 1. Make the copy

```bash
python scripts/bundle.py handover/ --out handover-work.md --scope work
```

| Option | Use it when |
|---|---|
| `--scope work` | The copy goes to a work account, or anywhere the user's private life should not |
| `--scope all` | It goes to the user's own account, private projects included |
| `--folder` | The new assistant reads folders, as coding agents do. `--out` is then a new folder |

Only cards marked `yes` in `selection.md` are copied, and with `--scope work` only those with `scope: work`. Without a usable `selection.md` the script stops.

## 2. Settle the lines the script lists

It drops what is marked private or belongs to a personal card. If other lines might be private, it lists them, writes nothing and exits with code 1. That is a question for the user, not an error to work around.

1. Read the list. End every private entry with `(personal)` in the book, and run the script again.
2. Show the user what is left as the script prints it: "LOOK HERE FIRST", the numbered lines, then the titles and links. If it is too long for the chat, save it as a file for them. Do not summarize it. Ask one question: which of these numbers or titles are private?
3. Mark those `(personal)`, and run the script with the `--reviewed` code from that list. The code approves the lines in it and no others. If a line is new or changed, the script lists only that, with a new code.

What the user approved is kept in the book as `.bundle-reviewed`, without any text, so the next update asks about new lines only. Delete the file to see every line again, for example when the copy goes to somebody else.

If nobody is there to answer, stop here and leave the list for them.

## 3. Read the copy

No script can recognize all private text. Lines in a work card, lines that name one, and lines nested under an open question that names one are copied without being listed, unless they are marked, name a private project or may hold a password. A nickname for a private project or another form of its name ("divorced" for a project called Divorce) goes unnoticed.

So read the whole copy yourself, mark what is private and make it again. Then ask the user to read it before they share it.

## 4. Give the user

- The copy, and where the book itself is. If they cannot open that folder, as in a web chat, give them the whole book as a ZIP and ask for it back at the next update.
- What to do with it: add the file to a new chat or project in the other assistant, and send this first:

  > Read this handover book, starting with START_HERE.md. Then tell me who I am, what is in progress, and what you must ask me before acting.

- The open questions, and what the book does not cover.
- A reminder to delete `work/` and any copies they no longer need.
