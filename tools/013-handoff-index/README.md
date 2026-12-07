# 013: handoff-index

A tiny script that builds an index of a folder of markdown handoff
notes. After a few weeks of agent sessions you have a pile of
notes: session notes, context notes, handoff notes, each named
something hopeful like `SESSION.md` or `notes-2026-11-28.md`.
Resuming work starts with finding the right one, and the only way
to do that is to open each file and skim it. handoff-index reads
every markdown file in a directory and builds one page: a table
with each note's title, date, word count, token estimate, and
section headings, sorted newest first, followed by a per-note
section list. One page tells you which note to open.

## Why it exists

Handoff notes compound. The first one is easy to find because
there is only one. By the twelfth, the folder is a haystack and
the note you need is the one whose filename tells you nothing.
The usual fix is a manual index file that someone updates when
they remember to, which means it is always out of date. The
boring version is a script: it reads the folder as it is right
now, so the index is never stale, and it costs nothing to
regenerate. It pairs with handoff-note (which writes the notes),
handoff-diff (which shows what changed between two notes), and
handoff-check (which shows whether a note is still true):
handoff-note captures sessions, handoff-index tells you which
capture to reach for.

## Usage

```bash
# index the notes in the current directory
python3 handoff_index.py

# index a notes folder
python3 handoff_index.py ~/notes/

# include notes in subdirectories
python3 handoff_index.py ~/notes/ --recursive

# only index session notes, sorted by name
python3 handoff_index.py ~/notes/ --pattern 'SESSION-*.md' --sort name

# save the index instead of printing it
python3 handoff_index.py ~/notes/ -o ~/notes/INDEX.md
```

Read-only against the notes, always. No dependencies beyond
Python 3.8+. The index goes to stdout (or to `--output`); a
one-line summary goes to stderr. Exit status is 0 on success,
2 if the directory is missing or unreadable or no notes are
found.

## What it does

- Takes each note's title from its first `#` heading, falling
  back to the filename when a note has no top-level heading
- Takes each note's date from the first YYYY-MM-DD date in the
  note, and sorts dated notes newest first with undated notes
  last, by name
- Lists every `##` section heading per note, so the table
  shows what each note covers without opening it
- Reports word count and a token estimate (characters divided
  by four) per note, plus a total, so the index also answers
  "how much context am I carrying"
- Links each title to its file with a relative path, so the
  index works as a clickable table of contents when opened in
  any markdown viewer

## What it deliberately does not do

- No content search: the index tells you which note to open,
  it does not tell you which note contains a given sentence,
  because a search tool is a different job with a different
  interface
- No date guessing from file modification times: a note with
  no date in its text is listed as undated, because a file
  touched by a backup or a sync is not evidence of when the
  session happened
- No deduplication or merging: two notes about the same
  session are both listed, because deciding which one is the
  real record is a judgement call, and that job already
  belongs to context-merge
- No rewriting of the notes: it only reads, so the folder it
  indexed is exactly the folder you still have afterwards
