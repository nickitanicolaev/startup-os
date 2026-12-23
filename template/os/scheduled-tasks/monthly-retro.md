# Scheduled task: monthly-retro

**Default:** day 1 of the month, 09:13. **Needs:** this repository. **Writes:** one report, one pull request.

It shows whether the system earns its keep, from numbers and not from memory. Don't run `/hello`.

## Step 0: Find the checkout or stop

You are in the folder that holds `.claude/state/scripts/session_telemetry.py`. If not, find it. If there is none, reply only "monthly-retro: attach the workspace repository to this scheduled task in claude.ai" and stop.

## Step 1: Gather the numbers

```bash
python3 .claude/state/scripts/context_budget.py
python3 .claude/state/scripts/context_budget.py --outputs
python3 .claude/state/scripts/health_check.py
python3 .claude/state/scripts/os_drift.py
python3 .claude/state/scripts/lint_wiki.py --strict --json
python3 .claude/state/scripts/hello_digest.py --no-fetch --no-cache
```

Then read, for the month that just ended:
- the telemetry in `.claude/state/sessions/*.yaml`
- the entries in `wiki/log.md`
- last month's report, `.claude/state/sessions/RETRO-YYYY-MM.md`, if there is one

A missing dev repo checkout is not a failure of the system. Say "attach the dev repo to this task".

## Step 2: What keeps coming back

From the month's `lint | weekly scheduled run` entries, count how many weekly runs reported each of these: HIGH findings, dead links, open markers, task mismatches. A problem in 2 or more runs needs a cause fixed, not another cleanup. Name the likely cause.

## Step 3: Write the report

`.claude/state/sessions/RETRO-YYYY-MM.md`, at most 450 words, the verdict first:
- sessions held
- chat words per turn, the median
- fixed context load, against last month
- launches by model, when the router is on
- pending decisions past their deadline, expired signals, lint passes
- **Recurrence**: the counts of Step 2
- **Business**: days since the last sales move, and the win condition in `COMPANY.md`
- 3 recommendations, one line each. Prefer removing something over adding something.

Use only numbers from these sources. Write "n/a" for a missing one.

## Step 4: Pull request and notification

Commit, push and open the pull request "OS retro YYYY-MM". Never merge it.

The last message has at most 5 lines: the 3 numbers that matter most, what keeps coming back, and the link.
