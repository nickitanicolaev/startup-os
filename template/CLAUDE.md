@AGENTS.md
@COMPANY.md

## Claude Code

The operating contract is [`AGENTS.md`](AGENTS.md) and the company is [`COMPANY.md`](COMPANY.md), both imported above. [`wiki/CLAUDE.md`](wiki/CLAUDE.md) also loads when the session works in `wiki/`.

### Skills

Rituals and wiki primitives are skills, invoked as slash commands:
- session: `/hello` (start, mandatory), `/goodbye` (close, once a day)
- wiki: `/ingest`, `/query`, `/lint`
- documents: `/register`, `/validate`, `/handoff`, and to retire one `/consumed`, `/supersede`, `/kill`
- tasks: `/task`
- judgment: `/orchestrate`, `/pm-gate`, `/grill-me`
- craft: skills for product, marketing, sales, search and design. Which one when: [`os/craft/skill-loadout.md`](os/craft/skill-loadout.md). Most are copies of other people's work: [`os/vendored-skills.md`](os/vendored-skills.md).

`skillOverrides` in `.claude/settings.json` hides the rare ones from the agent until you type them.

If a chat opens without `/hello`, suggest it before any work that produces a document or a decision.

### Subagents

9 specialists are launched with the Agent tool. Their briefs are `.claude/agents/*.md`, and the delegation rules are in `AGENTS.md` §Specialist delegation. Each brief sets its own `model` and `effort`; an explicit `model` in the call wins. Explore launches pass `model: "sonnet"`.

The model router is optional and off by default (`router.enabled` in the config). When it is on, it may change the model and effort of a launch that names no model, and it only ever sees the agent type, the description and the `ROUTING:` line.

### Permission mode

`acceptEdits` is the default (`permissions.defaultMode` in `.claude/settings.json`): file edits are approved, shell commands and other tools still ask. The guard hooks stay active in this mode.

### Hooks

10 hook scripts are registered in `.claude/settings.json`:
- 6 guards: `raw_immutable_guard`, `dev_repo_file_guard`, `dev_repo_bash_guard`, `work_guard`, `subagent_scope_guard` and the session check `worktree_guard`
- 2 reminders: `work_register`, `prose_check`
- the optional `jev_router`
- `local_hooks`, which runs your own `.claude/hooks/local_*.py`

Each script's docstring says what it blocks and why. When a hook denies something, read it before you look for another way. Overview: [`os/craft/hooks-reference.md`](os/craft/hooks-reference.md). A session with several repositories starts above them and loads no hooks, unless the environment's setup script installs them ([`os/environment-guide.md`](os/environment-guide.md)). The `hooks-live` line of the health check says whether they loaded.

### Health and drift

`/hello` runs `health_check.py`, which ends `OS: OK` or `OS: DEGRADED (...)`. `os_drift.py` compares these docs with the files that exist; `/lint` and CI run it.

### State

`.claude/state/sessions/` holds one YAML log per session, `.claude/state/memory/` what the agent learned about how the founder works, `.claude/state/scripts/` the scripts. `.claude/rules/` holds rules that load when a matching file is read.
