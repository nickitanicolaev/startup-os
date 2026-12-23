# Changelog

## Unreleased

- Workspace skeleton: `raw/`, `work/`, `wiki/` and `tasks/`, with 7 state pages, 10 domain overviews, an index, a log and 15 page templates
- One config file, `.claude/os.config.json`, for every company value
- 10 hook scripts:
  - guards for sources, the product repository, subagent writes, protected people and document placement
  - reminders for registration and prose length
  - a session check for worktrees
  - an optional model router, off by default
  - a dispatcher for the startup's own hooks
- Scripts for the session digest, health, drift, wiki lint, prose lint, the end-of-day merge of parallel chats and document registration
- `tracker.py`, one command for tasks, with tasks kept as files in the repository
- `scaffold.py` to start a workspace and `scan_identifiers.py` to keep identifiers out
