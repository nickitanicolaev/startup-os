# Scheduled task: weekly-os-health

**Default:** Monday, 07:41. **Needs:** this repository. **Writes:** one log entry, mechanical fixes, one pull request.

It finds what broke without anyone noticing. Nobody is present, so it makes no judgment call. Don't run `/hello`.

## Step 0: Find the checkout or stop

You are in the folder that holds `.claude/state/scripts/health_check.py`. If not, find it. If there is none, reply only "weekly-os-health: attach the workspace repository to this scheduled task in claude.ai" and stop.

## Step 1: Run the scripts

```bash
python3 .claude/state/scripts/health_check.py
python3 .claude/state/scripts/os_drift.py
python3 .claude/state/scripts/lint_wiki.py --strict --json
python3 -m unittest discover -s .claude/state/scripts/tests
python3 .claude/state/scripts/prose_lint.py wiki/index.md wiki/log.md wiki/states/*.md
```

- CI fails on a HIGH lint finding, so list each one.
- `dev-repo` fails because the checkout is missing: say "attach the dev repo to this task". Don't clone it.

## Step 2: Three checks by hand

Record a count and up to 3 examples for each:
1. **Dead links.** Every relative link in `wiki/**/*.md` must lead to a file. Skip `wiki/log.md`, `wiki/templates/` and code blocks. For a dead one, look for the target: the `artifact_path:` of the pointer whose `old_path:` lists it, else the only file with that name.
2. **Open markers.**
   - `task_retire_pending:` in `wiki/pointers/`
   - `source_killed:` in `wiki/`
   - a pending decision without a date in `decision_deadline:`, or without `default_if_no_decision:`
3. **Tasks against pointers**, read only. For each pointer with a `task_id:`, run `python3 .claude/state/scripts/tracker.py get <ID>` and flag:
   - an `in-progress` pointer whose task is done or cancelled
   - an `archived` pointer whose task is not cancelled
   - a `validated` pointer whose task is still open

## Step 3: Fix only what has one right answer

- a missing or extra line in `wiki/index.md`
- a dead link with a single correct target: change the address only, never in `wiki/log.md`
- a stated count that `os_drift.py` contradicts, in a file that is yours. OS files belong to startup-os: report those.

Never change a decision, a signal, a price, a commitment, a pointer's status or a task. Never touch `raw/`, the dev repo or a protected person's folders.

## Step 4: Log and pull request

1. Always add one entry to `wiki/log.md`, above the newest one, at most 60 words. `/hello` counts the days since the last `lint` entry:

   `## [YYYY-MM-DD] lint | weekly scheduled run: found <N>, fixed <M>`

   Then one line with the counts of Steps 1 and 2, and a `Touched:` line.
2. Commit, push and open the pull request "Weekly OS health YYYY-MM-DD". Never merge it. It touches the log and the index, which every chat edits, so ask for a merge the same day.

## Step 5: The notification

At most 5 lines:
- the `OS:` line
- drift, lint (HIGH first) and prose counts
- dead links, open markers and task mismatches
- the pull request
- the one thing the founder should decide, if there is one
