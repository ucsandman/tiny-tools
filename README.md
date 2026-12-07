# tiny-tools

One tiny free micro-tool per week, for people who build with AI agents.
Each tool is its own mini-launch. The collection compounds into a portfolio.

## The rules

1. **Tiny.** One job, done well. If it needs a config file, it is too big.
2. **Free.** MIT licensed, no accounts, no telemetry, no upsell.
3. **Real.** Every tool is run against a real input and verified before it ships.
4. **Weekly.** A new tool lands every Monday.
5. **Boring technology.** Python stdlib or shell. No dependencies unless the
   tool cannot exist without them.

## The tools

| #   | Tool | What it does |
|-----|------|--------------|
| 001 | [handoff-note](tools/001-handoff-note/) | Turns a git repo's state into a markdown context note for the next session |
| 002 | [context-budget](tools/002-context-budget/) | Shows where your token budget goes before you spend it: per-file cost report against a budget |
| 003 | [context-scrub](tools/003-context-scrub/) | Strips secrets from text before you hand it to an agent: redacts keys, tokens, and private key blocks |
| 004 | [context-tail](tools/004-context-tail/) | Trims a log or transcript to a token budget, keeping the most recent lines and marking the cut |
| 005 | [repo-map](tools/005-repo-map/) | One-page markdown map of a codebase: tree, stats, biggest files, entry points |
| 006 | [diff-summary](tools/006-diff-summary/) | Turns a git diff into a readable markdown summary: totals, per-file stats, sample changed lines |
| 007 | [todo-scan](tools/007-todo-scan/) | Finds unfinished work markers (TODO, FIXME, XXX, HACK) in a codebase and reports them as a counted markdown list |
| 008 | [env-check](tools/008-env-check/) | Finds the environment variables a codebase references and reports which are set, unset, or have defaults |
| 009 | [context-merge](tools/009-context-merge/) | Merges multiple markdown context notes into one deduplicated note, keeping conflicting versions side by side |
| 010 | [context-split](tools/010-context-split/) | Splits one long markdown note into numbered chunks, each under a token budget, at heading and paragraph boundaries |
| 011 | [handoff-diff](tools/011-handoff-diff/) | Diffs two markdown context notes by section: added, removed, and changed sections with line counts and samples |
| 012 | [handoff-check](tools/012-handoff-check/) | Checks whether a handoff note is still true: mentioned files exist, are clean, and unchanged since the note's date, and mentioned commits exist |
| 013 | [handoff-index](tools/013-handoff-index/) | Builds a one-page index of a folder of handoff notes: title, date, size, and section headings per note, newest first |

## Running a tool

Each tool lives in its own directory under `tools/` with its own README.
Clone the repo, `cd` into the tool, follow its README. That is the whole
install process.
