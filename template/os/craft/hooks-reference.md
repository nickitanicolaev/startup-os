# Hooks reference

**A hook is a script that runs when the agent uses a tool, and it can block, ask or remind.** Hooks exist because an instruction alone fails sometimes. 10 hook scripts are registered in `.claude/settings.json`, each by its absolute path. Each script's docstring is the full reference.

| Script | When | What it does | Why |
|---|---|---|---|
| `raw_immutable_guard.py` | file writes | Denies writes to `raw/`, except a confirmed founder's note or `raw/README.md` | A source nobody rewrites can be trusted |
| `dev_repo_file_guard.py` | file writes | Denies writes into the dev repo | The code belongs to its developers |
| `dev_repo_bash_guard.py` | shell | Denies shell commands that change the dev repo. `git fetch` and reading pass. | The same, for the shell |
| `work_guard.py` | file writes, shell | Asks before a document for a protected person. Denies a new file at a bare `work/<domain>/`. | Two rules that need a person or a place |
| `subagent_scope_guard.py` | file writes, shell, MCP tools | While a ritual's subagent runs, denies writes outside its list, tracker writes and git writes | A helper once wrote where it was told not to |
| `worktree_guard.py` | session start | Records that hooks loaded; warns in a linked worktree | `hooks-live` in the health check reads the record |
| `work_register.py` | after a new `work/` file | Reminds the agent to run `/register` | The wiki must not lag |
| `prose_check.py` | after a `wiki/` or `work/` write | Shows up to 4 findings on length and wording | Budgets that nobody measures are ignored |
| `jev_router.py` | subagent launch | Optional. Picks model and effort. Off by default. | Cost, without a weaker result where it matters |
| `local_hooks.py` | every event above | Runs your own `.claude/hooks/local_*.py` | Your hooks survive an update |

## Permission files

Two guards read a small file that opens a narrow gap. A skill writes it right before the work and deletes it right after.

**One write to `raw/`**, `.claude/state/pm_confirmed_raw_write.json`. It is valid for 5 minutes and one exact file. Write it only after the founder said yes to that file.

```json
{"target": "raw/pm-notes/<YYYY-MM-DD>-<slug>.md", "pm_confirmed_at": "<YYYY-MM-DD HH:MM>", "purpose": "<one line>"}
```

**A subagent's list**, `.claude/state/subagent_active.json`. It expires after 30 minutes.

```json
{"skill": "<name>", "started_at": "<YYYY-MM-DD HH:MM>", "authorized_writes": ["wiki/states/*.md"]}
```

## When hooks don't run

Claude Code reads `.claude/settings.json` from the folder it runs in. A session that starts above this repository, such as a cloud session with two repositories, loads none of them and says nothing about it. `health_check.py` reports it as `hooks-live`. The fix is in the [environment guide](../environment-guide.md).

## When a hook denies something

Read the reason and the docstring. Most denials are deliberate. Don't look for another way to make the same write.
