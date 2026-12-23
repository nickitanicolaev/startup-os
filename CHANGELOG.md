# Changelog

## v0.1.1

- Git now ignores `.env` files, `.pem` keys and `credentials.json`, so a key saved in the workspace is not committed by accident. `.env.example` stays allowed.

## v0.1.0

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
- 9 specialists: brand, copy, legal, product design, sales, finance, investor relations, social media, search
- 14 craft guides in `os/craft/`, the wiki method's research notes, and `os/environment-guide.md` for the optional modules
- 58 skills for product, marketing, sales, search and design. 57 skills in this workspace are copies of other people's work, listed with source and licence in `os/vendored-skills.md`
- Plane, Linear and GitHub as task trackers, next to the in-house files
- `os_sync.py`, which updates a workspace to a new release. It keeps your settings, your pages and `local-` files, refuses to overwrite an OS file you edited, and honours `exclude` in the config. `.claude/os.lock.json` records what is installed.
- `SCAFFOLD.md`, the prompt that sets up a startup from an interview
- 7 scheduled-task templates in `os/scheduled-tasks/`: `hello`, `nightly-goodbye`, `weekly-os-health`, `monthly-retro`, `due-today`, `os-sync`, `dev-commit-digest`
- The `Startup PM` output style, two path-scoped rules, and `os/design-notes.md` with the reason behind each rule
