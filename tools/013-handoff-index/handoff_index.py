#!/usr/bin/env python3
"""Build an index of a folder of markdown handoff notes.

Usage:
    python3 handoff_index.py [DIR]
    python3 handoff_index.py notes/ --recursive
    python3 handoff_index.py notes/ -o INDEX.md
    python3 handoff_index.py notes/ --sort name

Reads every *.md file in a directory (by default the current
directory, non-recursively) and builds a single markdown index:
one row per note with its title, date, size, and section headings.
Notes are sorted newest first by the first YYYY-MM-DD date found
in the note; notes with no date sort last, by name.

The index goes to stdout (or --output); a one-line summary goes
to stderr. Exit status is 0 on success, 2 if the directory is
missing or unreadable or no notes are found.
"""

import argparse
import os
import re
import sys

DATE_RE = re.compile(r"\b(20\d\d)-(0[1-9]|1[0-2])-([0-2]\d|3[01])\b")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$", re.MULTILINE)
WORD_RE = re.compile(r"\S+")


def read_note(path):
    """Return the text of a note, or None if it cannot be read."""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return None


def parse_note(path, text):
    """Pull the index fields out of one note's text."""
    title = None
    sections = []
    for match in HEADING_RE.finditer(text):
        level = len(match.group(1))
        heading = match.group(2).strip()
        if level == 1 and title is None:
            title = heading
        elif level == 2:
            sections.append(heading)
    if title is None:
        title = os.path.splitext(os.path.basename(path))[0]
    date_match = DATE_RE.search(text)
    date = date_match.group(0) if date_match else None
    words = len(WORD_RE.findall(text))
    tokens = len(text) // 4
    return {
        "path": path,
        "name": os.path.basename(path),
        "title": title,
        "date": date,
        "sections": sections,
        "words": words,
        "tokens": tokens,
    }


def collect_notes(directory, pattern, recursive):
    """Return parsed notes for every matching file, in walk order."""
    notes = []
    if recursive:
        for root, dirs, files in os.walk(directory):
            dirs.sort()
            for name in sorted(files):
                if name.endswith(".md") and match_pattern(name, pattern):
                    path = os.path.join(root, name)
                    notes.append((path, read_note(path)))
    else:
        for name in sorted(os.listdir(directory)):
            path = os.path.join(directory, name)
            if os.path.isfile(path) and name.endswith(".md"):
                if match_pattern(name, pattern):
                    notes.append((path, read_note(path)))
    parsed = []
    for path, text in notes:
        if text is None:
            continue
        note = parse_note(path, text)
        note["relpath"] = os.path.relpath(path, directory)
        parsed.append(note)
    return parsed


def match_pattern(name, pattern):
    """True if a filename matches the shell-style glob pattern."""
    import fnmatch

    return fnmatch.fnmatch(name, pattern)


def sort_notes(notes, key):
    """Sort notes: date newest first (undated last), or by name."""
    if key == "name":
        return sorted(notes, key=lambda n: n["name"].lower())
    if key == "size":
        return sorted(notes, key=lambda n: n["tokens"], reverse=True)
    dated = [n for n in notes if n["date"]]
    undated = [n for n in notes if not n["date"]]
    dated.sort(key=lambda n: n["date"], reverse=True)
    undated.sort(key=lambda n: n["name"].lower())
    return dated + undated


def render_index(notes, directory):
    """Render the index as markdown."""
    total_tokens = sum(n["tokens"] for n in notes)
    lines = []
    lines.append("# Handoff index")
    lines.append("")
    lines.append(
        "%d notes in `%s`, about %d tokens in total "
        "(~%d tokens per note)." % (len(notes), directory, total_tokens,
                                     total_tokens // len(notes))
    )
    lines.append("")
    lines.append("| Note | Date | Words | Tokens | Sections |")
    lines.append("| --- | --- | ---: | ---: | --- |")
    for n in notes:
        link = "[%s](%s)" % (n["title"], n["relpath"])
        date = n["date"] if n["date"] else "undated"
        lines.append(
            "| %s | %s | %d | %d | %s |"
            % (link, date, n["words"], n["tokens"], ", ".join(n["sections"]) or "-")
        )
    lines.append("")
    lines.append("## Sections per note")
    lines.append("")
    for n in notes:
        lines.append("### %s" % n["title"])
        lines.append("")
        if n["sections"]:
            for section in n["sections"]:
                lines.append("- %s" % section)
        else:
            lines.append("- (no sections)")
        lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Build a markdown index of a folder of handoff notes."
    )
    parser.add_argument(
        "directory", nargs="?", default=".",
        help="directory holding the notes (default: current directory)",
    )
    parser.add_argument(
        "-o", "--output", default=None,
        help="write the index to this file instead of stdout",
    )
    parser.add_argument(
        "-r", "--recursive", action="store_true",
        help="include notes in subdirectories",
    )
    parser.add_argument(
        "-p", "--pattern", default="*.md",
        help="filename glob for notes (default: *.md)",
    )
    parser.add_argument(
        "--sort", choices=["date", "name", "size"], default="date",
        help="sort order for the index (default: date, newest first)",
    )
    args = parser.parse_args(argv)

    if not os.path.isdir(args.directory):
        print("handoff-index: %s is not a directory" % args.directory,
              file=sys.stderr)
        return 2
    try:
        notes = collect_notes(args.directory, args.pattern, args.recursive)
    except OSError as exc:
        print("handoff-index: cannot read %s: %s" % (args.directory, exc),
              file=sys.stderr)
        return 2
    if not notes:
        print("handoff-index: no notes found in %s" % args.directory,
              file=sys.stderr)
        return 2

    notes = sort_notes(notes, args.sort)
    report = render_index(notes, args.directory)
    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(report + "\n")
        except OSError as exc:
            print("handoff-index: cannot write %s: %s"
                  % (args.output, exc), file=sys.stderr)
            return 2
    else:
        print(report)
    print("handoff-index: indexed %d notes, %d tokens total"
          % (len(notes), sum(n["tokens"] for n in notes)), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
