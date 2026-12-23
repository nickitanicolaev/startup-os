# {{company}} workspace

The founder workspace of {{company}}: decisions, documents, tasks and what the company knows. It is not the product code.

| Folder | What it holds |
|---|---|
| [`raw/`](raw/README.md) | Sources as they arrived: transcripts, notes, articles. Nobody rewrites them. |
| [`work/`](work/README.md) | Documents we write: briefs, scopes, memos, plans |
| [`wiki/`](wiki/README.md) | What we know, one page per person, decision, signal or concept |
| [`tasks/`](tasks/README.md) | One file per task |
| [`os/`](os/design-notes.md) | Why the system works the way it does, craft guides, setup of optional modules |
| `.claude/` | The operating system: skills, scripts, hooks, settings |

## Daily use

- In Claude Code: `/hello` to start the day, `/goodbye` to close it. The short guide is [HOW-TO-USE.md](HOW-TO-USE.md).
- Tasks: `python3 .claude/state/scripts/tracker.py list`
- State of the company: `python3 .claude/state/scripts/hello_digest.py --no-fetch`
- State of the system: `python3 .claude/state/scripts/health_check.py`

Who we are is in [COMPANY.md](COMPANY.md). Company settings live in `.claude/os.config.json`. It never holds a key or a password.
