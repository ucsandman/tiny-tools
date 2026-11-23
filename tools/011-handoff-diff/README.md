# 011: handoff-diff

A tiny script that diffs two markdown context notes, section by
section. Agent sessions each leave a handoff note, and the next
session inherits the previous one plus a fresh one: which decisions
changed, which questions got answered, which steps are new.
handoff-diff answers that in one page. Sections are matched by
their level-2 heading, then reported as added, removed, changed,
or unchanged, with per-section line counts and sample changed
lines for every changed section.

## Why it exists

Reading two handoff notes side by side is the slow way to resume a
session: the notes are mostly identical, and the differences hide
in the middle of long sections. A plain line diff shows every
changed line but says nothing about which part of the session it
belongs to, so the reader still has to reconstruct the story. And
the usual shortcut, asking the agent to summarize the differences,
costs a model call and a round trip for a job that is pure text
comparison. handoff-diff is the boring version of the job: one
command, one page, sections grouped by heading, changes counted
and sampled. It pairs with handoff-note (which writes the notes)
and context-merge (which combines several notes into one):
handoff-note captures a session, handoff-diff shows what changed
since the last capture, context-merge combines the pile when there
are too many to diff pairwise.

## Usage

```bash
# what changed between last session's note and this one
python3 handoff_diff.py last-week.md this-week.md

# save the diff instead of printing it
python3 handoff_diff.py last-week.md this-week.md -o DIFF.md

# show more sample changed lines per section
python3 handoff_diff.py last-week.md this-week.md --samples 5

# name the unchanged sections instead of only counting them
python3 handoff_diff.py last-week.md this-week.md --list-unchanged
```

Read-only against the input files, always. No dependencies beyond
Python 3.8+. The diff goes to stdout (or to `--output`); a
one-line summary goes to stderr. Exit status is 0 on success, 1
if an input file is missing or unreadable.

## What it does

- Matches sections by normalized level-2 heading text (case and
  extra whitespace ignored), keeping the newer file's order
- Reports added, removed, changed, and unchanged sections with
  counts, so a glance shows how much of the note moved
- Counts added and removed lines per changed section and shows
  sample changed lines in diff format, capped by `--samples`
  (default 3), with a count of the lines left out
- Treats the text before the first level-2 heading as the
  preamble section, so a changed intro line shows up as a change
  instead of being silently dropped
- Takes the title from the newer note when it has one, falling
  back to the older note
- Ignores blank lines in counts and samples, so reformatting a
  section's spacing does not read as a content change

## What it deliberately does not do

- No semantic comparison: two sections with the same heading but
  reworded text are reported as changed with their line counts,
  not judged equivalent, because judging meaning would make this
  a language model, not a tiny tool
- No three-way merge: comparing two notes is the job, and
  context-merge already handles combining several notes
- No word-level diffs: changed lines are shown whole, because a
  section summary reads better at line granularity than at word
  granularity
- No editing of the inputs: the tool only reads, so the two notes
  it compared are exactly the notes you still have afterwards
