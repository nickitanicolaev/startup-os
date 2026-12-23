# Scheduled task: hello

**Default:** daily, 08:47. **Needs:** this repository, and the dev repo when `dev_repo` is set. **Writes:** nothing to git.

The founder continues in this same chat later in the day, so the session must hold the full orientation by then.

## Step 0: Find the checkout or stop

You are in the folder that holds `.claude/os.config.json`. If not, find it. If there is none, reply only "hello: attach the workspace repository to this scheduled task in claude.ai" and stop.

## Step 1: Run /hello without the questions

1. Read `.claude/skills/hello/SKILL.md` and run its Steps 0, 1, 2 and 2.5 in full.
2. Keep every question of Steps 3 to 6 for the founder's first reply.
3. Commit and push nothing. `/goodbye` does that at the end of the day.

## Step 2: Collect what the notification needs

Print none of this:
- **From the digest**: commitments and pending decisions with their dates, the top task and how long it has been idle, days since the last sales move, the `OS:` line, the number of housekeeping items (drift, lint due, stale pages).
- **Due soon**: `python3 .claude/state/scripts/tracker.py list-due --within 2`
- **Overnight work of the developers**, only when `dev_repo` is set. The digest lists recent commits. Keep those since yesterday 17:38 in the config's time zone, group them by ticket or topic, and tell shipped (on the main branch) from in progress. Read only: never pull, merge or check out there.

## Step 3: The notification

This is your last message, instead of the `/hello` status. It must be readable in 5 seconds: at most 10 lines of at most 50 characters, no task IDs. Leave out an empty section.

```text
NEEDS YOU
• up to 3 things only the founder can do: a commitment
  or decision that is due within 2 days or late, or a
  top task idle for more than 7 days. Verb first.
DUE SOON
• up to 2 others: "<what>, due YYYY-MM-DD"
DEVELOPERS: <N> shipped overnight, <M> in progress
• up to 2 changes that customers notice
Sales quiet <N> days · OS OK · <K> fixes to discuss
```

- Nothing needs action: the first line is "All clear today."
- The last line is always there. Write `OS DEGRADED: <what>` when the health check says so.
- `dev_repo` is set and its checkout is missing: "DEVELOPERS: repository not attached to this task".

## When the founder replies

You are the working session of the day, and the normal rules apply.
1. Ask your open questions from Steps 3 to 6 in one short numbered list.
2. If the machine restarted (`git status` no longer shows the refreshed state pages), run the scripts of Step 0 again first.
3. Close the day with `/goodbye`.
