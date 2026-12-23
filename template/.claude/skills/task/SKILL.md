---
name: task
description: Read and change tasks through tracker.py, the one interface to the task tracker (system of record). Triggers on /task, "add a task", "what's on my list", "close this task", "set a deadline", "sync tasks", "refresh the task board". READ (/hello) refreshes wiki/states/active-tasks.md. WRITE (/goodbye and any time) creates, updates, closes or cancels a task. IDs are {PREFIX}-{NNN}. Tracker first; a task never lives only in the wiki.
---

# Tasks: /task

The tracker is the system of record. `python3 .claude/state/scripts/tracker.py` is the only way to it, whichever backend the config names (`tracker.backend`). `wiki/states/active-tasks.md` is a **view** of it.

Run every command from the repository root. In the examples, `tracker.py` stands for `python3 .claude/state/scripts/tracker.py`.

---

## Rules

1. **Tracker first.** Create the task, then refresh the view. If the command fails, say so. Never write a row by hand instead.
2. **The wiki has the summary only.** Detail, checklists and history go in the task's description and notes.
3. **IDs are `{PREFIX}-{NNN}`.** The prefixes are in `tracker.prefixes`: `python3 .claude/state/scripts/os_config.py tracker.prefixes`. Pick the function that owns the work. Never choose a number yourself.
4. **Temporary IDs.** A new in-house task is called something like `SALES-new-<code>`, because two chats can create tasks at the same time. `/goodbye` numbers them. Use the temporary ID until then; every mention is updated.
5. **Success is `TRACKER: ok <ID>`.** Anything else did not happen.

---

## Read

- `tracker.py list`: open tasks. Add `--status blocked`, `--prefix SALES` or `--all`.
- `tracker.py list-due --within 7`: due in the next 7 days, overdue included
- `tracker.py get <ID>`: one task in full
- `tracker.py find --key doc:<slug>`: the task of a `work/` document
- `tracker.py view --write`: rebuild the Active table

Then update the parts of `wiki/states/active-tasks.md` that need judgment, only when the founder asks or `/hello` runs: the priority block (a date that forces it first, then what it blocks) and the stale list.

## Write

| Change | Command |
|---|---|
| New | `tracker.py create --title "<title>" --prefix <PREFIX> --description "<detail>" --owner "<who>" --due <YYYY-MM-DD> --priority <level>` |
| Started, blocked, done | `tracker.py update-status <ID> in-progress --note "<why>"` |
| New date | `tracker.py set-due <ID> <YYYY-MM-DD>`, or `none` |
| Link a document | `tracker.py link-doc <ID> <path or URL>` |
| Attach a file | `tracker.py attach <ID> <path>` |
| Drop it | `tracker.py cancel <ID> --reason "<why>"` |

Statuses: `backlog`, `todo`, `in-progress`, `blocked`, `done`, `cancelled`. Priorities: `urgent`, `high`, `medium`, `low`, `none`.

Ask for a title and an owner when they aren't clear. Ask for a date once; "no date" is a valid answer. After every write, run `tracker.py view --write`.

## Reconcile

Run by `/task` alone, and by `/goodbye`:
1. **Finish pending cancels.** `grep -rn "^task_retire_pending:" wiki/pointers/`. For each, run `tracker.py cancel <ID> --reason "document retired"`. When it says `ok`, remove the line from the pointer. Otherwise leave it and report it.
2. **Compare the view with the tracker.** Run `tracker.py view` without `--write` and compare. A row that is only in the wiki is an error: ask the founder whether to create the task or drop the row.
3. **Check the files** (in-house backend): `python3 .claude/state/scripts/tasks.py check`.

## Number the new tasks

Only in `/goodbye`, after the other chats are folded in:
1. `python3 .claude/state/scripts/tasks.py assign --dry-run`, then without `--dry-run`. It gives each temporary ID its number and updates every mention in the repository.
2. `python3 .claude/state/scripts/tasks.py check --final` must pass.

Not in a side chat: two chats would take the same number.

---

## What NOT to do

- Don't edit files in `tasks/` or the Active table by hand.
- Don't call a tracker's own tools or API when `tracker.py` can do it.
- Don't report a change the command did not confirm.
- Don't reuse or invent an ID. A cancelled task keeps its number.

## Composition

- `/hello` Step 0 refreshes the view. `/goodbye` Step 4 writes and numbers.
- `/register` creates a task per document, `/validate` closes it, `/kill` and `/supersede` cancel it.
