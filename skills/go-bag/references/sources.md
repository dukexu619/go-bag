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
| Official export | The full record, and with the memory export the only source once access is gone | See below |

A project often appears twice: an old copy in the global memory and a newer one in the project's own. Compare update times before writing its card. Search from outside a project does not reach the chats inside it, so read that project's memory.

## Reading order

1. Project names, dates and first lines, for the list the user picks from. From an export, start with `work/projects.md`, then scan `work/index.md` for projects that only ever lived in chats.
2. Global profile and preferences.
3. Preference, feedback and working-style notes from every project, picked or not.
4. For each picked project, the newest note; older ones only to explain a change.
5. Chat search for what is still unclear: deadlines, outcomes, reasons.
6. Raw chats last.

## The official exports

There are two, and both work in the web and desktop apps, not on the phone. Checked against the help pages on 2026-12-24: [memory](https://support.claude.com/en/articles/12123587-import-and-export-your-memory-from-claude), [data](https://support.claude.com/en/articles/9450526-export-your-claude-data).

**Memory.** Settings › Your Claude › Export memory gives a ZIP of Markdown files at once. It is the quickest useful step for someone who is leaving today. The button is missing if memory is off or the organization blocks exports. Without the button, ask Claude: "Write out your memories of me verbatim, exactly as they appear in your memory."

**Data.** Settings › Privacy › Export data. An emailed link follows; it expires after 24 hours and may work only once.

- **Only a small `manifest.json`?** It holds the real links. Open it, and download each while signed in to the same account.
- **Several ZIP files?** Newer chats may come separately. Keep each ZIP, or unpack each into its own folder: files with the same name overwrite each other.
- **Export before a paid plan ends, and before closing the account.** Paid exports include Claude Duet chats and scheduled tasks. The export sent when an account closes may miss newer chats.
- **Team and Enterprise** members can export only if an owner allows it.
- **Not included:** uploaded files, and the content of artifacts, which are listed as links. The exception is an artifact made in a chat before 2026-09-16: its text is usually in that chat, and `read_export.py` saves it to `work/artifacts/`. Put the rest on the list in `toolbox/INDEX.md`.
- **Seen, not documented:** exports people took apart in 2026 also held a `memories` file. Cowork tasks and Claude Code sessions may be missing. Check the user's own ZIP.

`scripts/read_export.py` reads both exports; name every ZIP in one command. It follows the branch of a chat that ends in its newest message and says how many messages it left out. It skips `login_history.json` and `users.json`, which hold sign-in and account data. It has been run on made-up exports only, and for the memory ZIP nothing beyond "Markdown files" is documented, so compare its counts with what the user expects. The `work/` folder is as private as the export; the user should delete it when the book is done.

## Leaving another assistant

`read_export.py` does not read these, but an assistant that can open files can work from them. Checked on 2026-12-24.

- **ChatGPT:** Settings › Data controls › Export data. It can take 7 days to arrive, and the link then lasts 24 hours. Business, Enterprise and Healthcare workspaces have no export of their own. [Help page](https://help.openai.com/en/articles/7260999-exporting-your-chatgpt-history-and-data)
- **Gemini:** at takeout.google.com choose Deselect all, then My Activity, and under All activity data included only Gemini Apps. The box called Gemini covers Gems. The link lasts 7 days. [Help page](https://support.google.com/gemini/answer/16920332)

## When Claude is already gone

Any assistant that can read files and run Python can follow `SKILL.md` from the export alone. Memory tools and chat search are missing then, so work from `signals.md` and `index.md`, and expect more open questions.
