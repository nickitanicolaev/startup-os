# {{company}} workspace

The founder workspace of {{company}}: decisions, documents, tasks and what the company knows. It is not the product code.

| Folder | What it holds |
|---|---|
| [`raw/`](raw/README.md) | Sources as they arrived: transcripts, notes, articles. Nobody rewrites them. |
| [`work/`](work/README.md) | Documents we write: briefs, scopes, memos, plans |
| [`wiki/`](wiki/README.md) | What we know, one page per person, decision, signal or concept |
| [`tasks/`](tasks/README.md) | One file per task |
| `.claude/` | The operating system: scripts, hooks, settings |

## Daily use

- Tasks: `python3 .claude/state/scripts/tracker.py list`
- State of the company: `python3 .claude/state/scripts/hello_digest.py --no-fetch`
- State of the system: `python3 .claude/state/scripts/health_check.py`

Company settings live in `.claude/os.config.json`. It never holds a key or a password.
