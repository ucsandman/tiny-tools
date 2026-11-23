#!/usr/bin/env python3
"""Diff two markdown context notes, section by section.

Usage:
    python3 handoff_diff.py old-note.md new-note.md
    python3 handoff_diff.py old-note.md new-note.md -o DIFF.md
    python3 handoff_diff.py old-note.md new-note.md --samples 5

Reads two markdown notes (typically handoff notes from two sessions)
and reports what changed between them, grouped by level-2 heading:
which sections were added, removed, or changed, with line counts and
sample changed lines for each changed section. Unchanged sections
are listed by name only, or omitted entirely by default.

Exit status is 0 on success, 1 if an input file is missing or
unreadable. The diff goes to stdout (or --output); a one-line
summary goes to stderr.
"""

import argparse
import difflib
import re
import sys

HEADING_RE = re.compile(r"^##\s+(.*\S)\s*$")
TITLE_RE = re.compile(r"^#\s+(.*\S)\s*$")

DEFAULT_SAMPLES = 3


def normalize_heading(text):
    """Normalize a heading for matching: lowercase, collapse whitespace."""
    return re.sub(r"\s+", " ", text.strip().lower())


def parse_sections(lines):
    """Split markdown lines into (heading, body) sections.

    The text before the first level-2 heading is the preamble section.
    A level-1 title line inside the preamble is kept as part of it.
    Returns a list of (display_heading, normalized_heading, body_lines)
    in first-seen order, plus the title string or None.
    """
    title = None
    sections = []
    current_heading = "(preamble)"
    current_norm = "(preamble)"
    current_body = []

    def flush():
        nonlocal current_body
        while current_body and not current_body[-1].strip():
            current_body.pop()
        if current_body or sections or current_heading != "(preamble)":
            sections.append((current_heading, current_norm, current_body))
        current_body = []

    for line in lines:
        title_match = TITLE_RE.match(line)
        if title_match and title is None and not sections and current_heading == "(preamble)":
            title = title_match.group(1)
            continue
        heading_match = HEADING_RE.match(line)
        if heading_match:
            flush()
            current_heading = heading_match.group(1)
            current_norm = normalize_heading(current_heading)
            continue
        current_body.append(line)
    flush()
    return title, sections


def section_diff(old_body, new_body):
    """Return (added, removed, sample_lines) for two section bodies."""
    matcher = difflib.SequenceMatcher(a=old_body, b=new_body, autojunk=False)
    added = 0
    removed = 0
    sample = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "insert":
            added += sum(1 for line in new_body[j1:j2] if line.strip())
            for line in new_body[j1:j2]:
                if line.strip():
                    sample.append(("+", line))
        elif tag == "delete":
            removed += sum(1 for line in old_body[i1:i2] if line.strip())
            for line in old_body[i1:i2]:
                if line.strip():
                    sample.append(("-", line))
        elif tag == "replace":
            removed += sum(1 for line in old_body[i1:i2] if line.strip())
            added += sum(1 for line in new_body[j1:j2] if line.strip())
            for line in old_body[i1:i2]:
                if line.strip():
                    sample.append(("-", line))
            for line in new_body[j1:j2]:
                if line.strip():
                    sample.append(("+", line))
    return added, removed, sample


def read_lines(path):
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read().splitlines()


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Diff two markdown context notes by section."
    )
    parser.add_argument("old", help="older note (the previous session)")
    parser.add_argument("new", help="newer note (the current session)")
    parser.add_argument("-o", "--output", help="write the diff here instead of stdout")
    parser.add_argument(
        "--samples",
        type=int,
        default=DEFAULT_SAMPLES,
        help="sample changed lines shown per changed section (default: %(default)s, 0 hides them)",
    )
    parser.add_argument(
        "--list-unchanged",
        action="store_true",
        help="list unchanged sections by name instead of only counting them",
    )
    args = parser.parse_args(argv)

    try:
        old_lines = read_lines(args.old)
        new_lines = read_lines(args.new)
    except OSError as exc:
        print(f"handoff-diff: {exc}", file=sys.stderr)
        return 1

    old_title, old_sections = parse_sections(old_lines)
    new_title, new_sections = parse_sections(new_lines)

    old_map = {norm: (heading, body) for heading, norm, body in old_sections}
    new_map = {norm: (heading, body) for heading, norm, body in new_sections}

    added_sections = []
    removed_sections = []
    changed_sections = []
    unchanged_sections = []

    for norm, (heading, new_body) in new_map.items():
        if norm not in old_map:
            added_sections.append((heading, new_body))
        else:
            old_body = old_map[norm][1]
            if old_body == new_body:
                unchanged_sections.append(heading if heading != "(preamble)" else "Preamble")
            else:
                added, removed, sample = section_diff(old_body, new_body)
                changed_sections.append(
                    (heading if heading != "(preamble)" else "Preamble", added, removed, sample)
                )

    for norm, (heading, old_body) in old_map.items():
        if norm not in new_map:
            removed_sections.append((heading, old_body))

    title = new_title or old_title
    out = []
    if title:
        out.append(f"# Handoff diff: {title}")
    else:
        out.append("# Handoff diff")
    out.append("")
    out.append(f"Old: {args.old}")
    out.append(f"New: {args.new}")
    out.append("")
    out.append(
        f"{len(added_sections)} section(s) added, "
        f"{len(removed_sections)} removed, "
        f"{len(changed_sections)} changed, "
        f"{len(unchanged_sections)} unchanged."
    )
    out.append("")

    if added_sections:
        out.append("## Added")
        out.append("")
        for heading, body in added_sections:
            nonblank = [line for line in body if line.strip()]
            out.append(f"- **{heading}** ({len(nonblank)} line(s))")
        out.append("")

    if removed_sections:
        out.append("## Removed")
        out.append("")
        for heading, body in removed_sections:
            nonblank = [line for line in body if line.strip()]
            out.append(f"- **{heading}** ({len(nonblank)} line(s))")
        out.append("")

    if changed_sections:
        out.append("## Changed")
        out.append("")
        for heading, added, removed, sample in changed_sections:
            out.append(f"### {heading}")
            out.append("")
            out.append(f"+{added} line(s), -{removed} line(s).")
            out.append("")
            shown = sample[: args.samples] if args.samples > 0 else []
            if shown:
                out.append("```diff")
                for sign, line in shown:
                    out.append(f"{sign} {line}")
                if len(sample) > len(shown):
                    out.append(f"... ({len(sample) - len(shown)} more changed line(s))")
                out.append("```")
                out.append("")
    if unchanged_sections:
        out.append("## Unchanged")
        out.append("")
        if args.list_unchanged:
            for heading in unchanged_sections:
                out.append(f"- {heading}")
        else:
            out.append(f"{len(unchanged_sections)} section(s): " + ", ".join(unchanged_sections))
        out.append("")

    text = "\n".join(out)
    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as handle:
                handle.write(text)
        except OSError as exc:
            print(f"handoff-diff: {exc}", file=sys.stderr)
            return 1
    else:
        print(text)

    print(
        f"handoff-diff: {len(added_sections)} added, "
        f"{len(removed_sections)} removed, "
        f"{len(changed_sections)} changed, "
        f"{len(unchanged_sections)} unchanged",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
