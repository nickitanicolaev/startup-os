@AGENTS.md

## Claude Code (wiki scope)

The wiki schema is [`AGENTS.md`](AGENTS.md), imported above. This file loads when Claude Code works in `wiki/`. The workspace contract is [`../AGENTS.md`](../AGENTS.md). Writing wiki pages needs both.

- Wiki skills: `/ingest`, `/query`, `/lint`, `/register`, `/validate`, `/consumed`, `/kill`, `/supersede`, `/handoff`. Each skill's own file is authoritative.
- While a ritual's subagent runs, `subagent_scope_guard.py` allows writes only to the paths that ritual listed.
- Rules in `.claude/rules/` load on read, for example `wiki-synthesis-audits.md` for `wiki/synthesis/`.
