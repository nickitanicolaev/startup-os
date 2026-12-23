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
- Contract docs: `AGENTS.md`, `CLAUDE.md`, `INSTRUCTIONS.md`, `HOW-TO-USE.md`, the wiki schema, and `COMPANY.md`, which the startup owns
- 15 skills:
  - the day: `/hello`, `/goodbye`
  - the wiki: `/ingest`, `/query`, `/lint`
  - documents: `/register`, `/validate`, `/handoff`, `/consumed`, `/supersede`, `/kill`
  - tasks: `/task`
  - judgment: `/orchestrate`, `/pm-gate`, `/grill-me`
- The `Startup PM` output style, two path-scoped rules, and `os/design-notes.md` with the reason behind each rule
