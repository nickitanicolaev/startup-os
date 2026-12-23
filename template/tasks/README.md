# tasks/: one file per task

Use the tracker, not an editor:

- `python3 .claude/state/scripts/tracker.py create --title "Call five customers" --prefix SALES --due 2030-01-31`
- `python3 .claude/state/scripts/tracker.py list`
- `python3 .claude/state/scripts/tracker.py update-status <ID> done`

A new task gets a temporary ID with `-new-` in it, because two chats can create tasks at the same time. `python3 .claude/state/scripts/tasks.py assign` gives each one its final number and updates every mention. It runs at the end of the day, after the chats are merged.

A cancelled task keeps its file, so a number is never used twice.
