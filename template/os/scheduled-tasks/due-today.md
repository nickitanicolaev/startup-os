# Scheduled task: due-today

**Default:** weekdays, 09:47. **Needs:** this repository. **Writes:** nothing.

One short alert for founders who don't use the scheduled `hello`, which reports the same dates. Read only: no file, no commit, no pull request.

## Step 0: Find the checkout or stop

You are in the folder that holds `.claude/state/scripts/hello_digest.py`. If not, find it. If there is none, reply only "due-today: attach the workspace repository to this scheduled task in claude.ai" and stop.

## Step 1: Read

```bash
python3 .claude/state/scripts/hello_digest.py --no-fetch --no-cache --json
python3 .claude/state/scripts/tracker.py list-due --within 2
```

A warning about a missing dev repo checkout is expected here. Leave it out.

## Step 2: The notification

At most 5 lines, dates in the config's time zone:
- commitments that are late or due within 2 days: who owes what
- pending decisions past their deadline, with the default that now applies
- tasks due within 2 days: "<title>, due YYYY-MM-DD"
- days since the last sales move

Nothing due: "Nothing due today (YYYY-MM-DD). Last sales move <N> days ago."
