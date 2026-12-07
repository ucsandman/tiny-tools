# 012: handoff-check

A tiny script that checks whether a markdown handoff note is still
true. A handoff note is a snapshot: it names the files that matter,
the commits that landed, and the state the session ended in. A week
later the repo has moved, and resuming from a stale note means
chasing files that no longer exist or re-doing work that already
landed. handoff-check reads the note, pulls out every file path and
commit hash it mentions, and verifies each one against the repo:
does the file still exist, is it clean or modified, has it changed
since the note was written, does the commit exist. The answer is
one page: what is stale, what is still current, and what could not
be checked.

## Why it exists

Resuming a session starts with reading the last handoff note, and
the note is only useful if it is still true. The usual way to find
out is to notice mid-session that a file the note leans on was
renamed, or that a commit the note cites was rebased away. That
costs the exact time the note was supposed to save. The boring
version of the job is a script: it cannot judge whether the note's
advice is good, but it can tell you, before you start, which of
the note's facts have already expired. It pairs with handoff-note
(which writes the notes) and handoff-diff (which shows what
changed between two notes): handoff-note captures a session,
handoff-diff shows what changed since the last capture,
handoff-check shows whether the last capture is still safe to
trust.

## Usage

```bash
# check a note against the repo in the current directory
python3 handoff_check.py SESSION.md

# check against a different repo
python3 handoff_check.py SESSION.md --repo /path/to/repo

# the note has no date, or you want to check against a different one
python3 handoff_check.py SESSION.md --since 2026-11-20

# save the report instead of printing it
python3 handoff_check.py SESSION.md -o CHECK.md
```

Read-only against the note and the repo, always. No dependencies
beyond Python 3.8+ and git. The report goes to stdout (or to
`--output`); a one-line summary goes to stderr. Exit status is 0
if the note is fully current, 1 if anything is stale or could not
be checked, 2 if the note is missing or unreadable or the repo is
not a git repo.

## What it does

- Finds file paths mentioned in the note, in backticks or bare
  (`tools/001-handoff-note/README.md`, `handoff_check.py`), and
  resolves each one against the repo root, falling back to the
  note's own directory
- Finds commit hashes mentioned in the note (7 to 40 hex
  characters, mixed letters and digits) and checks each one with
  `git cat-file`, so a rebased-away commit shows up as missing
- Takes the note's date from `--since` when given, otherwise from
  the first YYYY-MM-DD date in the note, and flags any mentioned
  file whose newest commit is newer than that date
- Reports each mentioned file's working-tree state: clean,
  modified, staged, or untracked, so uncommitted work the note
  depends on is visible before you resume
- Groups the report into stale, untracked, still current, and
  could-not-check sections, with a reason on every stale line,
  so a glance shows how much of the note has expired

## What it deliberately does not do

- No judgement of the note's advice: a file can be current and
  the plan built on it can still be wrong, because judging a plan
  would make this a language model, not a tiny tool
- No branch or remote checks: the note may name a branch, but
  branch names are prose as often as they are facts, and guessing
  which words are branches would report false staleness
- No fixing of the note: it only reads, so the note it checked is
  exactly the note you still have afterwards, stale lines and all
- No date guessing beyond the first YYYY-MM-DD in the note: if the
  note carries no date, the changed-since check is skipped and the
  report says so, instead of inventing a date from the file's
  modification time
