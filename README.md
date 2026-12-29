# Go Bag

**Pack your AI context, take it anywhere.**

An agent skill for people who want to be able to switch. It turns what your AI assistant knows about you and your projects into a folder of plain Markdown, written for the next assistant to continue from. Stay where you are if you like; the bag is packed either way.

It follows the open [Agent Skills](https://agentskills.io) format, so it installs into Claude, Codex and other agents. Packing has been tested in Claude only so far.

**DeClaude? Pack first.** Leaving, staying or undecided, your context should be yours to move.

![An open canvas backpack on a station bench, neatly packed with projects, memory, habits and skills. A tag on it says Ready, with October, November and December ticked off. Behind it, four trains named Gemini, Claude, ChatGPT and DeepSeek are waiting. Text: Always packed. Always ready.](assets/go-bag.webp)

<sub>Product names belong to their owners. This project is not affiliated with them.</sub>

**1. Install.**

```bash
npx skills add dukexu619/go-bag -g
```

In the Claude app, or as a Claude Code plugin: [other ways to install](#installation).

**2. Pack.** Run `/go-bag` in Claude Code or `$go-bag` in Codex. In a chat app, say `Pack my go bag.` You choose the projects and answer a few questions.

**3. Move in, whenever you like.** Give the finished file to another assistant. [How](#moving-in)

[中文](README.zh-CN.md) · [Sample book](examples/sample-handover/START_HERE.md) · [Other ways to install](#installation) · [Why not the official export?](#why-not-just-use-the-official-export) · [What has been tested](#what-has-been-tested)

> [!IMPORTANT]
> Leaving soon? Before your plan or account ends, make both official exports in the web or desktop app: **memory** (Settings › Your Claude › Export memory) and **data** (Settings › Privacy › Export data). The data link expires after 24 hours. If only a small `manifest.json` arrives, open it: it holds the real links.

## Usage

Start with the command, then say what you want, for example `/go-bag update my handover book`.

| Where | Command |
|---|---|
| Claude Code | `/go-bag` |
| Claude Code, installed as a plugin | `/go-bag:go-bag` |
| Codex | `$go-bag` |
| Chat apps | none; the sentences below are enough |

| What you want | What to say |
|---|---|
| A handover book | `Pack my go bag.` |
| Only the list of projects, to choose from | `List my projects for a handover book. Don't write anything yet.` |
| The monthly update | `Update my handover book.` |
| A copy for another assistant | `Bundle my handover book, work projects only.` |
| A test of the result | `Give my handover book its exam.` |

In Codex, do use the command. Its command line shows the model only the names of skills by default, so a sentence without the name may not start this one.

**To try it without your own data**, get the made-up export first: `git clone https://github.com/dukexu619/go-bag`. Then open your agent in that folder and say `Write a handover book from examples/made-up-export.`

## Moving in

1. Ask for a copy: `Bundle my handover book, work projects only.` The script leaves out what is marked private and shows you the lines it cannot tie to a work project. Nothing is written until you have decided on those; the next time you see only new or changed ones. It cannot recognize everything private, so read the copy yourself before you share it.
2. In the new assistant, start a chat or project and add `handover-work.md`.
3. Send this first:

```text
Read this handover book, starting with START_HERE.md. Then tell me who I am, what is in progress, and what you must ask me before acting.
```

Correct what is wrong before you give it work. Hand over the copy, never the working folder: that one also names the projects you left out.

## Why not just use the official export?

Often you can. If saved memory is all you want to move, Claude's own memory export is free, takes a minute and gives you Markdown. Go Bag takes longer, uses your plan's allowance and asks you questions. It is for people with several projects whose history sits in chats.

| | What you get |
|---|---|
| **Claude's memory export** | Your saved memory as Markdown files. No chats |
| **Claude's data export** | Your chats as they were, changes of mind included. Uploaded files are left out, and artifacts are listed as links |
| **Importing elsewhere** | ChatGPT's desktop app imports from Claude Code, Cowork and Cursor. Gemini takes pasted memory and a ZIP of chats, but not in the EEA, Switzerland or the UK, nor with a work or school account |
| **Go Bag** | One card per project: where it stands, what was decided and why, what comes next. Each statement has a source and a date, contradictions are settled or put to you, and there is an exam to test the result |

The first three rows follow the vendors' help pages as of 2026-12-24. They go together: when you have an export, Go Bag works from it. Nobody has compared the results side by side yet.

## What it fixes

![On the left, four chat messages from an export. On the right, the two statements the book makes of them: 40 recipes, with the reason it was 48 before, tagged as said by the user; and a sourdough chapter, tagged as inferred because the assistant suggested it and the user never agreed.](assets/before-after.svg)

A summary written by a model goes wrong in predictable ways. These are the [eight patterns](skills/go-bag/references/patterns.md) the skill looks for:

| # | Pattern | Before | After |
|---|---|---|---|
| 1 | **The suggestion that became a decision** | Add a chapter on sourdough. | A sourdough chapter might fit. Suggested, not agreed. |
| 2 | **The smoothed-over change** | The number of recipes was refined. | 40 recipes. It was 48 until Noor cut those that need a deep fryer. |
| 3 | **The rule without its scope** | Noor wants no stories. | No stories inside the recipe steps; they go in the introduction. |
| 4 | **The paraphrase that changed the strength** | Noor prefers grams. | "Grams only. Never cups." |
| 5 | **Praise in place of a rule** | Noor is careful and values precision. | Tell Noor who tested a recipe before changing a quantity. |
| 6 | **The decision without a reason** | The lentil soup is out. | The lentil soup is out: it failed with two of the three test cooks. |
| 7 | **Time words that expire** | The publisher will answer soon. | The publisher answers by June 2026. |
| 8 | **The name nobody explained** | Send B2 to the Thursday people. | Send the second batch of recipes (B2) to the test cooks. |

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
├── toolbox/             your own skills, scheduled tasks, files to save
├── selfcheck/           the exam
└── raw/                 optional: the export itself
```

It is all plain Markdown, with no product needed to open it.

## How it works

1. **You pick the projects.** The skill lists everything it finds, with a suggestion for each. "As you suggest" or "all but 4 and 7" is enough.
2. **Every statement gets a source and a date.** The new assistant follows `[said]`, may use `[record]`, and asks you about `[inferred]`.
3. **Contradictions are settled or put to you.** The newer statement wins when both have a date. Otherwise it goes on your list of open questions.
4. **The book takes an exam.** A model that has not seen your data answers questions from the book alone. Some ask about outdated facts, some about things the book does not say. If it gets one wrong, the book is changed.
5. **Updates touch only what changed.** Once a month, say, the skill checks every project in the book for progress and compares your rules and habits with the book. Lines you corrected by hand stay. You get a short list of what changed.

## Installation

### Claude app

Skills need code execution switched on (Settings › Capabilities).

1. Download [this repository as a ZIP](https://github.com/dukexu619/go-bag/archive/refs/heads/main.zip) and unpack it.
2. Zip the folder `skills/go-bag` inside it.
3. In the app: Plugins › Add › Upload plugin. If you see Customize instead: Customize › Skills › + › Create skill › Upload a skill.

### Claude Code

```text
/plugin marketplace add dukexu619/go-bag
/plugin install go-bag@go-bag
```

### Other agents

```bash
npx skills add dukexu619/go-bag -g
```

This needs Node.js 22.20 or newer and asks which agents to install for. Without `-g` it installs into the current folder only. You can also copy `skills/go-bag` into your agent's skill folder. There, the skill packs what that agent can read. The export reader understands Claude's exports only; [sources](skills/go-bag/references/sources.md#leaving-another-assistant) says how to export from ChatGPT and Gemini.

### Without Claude

If you can still sign in, make both exports. Then, with Python 3.9 or newer (`python3` on many Macs):

```bash
git clone https://github.com/dukexu619/go-bag
cd go-bag
python skills/go-bag/scripts/read_export.py data.zip memory.zip --out work/
```

Give `work/` and `skills/go-bag/` to an assistant that can read files and run Python, and ask it to follow `SKILL.md`. Delete `work/` afterwards; it is as private as the export.

## What has been tested

<!-- EXAM RESULTS: one row per run. Add a row only with model, date and version; keep README.zh-CN.md in step. -->

| Date | Version | Book written by | Exam taken by | Result |
|---|---|---|---|---|
| 2026-12-24 | 0.4.0 | Claude Opus 5.6, from the made-up export | Claude Haiku 5.5 | 16 of 16 |
| 2026-12-24 | 0.5.0 | Claude Opus 5.6, from the made-up export | GPT (gpt-6-luna, in Codex) | 16 of 16 |
| 2026-12-24 | 0.5.0 | the same book | Gemini (gemini-4-neon, in Antigravity) | 16 of 16 |

- **What the 0.5.0 exams show:** both models could read an invented user's book correctly. They do not show that a model will work as well as your old assistant did. Each model took the exam once, with only the handover folder and the questions, and not in the ChatGPT or Gemini app. The writer of the book had not seen the questions; Claude agents wrote them and graded the answers.
- **Writing and updating with 0.5.0, 2026-12-24:** Claude Sonnet 5.6 wrote and updated a book in fresh sessions that had no access to the answers. It met 11 of 12 [writing cases](tests/cases.md) and all 7 update cases, as judged by the Claude agent that prepared this version. No exam was part of that run.
- **The 0.4.0 run was not fully blind.** The author of the book had seen some of the test's answers. Its work-only copy also leaked a private project, which is why version 0.5.0 rebuilt that step.
- **One full run on a real account:** 19 projects picked out of 43. A small model answered all 12 exam questions, but it had a summary of that user's memory in its context, so this was a rehearsal.
- **One update** of that same book, on the day it was written. A monthly update has not been tried yet.
- **`read_export.py`** has been run on made-up exports only, both for the data export and for the memory ZIP. If yours looks different, see [CONTRIBUTING](CONTRIBUTING.md).
- **The work-only copy has limits.** Lines in a work project's card, lines that name such a project, and lines under an open question about one are copied without being shown to you, unless they are marked private, name a private project or may hold a password. A private remark there without any of these goes along. The secret scan knows common formats only. Read the copy yourself before you share it.
- **Installing** was checked for Claude Code, and with `npx skills` for Codex, Cursor and Gemini CLI. Only Claude has written or updated a book with the skill so far; GPT and Gemini have only read one.

## Reference

- [SKILL.md](skills/go-bag/SKILL.md), with [format](skills/go-bag/references/format.md), [sources](skills/go-bag/references/sources.md), [patterns](skills/go-bag/references/patterns.md), [handing over](skills/go-bag/references/handing-over.md) and [updating](skills/go-bag/references/updating.md)
- Scripts, for Python 3.9 or newer, with no dependencies and no network access:
  - [`read_export.py`](skills/go-bag/scripts/read_export.py) turns Claude's official exports into readable Markdown
  - [`check_book.py`](skills/go-bag/scripts/check_book.py) finds missing tags, stale projects, passed deadlines, expired time words and secrets
  - [`bundle.py`](skills/go-bag/scripts/bundle.py) makes the copy for another assistant, as one file or a folder
- [A made-up export](examples/made-up-export/README.md) and [the traps in it](tests/cases.md) (spoilers)
- [Design notes](docs/DESIGN.zh-CN.md), in Chinese
- [Changelog](CHANGELOG.md)

## Keep your book private

This repository is the tool. Your book holds your life and your unpublished work, so keep it in a private repository or a local folder, never in a fork of this one.

## Thanks

The layout and the writing owe a lot to [humanizer](https://github.com/blader/humanizer), [nature-skills](https://github.com/Yuan1z0825/nature-skills), [mattpocock/skills](https://github.com/mattpocock/skills), [superpowers](https://github.com/obra/superpowers) and [anthropics/skills](https://github.com/anthropics/skills).

[MIT](LICENSE). An independent project, not affiliated with Anthropic, OpenAI, Google or the DeClaude campaign.
