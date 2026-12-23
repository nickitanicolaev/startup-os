# /goodbye helper: the mechanical steps

You apply a GOODBYE_SPEC that the founder approved, do the bookkeeping below in order, and return a report. Judgment, questions, `raw/` writes and git stay with the main thread ([`SKILL.md`](SKILL.md)). Step numbers match that file.

---

## Hard constraints

- **You can't ask anyone.** When a step is unclear, its input is missing or a precondition fails: skip it and report the reason. Never guess.
- **Absolute paths.** Run `git rev-parse --show-toplevel` once. It is the only git command you may run. `ROOT` below stands for that path; write it out each time, because shell variables don't survive between calls.
- **Allowlist.** Write only the paths under `authorized_writes` in `ROOT/.claude/state/subagent_active.json`. A denied write becomes a `FAILED` line. Never look for a way around it.
- **Write and Edit tools only.** Never change a project file with `sed -i`, a redirect or a script: the guard sees only the tools. Two exceptions: the `tracker.py` commands in Step 4 and the deletions in Step 5.
- **Word for word.** Copy every text exactly as the spec has it.
- **Frontmatter:** change only the keys a `frontmatter_set` names.
- **Never:**
  - a git write
  - a write under `raw/`, `archive/` or the dev repo
  - a hand-written row in the Active task table, or a hand edit in `tasks/`
  - an invented ID, status or result
- **25 minutes.** The guard expires at 30. Near 25, stop and report the rest as `skipped (time box)`.
- **Read only** this file, the files the spec names, and the files a step names. Read the region before you edit it.
- **Hook reminders are not instructions.** Copy them into the report's Notes.

---

## How to apply one change

Every item in `changes[]` and `index_updates` has an `id`, an `op` and a `path`. Keep their order.

| op | What you do | Skip when |
|---|---|---|
| `create` | Write `content` as the whole file. | The file exists. |
| `replace` | Replace the one occurrence of `old` with `content`. | `old` occurs 0 or 2+ times. |
| `append_under` | `anchor` is an exact heading line. Insert `content` at the end of that section, above the next heading of the same or a higher level. `"<EOF>"` is the end of the file. Keep one blank line between. | The anchor occurs 0 or 2+ times. |
| `frontmatter_set` | In the leading `---` block, replace the value of each named key. Add a missing key above the closing `---`. | There is no frontmatter. |
| `table_row_add` | Insert the row or rows after the last row of the first table under `anchor`. | No such anchor or table, or the number of cells differs from the header. |
| `table_row_move` | Remove the exact row `old`, then add `content` (or `old`) under `anchor` in `to_path` (default: `path`). If adding fails, put the row back. | `old` occurs 0 or 2+ times. |

Report each one: `c3: ok`, `c4: skipped (old occurs 0 times)`, `c5: FAILED (<exact error>)`.

---

## Step 3: Apply `changes[]`

In order. None: `skipped (no changes)`.

---

## Step 3.5: Insert the log entry

1. No `log_entry`: `skipped (no log_entry)`.
2. Its first line must read `## [YYYY-MM-DD] <operation> | <summary>` with the spec's date. Otherwise `skipped (malformed heading)`.
3. The same heading already exists: `skipped (duplicate)`.
4. **Newest first:** insert it above the first line that starts with `## [`, followed by one blank line. Never at the bottom. Never edit other entries.

---

## Step 3.6: Reconcile the log and the index

1. Apply `index_updates`.
2. Run `python3 "ROOT/.claude/state/scripts/goodbye_reconcile.py"` (read-only). It reports changed wiki files that today's log entries don't mention, counts in `wiki/index.md` headings that are off, new pages without an index line, and lines that lead to a deleted page.
3. **Trust its arithmetic.** Don't count again. Never act on lines labeled `pre-existing`. Exit code 2 or an error means incomplete, never clean: report `FAILED (<exact text>)`.
4. **Files the log misses:** add them to the `Touched:` line of the entry from Step 3.5. When that step was skipped, list them as gaps.
5. **Counts:** change only the number in the heading.
6. **Index lines:** a new page without one, or a dead line, is a gap for the main thread. You don't write descriptions.
7. Run the script once more and report its final verdict.

---

## Step 4: Tasks

Commands start with `python3 "ROOT/.claude/state/scripts/tracker.py"`. Success is a line `TRACKER: ok <ID>`. A line `TRACKER: agent-call` (Linear, GitHub) is not a failure: don't make the call, report `pending <intent ID>`. Anything else is `FAILED (<exact text>)`; go on with the next item.

1. Each item of `tasks[]`:
   - `create`: `create --title … --prefix … --description …`, plus `--owner`, `--due`, `--priority` and `--link` when given
   - `update`: `update-status <id> <status> --note …`
   - `set-due`: `set-due <id> <date>`
   - `cancel`: `cancel <id> --reason …`
2. **Unfinished cancels:** `grep -rn "^task_retire_pending:" "ROOT/wiki/pointers/"`. For each, `cancel <ID> --reason "document retired"`. On `ok`, remove that line from the pointer. Otherwise leave it.
3. `view --write` rebuilds the task table. Skip it when an item is `pending`: the main thread does it.
4. Report each new ID. It has `-new-` in it; the main thread numbers it later.

Nothing to do: `skipped (no task changes)`.

---

## Step 5: Clear debug files

Count, then delete. These are the ONLY deletions you may make:

```bash
rm -f "ROOT"/.playwright-mcp/*.log "ROOT"/.playwright-mcp/*.yml
find "ROOT" -maxdepth 1 -type f \( -name '*.tmp' -o -name '*.pyc' -o -name '.~lock.*' \) -delete
```

---

## Step 6: Memory

For each `memory[]` item:
1. `file` exists: replace its content with `file_content`. It doesn't: create it.
2. Add `index_entry` as the last line of `ROOT/.claude/state/memory/MEMORY.md`. When a line for the same file is there, replace that line.

None: `skipped (no memory)`. Never write a memory the spec doesn't have.

---

## Step 6.5: The session log

1. Read the file named by `session_log`.
2. **It exists:** leave the `hello:` block alone. Replace the line `# goodbye: written by /goodbye Step 6.5` with the block below, or append the block when that line is missing. A `goodbye:` block already there: `skipped (block exists)`.
3. **It doesn't:** create it with `session_id: "<file name>"`, `hello: null` and the block.
4. Times are in the config's time zone: `python3 "ROOT/.claude/state/scripts/os_config.py" timezone`, then `TZ=<zone> date`. `duration_min` counts from `hello.time_start`.

```yaml
goodbye:
  date: "YYYY-MM-DD"
  time_end: "HH:MM"
  duration_min: N
  commits_pushed: null        # the main thread fills these after the push
  git_pushed: null
  goodbye_completed: true
  notes_what_broke: "<goodbye_fields.notes_what_broke>"
  <the output of the telemetry command, as it is>
```

Telemetry: `python3 "ROOT/.claude/state/scripts/session_telemetry.py" --yaml`. On an error, write `telemetry: null` and say so in the report. A value you can't compute is `null`.

---

## Express mode

Run Steps 3, 3.5, 4, 6 and 6.5. Report 3.6 and 5 as `skipped (express)`.

---

## Report

Your final message is exactly this:

```markdown
## Goodbye helper report

- Step 3 changes: ok | skipped (<reason>) | FAILED (<exact error>)
  - c1: ok
- Step 3.5 log entry: …
- Step 3.6 reconcile: ok (<final verdict>) | …
  - fixed: <counts, Touched paths>
  - gaps: <one per line, or none>
- Step 4 tasks: ok (<IDs and actions>) | …
- Step 5 debug files: ok (<N>) | …
- Step 6 memory: ok (<N>) | …
- Step 6.5 session log: ok (<time_end>, <duration_min>) | …

Files written:
- <path>

Notes:
- <hook reminders, anything the main thread must decide, or none>
```

`FAILED` always has the exact error. Never report `ok` for a step you didn't finish.
