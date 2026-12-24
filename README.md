# Go Bag

**Pack your AI context, take it anywhere.**

![X-ray animation. A notebook, a binder, a watch, a wrench and a first-aid kit fly out of a laptop, a phone and a speaker into a see-through backpack. A scanner labels them memory, projects, habits, skills and lessons. The bag then moves on to another device, which gets to work.](assets/go-bag.webp)

A go bag is the bag you pack before you need it. This agent skill packs one for your AI work: it writes what your assistant knows about you and your projects into a handover book, so another model can take over.

```bash
npx skills add dukexu619/go-bag
```

No terminal? Send this to your agent:

```text
Please install the skill from https://github.com/dukexu619/go-bag
```

[中文](README.zh-CN.md) · [Sample book](examples/sample-handover/START_HERE.md) · [More ways to install](#installation) · [Evidence and limits](#evidence-and-limits)

## Usage

| What you want | What to say |
|---|---|
| A handover book | `Pack my go bag.` |
| Only the list of projects, to choose from | `List my projects for a handover book. Don't write anything yet.` |
| The monthly update | `Update my handover book.` |
| One file for ChatGPT or Gemini | `Bundle my handover book, work projects only.` |
| A test of the result | `Give my handover book its exam.` |
| To try it without your own data | `Write a handover book from examples/made-up-export.` |

You are asked for two things along the way: which projects to include, and the answers to questions your notes leave open.

> [!IMPORTANT]
> Export your data **before** a paid plan ends (Settings › Privacy › Export data). Free-plan exports leave things out, such as scheduled tasks.

## What it fixes

![On the left, four chat messages from an export. On the right, the two statements the book makes of them: 23 sites, with the reason it was 24 before, tagged as said by the user; and a map, tagged as inferred because the assistant suggested it and the user never agreed.](assets/before-after.svg)

The official export keeps everything you ever said, including what you have since changed your mind about. A quick summary has other problems. These are the [eight patterns](skills/go-bag/references/patterns.md) the skill looks for:

| # | Pattern | Before | After |
|---|---|---|---|
| 1 | **The suggestion that became a decision** | Add a map for reviewer 2. | A map might answer reviewer 2. Suggested, not agreed. |
| 2 | **The smoothed-over change** | The number of sites was refined. | 23 sites. It was 24 until site 7 was left out. |
| 3 | **The rule without its scope** | Lin wants caveats kept out of the results. | In papers, keep caveats in the limitations section. |
| 4 | **The paraphrase that changed the strength** | Lin prefers to avoid Python. | "No Python unless there is no other way." |
| 5 | **Praise in place of a rule** | Lin is careful and values accuracy. | Tell Lin where a new number comes from before changing it. |
| 6 | **The decision without a reason** | Site 7 is excluded. | Site 7 is left out: its logger was moved in 2021. |
| 7 | **Time words that expire** | The grant decision is expected soon. | The grant decision is expected in summer 2026. |
| 8 | **The name nobody explained** | Rerun M3 without S7. | Rerun the recovery model (M3) without site 7. |

## What you get

```
handover/
├── START_HERE.md        the new assistant reads this first
├── working-with-me.md   your rules, and what to ask before doing
├── voice.md             samples of your own writing
├── pitfalls.md          mistakes already paid for
├── glossary.md          your codes and nicknames, explained
├── projects/            one card each: status, decisions and why, next step
├── selection.md         what you picked and what you left out
├── open-questions.md    what only you can settle
├── toolbox/             your own skills, scheduled tasks, files to download
├── selfcheck/           the exam
└── raw/                 optional: the export itself
```

It is all plain Markdown, and any model that can read a file can use it.

## How it works

1. **You pick the projects.** The skill lists everything it finds, with a suggestion for each. "As you suggest" or "all but 4 and 7" is enough.
2. **Every statement gets a source and a date.** The new assistant follows `[said]`, may use `[record]`, and asks you about `[inferred]`.
3. **Contradictions are settled or put to you.** The newer statement wins when both have a date. Otherwise it goes on your list of open questions.
4. **The book takes an exam.** A model that has not seen your data answers questions from the book alone. Some ask about outdated facts, some about things the book does not say. If it gets one wrong, the book is changed.
5. **Updates touch only what changed.** Once a month, say, the skill checks every project in the book for progress and compares your rules and habits with the book. Lines you corrected by hand stay. You get a short list of what changed. It runs when you ask, or as a scheduled task.

## Installation

### Claude Code

```text
/plugin marketplace add dukexu619/go-bag
/plugin install go-bag@go-bag
```

### Claude app

Zip the folder `skills/go-bag` and upload it where you manage skills, if your plan and organization allow it.

### Other agents

`npx skills add dukexu619/go-bag` asks which agents to install for. You can also copy `skills/go-bag` into your agent's skill folder. There, the skill packs what that agent can read: its memory, your chats and your files. The export reader below understands Claude's export only.

### Without Claude

If you can still sign in, export your data, then run:

```bash
python skills/go-bag/scripts/read_export.py export.zip --out work/
```

Give `work/` and `skills/go-bag/` to any assistant that can read files and run Python, and ask it to follow `SKILL.md`. Delete `work/` afterwards; it is as private as the export.

## Evidence and limits

- One full run on a real account: 19 projects picked out of 43. A small model read the book and answered all 12 exam questions, including the traps. It had a summary of that user's memory in its context, so this counts as a rehearsal, not a blind test.
- One update of that same book, on the day it was written. It found four cards and one rule to change. A monthly update has not been tried yet.
- Nobody has yet given the exam to GPT or Gemini.
- `read_export.py` follows publicly described formats and has been run on made-up exports only. If yours looks different, see [CONTRIBUTING](CONTRIBUTING.md).
- The secret scan knows common keys, passwords and card numbers. Read the book yourself before you share it.

## Reference

- [SKILL.md](skills/go-bag/SKILL.md), with [format](skills/go-bag/references/format.md), [sources](skills/go-bag/references/sources.md), [patterns](skills/go-bag/references/patterns.md) and [updating](skills/go-bag/references/updating.md)
- Scripts, for Python 3.9 or newer, with no dependencies and no network access:
  - [`read_export.py`](skills/go-bag/scripts/read_export.py) turns an official export into readable Markdown
  - [`check_book.py`](skills/go-bag/scripts/check_book.py) finds missing tags, stale projects, passed deadlines, expired time words and secrets
  - [`bundle.py`](skills/go-bag/scripts/bundle.py) joins the book into one file
- [A made-up export](examples/made-up-export/README.md) and [the traps in it](tests/cases.md)
- [Design notes](docs/DESIGN.zh-CN.md), in Chinese
- [Changelog](CHANGELOG.md)

## Keep your book private

This repository is the tool. Your book holds your life and your unpublished work, so keep it in a private repository or a local folder, never in a fork of this one.

## Thanks

The layout and the writing owe a lot to [humanizer](https://github.com/blader/humanizer), [nature-skills](https://github.com/Yuan1z0825/nature-skills), [mattpocock/skills](https://github.com/mattpocock/skills), [superpowers](https://github.com/obra/superpowers) and [anthropics/skills](https://github.com/anthropics/skills).

[MIT](LICENSE). Not affiliated with Anthropic, OpenAI or Google.
