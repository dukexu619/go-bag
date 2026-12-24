# Updating a book

Change what changed and leave the rest, so that corrections the user made by hand survive. If the book is under version control, commit the old state first; if not, keep a copy.

## 1. List what is new

| Part of the book | New means changed on or after |
|---|---|
| A project card | the `as_of` of that card |
| Everything else | the `as_of` in `START_HERE.md` |

Go by the update times of memory files, chats, project files, documents, the user's skills and scheduled tasks. For an export, run `read_export.py` with `--since` and the oldest `as_of` of any card. It filters chats only; memory, projects and tasks are always written out in full, so compare their dates yourself. The day itself counts: work goes on after a book is finished, and the hour is not recorded.

## 2. Check every project in the book

Go through all the `yes` rows of `selection.md`, also those that are `paused`, `done` or `idea`. Search recent chats for each by name, and compare what you find with the card.

| You find | Change |
|---|---|
| Progress: a result, a submission, an answer from a journal | Where it stands, `next`, and `status` if it moved |
| A decision that was reversed | The decision, with what it was before and why |
| A new deadline, or one that has passed | The card and the deadlines in `START_HERE.md` |
| Work on a project that was `paused`, `done` or `idea` | `status` |
| A finished project | `status: done`, and a shorter card |
| Nothing new | Nothing. Leave `as_of` alone |

A list or draft an assistant made is not progress by the user. Record that it exists, not that they decided on it.

Then look for projects missing from `selection.md` and ask the user about those only. Projects marked `no` stay out until the user says otherwise.

## 3. Check the rules and habits

They change too, and no project card shows it. Look in the global preferences, in the preference, feedback and working-style notes of every project, picked or not, and in recent chats for corrections such as "from now on" or "don't do that again". Compare with `working-with-me.md`, `voice.md`, `pitfalls.md` and the rules in `START_HERE.md`.

| You find | Change |
|---|---|
| A new standing rule | Add it, with date and scope |
| A rule that replaces an older one | Edit the old line; two versions must not stand side by side |
| A wish that holds for one project | Put it in that project's card |
| A wish about one single thing, such as "make this table landscape" | Nothing |
| A rule nobody mentioned lately | Nothing. Silence does not end a rule |

Copy the user's skills again if they changed, and compare the scheduled tasks with `toolbox/INDEX.md`.

## 4. Bring the rest in line

- Look for an answer to every entry in `open-questions.md`. Write the answer into the book and remove the entry. Remove what the cards say about it too. Numbers shift when you do, so cards should name a question, never number it.
- Add new names to `glossary.md`.
- Update the project table in `START_HERE.md`, and any exam answer that is no longer true.
- Read the changed parts against [patterns.md](patterns.md).

## 5. Check and report

Set `as_of` in each changed card to its newest fact. In `START_HERE.md`, set `written` to today. Set `as_of` there to today only if you could read every source; otherwise keep the old date, so that the next update looks again, and say in the note which part is newer.

Run `python scripts/check_book.py handover/`, and make a new copy with `scripts/bundle.py` if the user keeps one. It lists only the lines the user has not approved before; show them all of those.

Tell the user, short enough to read on a phone: what changed, which rules changed, which projects had nothing new, and what you could not reach.

**Done when** every project in the book is reported as changed, unchanged or not reached, the rules were compared, and the script reports 0 errors.

## Nobody there to ask

In a scheduled run, add new projects as `undecided`, put doubts in `open-questions.md`, and leave both for the user.
