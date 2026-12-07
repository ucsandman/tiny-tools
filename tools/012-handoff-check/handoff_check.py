#!/usr/bin/env python3
"""Check whether a markdown handoff note is still true.

Usage:
    python3 handoff_check.py NOTE.md
    python3 handoff_check.py NOTE.md --repo /path/to/repo
    python3 handoff_check.py NOTE.md --since 2026-11-20
    python3 handoff_check.py NOTE.md -o CHECK.md

Reads a markdown handoff note (typically written by handoff-note at
the end of a session) and verifies its claims against the repo it
describes: every file path mentioned in the note is checked for
existence and working-tree state, every commit hash mentioned is
checked for existence, and every file whose last commit is newer
than the note's date is flagged as changed since the note was
written. The result is a markdown report: what is stale, what is
still current, and what could not be checked.

Exit status is 0 if the note is fully current, 1 if anything is
stale or unchecked, 2 if the input is missing or unreadable or
the repo is not a git repo. The report goes to stdout (or
--output); a one-line summary goes to stderr.
"""

import argparse
import os
import re
import subprocess
import sys

DATE_RE = re.compile(r"\b(20\d\d)-(0[1-9]|1[0-2])-([0-2]\d|3[01])\b")
BACKTICK_RE = re.compile(r"`([^`\n]+)`")
BARE_PATH_RE = re.compile(r"(?<![\w/.-])(?:[\w.\-]+/)+[\w.\-]+")
BARE_FILE_RE = re.compile(r"(?<![\w/.-])[\w\-]+\.(?:py|md|txt|json|yaml|yml|toml|js|ts|sh|html|css|rs|go|sql|csv)")
SHA_RE = re.compile(r"\b(?=[0-9a-f]*[a-f])(?=[0-9a-f]*[0-9])[0-9a-f]{7,40}\b")

URL_PREFIXES = ("http://", "https://", "ftp://", "mailto:")


def looks_like_path(token):
    """True if a token looks like a file path rather than prose."""
    token = token.strip()
    if not token or token.startswith("-"):
        return False
    if any(token.startswith(p) for p in URL_PREFIXES):
        return False
    if " " in token or "\t" in token:
        return False
    if token.startswith("/") or token.startswith("~"):
        return False
    if "/" in token:
        return True
    if BARE_FILE_RE.fullmatch(token):
        return True
    return False


def extract_paths(text):
    """Return mentioned file paths in first-seen order, deduplicated."""
    seen = set()
    paths = []
    for match in BACKTICK_RE.finditer(text):
        token = match.group(1).strip()
        if looks_like_path(token):
            key = token.rstrip("/")
            if key not in seen:
                seen.add(key)
                paths.append(key)
    for match in BARE_PATH_RE.finditer(text):
        token = match.group(0).rstrip(".,;:)]}")
        if looks_like_path(token):
            key = token.rstrip("/")
            if key not in seen:
                seen.add(key)
                paths.append(key)
    return paths


def extract_shas(text):
    """Return mentioned commit hashes in first-seen order, deduplicated."""
    seen = set()
    shas = []
    for match in SHA_RE.finditer(text):
        token = match.group(0)
        if token not in seen:
            seen.add(token)
            shas.append(token)
    return shas


def find_note_date(text):
    """Return the first YYYY-MM-DD date in the note, or None."""
    match = DATE_RE.search(text)
    return match.group(0) if match else None


def git(repo, args):
    """Run a git command in the repo; return (returncode, stdout)."""
    proc = subprocess.run(
        ["git", "-C", repo] + args,
        capture_output=True, text=True, timeout=30,
    )
    return proc.returncode, proc.stdout.strip()


def repo_root(repo):
    """Return the repo top level, or None if not a git repo."""
    code, out = git(repo, ["rev-parse", "--show-toplevel"])
    return out if code == 0 else None


def file_status(repo, rel_path):
    """Return (state, last_commit_date) for a tracked file, or None.

    state is one of: clean, modified, staged, untracked.
    last_commit_date is YYYY-MM-DD of the newest commit touching
    the file, or None if the file has no commits.
    """
    code, out = git(repo, ["status", "--porcelain", "--", rel_path])
    if code != 0:
        return None
    if out:
        status = out.split()[0]
        if status == "??":
            state = "untracked"
        elif status[0] in "MADRC":
            state = "staged"
        else:
            state = "modified"
    else:
        state = "clean"
    code, last = git(repo, ["log", "-1", "--format=%cs", "--", rel_path])
    last_date = last if code == 0 and last else None
    return state, last_date


def check_note(note_path, repo, since):
    """Return (report_lines, stale_count, unchecked_count, note_date)."""
    with open(note_path, encoding="utf-8") as handle:
        text = handle.read()
    note_dir = os.path.dirname(os.path.abspath(note_path))
    root = repo_root(repo)
    if root is None:
        raise ValueError("not a git repo: %s" % repo)
    branch = git(repo, ["branch", "--show-current"])[1] or "(detached HEAD)"

    note_date = since or find_note_date(text)
    paths = extract_paths(text)
    shas = extract_shas(text)

    stale = []
    current = []
    untracked = []
    missing_files = []
    missing_commits = []
    unchecked = []

    for path in paths:
        if os.path.isabs(path):
            candidate = path
        else:
            candidate = os.path.join(root, path)
            if not os.path.exists(candidate):
                alt = os.path.join(note_dir, path)
                if os.path.exists(alt):
                    candidate = alt
        rel = os.path.relpath(candidate, root) if candidate.startswith(root) else path
        if os.path.isdir(candidate):
            current.append((path, "directory, exists"))
            continue
        if not os.path.exists(candidate):
            missing_files.append(path)
            continue
        info = file_status(repo, rel)
        if info is None:
            unchecked.append((path, "git status failed"))
            continue
        state, last_date = info
        if state == "untracked":
            untracked.append(path)
        elif state in ("modified", "staged"):
            stale.append((path, "modified in working tree" if state == "modified" else "staged, uncommitted"))
        elif note_date and last_date and last_date > note_date:
            stale.append((path, "changed since %s (last commit %s)" % (note_date, last_date)))
        else:
            detail = "clean"
            if last_date:
                detail += ", last commit %s" % last_date
            current.append((path, detail))

    for sha in shas:
        code, _ = git(repo, ["cat-file", "-t", sha])
        if code != 0:
            missing_commits.append(sha)

    lines = []
    lines.append("# Handoff check: %s" % os.path.basename(note_path))
    lines.append("")
    lines.append("Checked against repo `%s` (branch `%s`)." % (root, branch))
    if note_date:
        lines.append("Note date: %s." % note_date)
    else:
        lines.append("No date found in the note; changed-since check skipped.")
    lines.append("")
    lines.append("Files mentioned: %d, commits mentioned: %d." % (len(paths), len(shas)))
    lines.append("")

    stale_count = len(missing_files) + len(missing_commits) + len(stale)
    if stale_count:
        lines.append("## Stale (%d)" % stale_count)
        lines.append("")
        for path in missing_files:
            lines.append("- `%s`: file does not exist" % path)
        for path, reason in stale:
            lines.append("- `%s`: %s" % (path, reason))
        for sha in missing_commits:
            lines.append("- `%s`: commit not found in repo" % sha)
        lines.append("")

    if untracked:
        lines.append("## Untracked (%d)" % len(untracked))
        lines.append("")
        for path in untracked:
            lines.append("- `%s`: exists but is not tracked by git" % path)
        lines.append("")

    if current:
        lines.append("## Still current (%d)" % len(current))
        lines.append("")
        for path, detail in current:
            lines.append("- `%s`: %s" % (path, detail))
        lines.append("")

    if unchecked:
        lines.append("## Could not check (%d)" % len(unchecked))
        lines.append("")
        for path, reason in unchecked:
            lines.append("- `%s`: %s" % (path, reason))
        lines.append("")

    if not stale_count and not untracked and not unchecked:
        lines.append("Note is fully current: nothing mentioned has moved.")
        lines.append("")
    return lines, stale_count, len(unchecked)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Check whether a markdown handoff note is still true."
    )
    parser.add_argument("note", help="markdown handoff note to check")
    parser.add_argument("--repo", default=".",
                        help="repo to check against (default: current directory)")
    parser.add_argument("--since", default=None,
                        help="note date as YYYY-MM-DD (default: first date found in the note)")
    parser.add_argument("-o", "--output", default=None,
                        help="write the report to this file instead of stdout")
    args = parser.parse_args(argv)

    if args.since and not DATE_RE.fullmatch(args.since):
        print("error: --since must be YYYY-MM-DD", file=sys.stderr)
        return 2
    if not os.path.isfile(args.note):
        print("error: note not found: %s" % args.note, file=sys.stderr)
        return 2
    try:
        lines, stale_count, unchecked_count = check_note(
            args.note, args.repo, args.since)
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    except OSError as exc:
        print("error: cannot read note: %s" % exc, file=sys.stderr)
        return 2

    report = "\n".join(lines)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            handle.write(report)
    else:
        print(report)

    if stale_count:
        print("%d stale item(s), %d unchecked." % (stale_count, unchecked_count),
              file=sys.stderr)
        return 1
    if unchecked_count:
        print("No stale items, %d unchecked." % unchecked_count, file=sys.stderr)
        return 1
    print("Note is fully current.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
