# Sources

Checked in December 2026. Product details change; if the screen shows something else, trust the screen and https://support.claude.com.

## What each source gives

| Source | Good for | Misses |
|---|---|---|
| Memory | Stated preferences, project decisions with dates | Whatever was never saved |
| Past-chat search | Reasons, outcomes, recent changes | Old or badly titled chats, and chats inside projects |
| Project files and instructions | Plans, status notes | Unwritten agreements |
| The user's own skills | How recurring work should be done | Whether they still use them |
| Scheduled tasks | Routines to rebuild elsewhere | Past results |
| Claude Code: `CLAUDE.md`, `~/.claude/` | Rules per repository | Chats in the app |
| Official export | The full record, and the only source once access is gone | See below |

A project often appears twice: an old copy in the global memory and a newer one in the project's own. Compare update times before writing its card. Search from outside a project does not reach the chats inside it, so read that project's memory.

## Reading order

1. Project names, dates and first lines, for the list the user picks from. From an export, start with `work/projects.md`, then scan `work/index.md` for projects that only ever lived in chats.
2. Global profile and preferences.
3. Preference, feedback and working-style notes from every project, picked or not.
4. For each picked project, the newest note; older ones only to explain a change.
5. Chat search for what is still unclear: deadlines, outcomes, reasons.
6. Raw chats last.

## The official export

In the web or desktop app: Settings › Privacy › Export data. An emailed link follows; it expires after 24 hours and may work only once. Large accounts get several ZIP files. Team and Enterprise members can export only if an owner allows it.

- **Export before a paid plan ends.** Paid exports include things that free ones leave out, such as scheduled tasks.
- **Memory:** the help pages do not mention it. Exports that people took apart in 2026 contain a `memories` file. Check the user's own ZIP.
- **Not included:** original uploads; Word, Excel, PowerPoint and PDF files Claude made; the content of artifacts (links only). Some project types, Cowork tasks and Claude Code sessions may be missing. Put these on the download list in `toolbox/INDEX.md`.

`scripts/read_export.py` follows the branch of a chat that ends in its newest message and says how many messages it left out. It skips `login_history.json` and `users.json`, which hold sign-in and account data. The `work/` folder it writes is as private as the export itself; tell the user to delete it when the book is done.

## When Claude is already gone

Any assistant that can read files and run Python can follow `SKILL.md` from the export alone. Memory tools and chat search are missing then, so work from `signals.md` and `index.md`, and expect more open questions.
