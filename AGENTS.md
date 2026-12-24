# Guide for agents working on this repository

If someone wants a handover book or asks to pack their go bag, use the skill in `skills/go-bag/`. This file is about changing the skill.

## Files

- `skills/go-bag/SKILL.md`: the steps. Read on every run, so the tests cap it at 1,000 words.
- `skills/go-bag/references/`: templates, sources, patterns and the update routine, read when a step points to them.
- `skills/go-bag/scripts/`: Python 3.9, standard library only, no network.
- `examples/`: a made-up export and the book it leads to. Keep the two consistent.
- `tests/cases.md`: behavior a person has to check. The unit tests cover the scripts and the repository.

## Rules

- **No real data.** Everything in `examples/` and `tests/` is invented.
- **One version.** Keep it equal in `SKILL.md`, both files in `.claude-plugin/` and the top of `CHANGELOG.md`. The tests compare them.
- **No spoilers.** `examples/made-up-export` is also a test. Examples in the READMEs and in `skills/` come from another invented project, the cookbook.
- **Both READMEs.** A change in `README.md` goes into `README.zh-CN.md` too.
- **New rules earn their place.** Name the failure you saw. Prefer sharpening an existing line to adding one.
- **Works anywhere.** The reader of a book may be any vendor's model. Avoid steps that need one product, except in `sources.md`.

## Before a pull request

```bash
python -m unittest discover tests
python -m unittest tests/test_bundle.py   # one part; the four can run side by side
claude plugin validate .
```

Then run at least the cases in `tests/cases.md` that your change touches, and say which model you used.
