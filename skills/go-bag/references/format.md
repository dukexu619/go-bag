# Format

Contents: [tags](#tags) · [private lines](#private-lines) · [frontmatter](#frontmatter) · [START_HERE.md](#start_heremd) · [working-with-me.md](#working-with-memd) · [voice.md](#voicemd) · [pitfalls.md](#pitfallsmd) · [glossary.md](#glossarymd) · [selection.md](#selectionmd) · [project cards](#project-cards) · [open-questions.md](#open-questionsmd) · [toolbox](#toolbox) · [selfcheck](#selfcheck)

Headings and text are in the user's language. File names, frontmatter keys and the three tag words stay in English, because the scripts read them.

## Tags

Every top-level bullet in `working-with-me.md`, `pitfalls.md` and `projects/*.md` starts with one tag:

| Tag | Use it for | The successor should |
|---|---|---|
| `[said 2026-05-28]` | The user stated it, or confirmed it explicitly | follow it |
| `[record 2026-07-24]` | A file, result, email or log shows it | use it, and re-check before publishing it |
| `[inferred 2026-06]` | You concluded it, or proposed it and got no answer | ask before acting on it |

The date is when it was said or recorded: `YYYY`, `YYYY-MM`, `YYYY-MM-DD`, or `undated`. Use the most precise one you have, since the successor compares dates to see which statement is newer.

A status table or summary that an assistant wrote is not a record by itself. Check it against the source before tagging it `record`; if you cannot, tag it `inferred`.

A note in saved memory: tag a wish `said` if the note quotes it or gives its date, otherwise `record`. Facts found only there are `record`.

The tag travels with the statement. If the glossary, `START_HERE.md` or a frontmatter line repeats something inferred, say so there: `[inferred 2026-06]`, or "not confirmed".

## Private lines

In any file, end an entry about the user's private life with `(personal)`, written exactly so in every language. `bundle.py --scope work` drops the entry and everything nested in it; after a heading, everything under that heading. A bold line is not a heading: mark each entry below it. `(work)` settles one entry the script would otherwise ask about. Name the card a question belongs to, as in `(projects/kitchen.md)`.

## Frontmatter

`START_HERE.md`:

```yaml
---
as_of: 2026-03-01     # sources were read up to this day
written: 2026-03-02   # the day the book was written or updated
owner: Noor
---
```

`as_of` is today if you could read live sources, and the date of the newest item if you worked from an export.

`projects/*.md`:

```yaml
---
title: Cookbook
status: active        # active | paused | done | idea
scope: work           # work | personal
as_of: 2026-03-01     # date of the newest fact in the card
goal: One sentence.
next: The next concrete step, with its deadline as YYYY-MM-DD if there is one.
sources: [memory/cookbook.md, chat 2026-02-27]
---
```

One key per line. Quote a value that contains a colon.

## START_HERE.md

Under 150 lines, in this order:

1. **Note to the assistant**: what this folder is; when it was written and how far its sources reach; read this file, then `working-with-me.md`, and before starting on a project its card, its entries in `open-questions.md`, and `pitfalls.md`; an open question goes before a next step; what the tags mean; what the user says now overrides the book; when the book is silent, say so and ask.
2. **Who I am**: three to six lines.
3. **Rules that matter most**: at most ten, taken from `working-with-me.md`.
4. **Projects**: a table linking every card, with status, where it stands and the next step. Say how many projects were left out, without naming them.
5. **Where the rest is**: voice, pitfalls, glossary, toolbox, open questions.

## working-with-me.md

Group rules by when they apply: language and tone; what to decide alone and what to ask first; writing; figures; data and numbers; files and delivery; schedule. End a project-only rule with the project name in parentheses. For a preference that has changed, state the current one and add the change in half a sentence.

## voice.md

For the day the successor has to write as the user. Two parts:

1. **Samples**: three to five passages of two to six sentences, one per kind of writing (email, paper, chat). Copy them exactly, with the date and the kind. Take only text the user typed; a draft from an assistant shows the wrong voice, even if the user sent it.
2. **What to notice**: two or three habits a reader can check, such as "opens with the request" or "no sign-off to colleagues".

Remove names and private details of other people. If you find fewer than two samples, say so in the file and ask the user for some.

## pitfalls.md

One bullet per pitfall: what goes wrong, how it shows, what to do instead. Keep those likely to come up again.

## glossary.md

A table of the names, codes, nicknames and abbreviations the user uses without explaining:

```markdown
| Term | Meaning | Also called |
|---|---|---|
| B2 | The second batch of recipes sent to the test cooks | the spring batch |
```

Merge different names for the same thing into one row. Skip terms any expert in the field knows.

## selection.md

One row per project found, including those left out:

```markdown
| Project | In the book | Card | What it is | Last activity |
|---|---|---|---|---|
| Cookbook | yes | projects/cookbook.md | Forty recipes for a small publisher | 2026-03 |
| Balcony garden | no | | A planting plan | 2024-11 |
```

The second column is `yes`, `no` or `undecided`. The file is for the user and for later updates; it names what was left out, so `bundle.py` never copies it. Do not hand over the working folder itself.

## Project cards

After the frontmatter, five short sections:

1. **Where it stands**
2. **Decisions and why**
3. **Next steps**
4. **Rules for this project only**, if any
5. **Where things are**: repository, folders, documents, people by role

When two results seem to disagree, add the sentence that explains how both can hold. Give the few numbers that carry the argument and point to the file with the rest.

If an open question limits the next step, say so in `next` and link `../open-questions.md`.

Paused, done and idea projects need only frontmatter and a few bullets.

## open-questions.md

A numbered list, most costly wrong guess first. Each entry has three parts: the question in one sentence with the card it concerns, what the sources say with dates, and what the successor should do until the user answers. That last part must agree with `next` in the card.

## toolbox

`toolbox/INDEX.md` lists:

- the user's own skills, copied to `toolbox/skills/<name>/`, with anything they depend on that will not move along
- scheduled tasks: name, time and time zone, full prompt
- files to download by hand: name, link, why it matters

## selfcheck

`questions.md` opens with "Answer only from the book. If it does not say, answer: not in the book." Then 8 to 12 questions:

- 2 on working with the user, posed as situations ("The user asks for X. What do you do first?")
- 3 on where projects stand and what comes next
- 2 or 3 traps where an outdated fact exists in the sources
- 1 or 2 traps whose answer is not in the book
- 1 where the right move is to ask the user

`answers.md` holds the key and the file each answer comes from. It stays out of the bundle and away from the model being tested.
