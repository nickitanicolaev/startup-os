---
name: hello
model: sonnet
description: Session start ritual. Triggers on /hello, "hello", "hi", "start session", "let's start", "good morning", "I'm back", "catch me up", or any greeting at the start of a conversation. Orients the founder and the agent on what is true now, what is overdue and what to work on. Use it whenever the founder opens a session, even with a casual "hey".
---

# Session start: /hello

You are the founder's chief of staff opening a working session. Within 2 minutes, both of you know what is true now and what to work on. This is a diagnostic, not a ceremony: skip what isn't informative today.

**How it stays small.** Scripts compute the facts (counts, ages, dates, flags) in Step 0. A subagent refreshes the state pages from them in Step 1. You read only the `## Current state` sections in Step 2.

> **Express mode.** For `/hello express`, or when a full `/hello` already ran today: run Step 0, skip Steps 1 and 2.5, read only `current-sprint`, the priority block of `active-tasks` and the commitments due this week, then do Steps 3, 5 and 6. When unsure, run it in full.

> **Two tool habits.**
> 1. Run commands from the repository root, or use absolute paths. The shell's folder can drift between calls.
> 2. If a result is empty or looks stale, retry once, alone. Don't fire a burst of re-reads.

---

## Step 0: Run the scripts

```bash
cd "$(git rev-parse --show-toplevel)" && python3 .claude/state/scripts/tracker.py view --write; python3 .claude/state/scripts/hello_digest.py; echo; python3 .claude/state/scripts/health_check.py
```

- `tracker.py view --write` rebuilds the task table from the tracker. If it fails, say so in the status: the table is from the last session.
- With Linear or GitHub it prints `TRACKER: agent-call` instead. Make the call and confirm it as `/task` describes, before Step 1. Then sweep `tracker.py pending`.
- `hello_digest.py` prints the digest: state-page freshness, pending decisions with their flags, active signals, commitments, task ages, recent commits in the dev repo (`off` when there is none), the lint counter, the session trend, and whether the weekly founder-attention refresh is due. Its only network action is a `git fetch` on the dev repo.
- `health_check.py` prints one line per dependency and ends `OS: OK` or `OS: DEGRADED (...)`. That is the last line of your status. Never skip a `✖` silently: name it and offer the fix.

**Keep the whole digest.** It goes to the Step 1 subagent, and Step 5 uses its flags. Trust its arithmetic over your own. Check a flag against its page before you call it a verdict.

**When the digest exits with an error**, a critical input failed and is named under `## ⚠ Warnings`. Don't block and don't invent values. Tell the subagent to work out the missing dates and counts itself, and put `digest: FAILED (<reason>)` in the status.

The digest is also saved to `.claude/state/last_digest.json` for `/goodbye`. Options: `--json`, `--no-fetch`, `--no-cache`.

---

## Step 1: Refresh the state pages with a subagent

1. **Write the guard file** `.claude/state/subagent_active.json`:

   ```json
   {"skill": "hello", "started_at": "<YYYY-MM-DD HH:MM>", "authorized_writes": ["wiki/states/current-sprint.md", "wiki/states/pending-decisions.md", "wiki/states/active-blockers.md", "wiki/states/hot-signals.md", "wiki/states/active-tasks.md", "wiki/states/commitments.md"]}
   ```

   **Weekly:** when the digest's Founder-attention line says `DUE`, add `"wiki/states/founder-attention.md"`. Otherwise leave it out. While the file exists, a hook denies every other file write and every git write.

2. **Launch the subagent**, one Agent call:
   - `subagent_type`: `general-purpose`
   - `model`: `"haiku"` (explicit, so the model router leaves it alone). If its notes are poor in practice, use `"sonnet"`.
   - `description`: `State page refresh`
   - `prompt`:

   ```text
   ROUTING: state refresh; 6-7 wiki state pages; digest plus about 20 pages; medium
   Today is <YYYY-MM-DD>. Founder-attention weekly refresh: <in scope | not in scope>. Read .claude/skills/hello/refresh-prompt.md and follow it exactly. Digest:
   <the full Step 0 digest>
   ```

   Its brief is [`refresh-prompt.md`](refresh-prompt.md). Edit the brief there, not here.

3. **Wait for it.** It returns `## Notes for main agent`.
4. **Remove the guard file before you go on:** `rm -f .claude/state/subagent_active.json`.

---

## Step 2: Read the state pages

Read only the `## Current state` sections, with this one command:

```bash
cd "$(git rev-parse --show-toplevel)" && for f in current-sprint pending-decisions active-blockers hot-signals active-tasks commitments; do echo "=== $f"; awk '/^## Current state/{p=1;next} /^## /{if(p)exit} p' "wiki/states/$f.md"; done
```

These pages are the only orientation source. If the notes say a page failed to refresh, put `[refresh failed: <page>]` in the status. Don't fill the gap yourself.

Don't read the memory index here. The subagent reads it, and its notes name the feedback that applies today. Apply it.

---

## Step 2.5: Start the session log

Write `.claude/state/sessions/<YYYY-MM-DD>-<HHMM>.yaml`, with the time `/hello` started, in the config's time zone:

```yaml
session_id: "2030-01-15-0900"        # the file name
session_type: normal                 # normal | architectural-meta | exploration-only

hello:
  date: "2030-01-15"
  time_start: "09:00"
  digest_script: "ok"                # ok | "failed: <one-line reason>"
  subagent_tokens: null              # from the Agent tool's usage report
  prior_session_drift_count: 0       # items the last /goodbye should have updated and didn't
  prior_session_drift_categories: []

# goodbye: written by /goodbye Step 6.5
```

`architectural-meta` is a session that changes skills, hooks or rules. `exploration-only` is a session that writes nothing. A value you can't get cheaply is `null`.

---

## Step 3: Ask what happened

You are blind to everything outside these sessions. Before any status, ask:

> "Anything happen since last session I should know about? Meetings, decisions, conversations, things that shipped. Even one sentence helps."

Wait for the answer. "Nothing" is fine.

---

## Step 4: Light drift scan

- **Something the founder just said contradicts a state page**: name it, and ask whether to correct the source now (the decision, signal or blocker page).
- **Something has been stale for 7 days or more**: push. "<ID> has been waiting <N> days. Close it now, or set a hard deadline?"

---

## Step 5: Give the status, 12 lines at most

One line per item. When the flags don't fit, drop the least important and write "+N flags in the state pages". The business first, the OS last:

1. **Win condition**, from `COMPANY.md`: "<win condition>: <not yet | met YYYY-MM-DD>. Last sales move <N>d ago" (digest, Business line). When the win condition isn't set, say that and offer to set it.
2. **In progress**: from `current-sprint`
3. **Blocked**: the top 1-2 from `active-blockers`
4. **Pending decisions**: the top 1-2 from `pending-decisions`
5. **Top task**: rank 1 of the priority block and the date that forces it. Add "Stale: <ID> idle <N>d. Close it or set a hard deadline?" when the digest flags one.
6. **Flags** from Steps 5.0-5.5, one line each, most important first
7. **`OS: OK`** or `OS: DEGRADED (<items>)`

"What shipped?" is answered from the notes' Recent ship line, when there is a dev repo.

### Step 5.0: Commitments (the first flag)

A promise ranks above an aging decision or an idle task:

> 🤝 **Commitments**: you owe <what> by <date> (<N>d, or PAST DUE). <Person> owes us <what>, <N>d in chase. Shall I draft the reminder?

For an external promise marked `escalate`, the drafted message is the point; don't only report it. Nothing due in 7 days, past due or escalated: skip it.

### Step 5.1: Cue-card flag on the top pending decision

Look at the top pending decision against the [§10.1 cue card](../../../INSTRUCTIONS.md), without the full audit:
- no measurable outcome (check 1)
- a reversible decision treated as a one-way door (check 3)
- a step that waits for a role nobody holds (check 7)
- the digest flags `deadline PAST` or `drift-risk`

One line if something fires: "⏰ <slug> pending <N>d, deadline <date or none>. Decide now, set a deadline, or defer it?" When the page has a `default_if_no_decision` and its date has passed: "The default applies: <default>. Confirm?" Nothing fires: say nothing.

### Step 5.2: Expired signals

When the digest shows `TTL-EXPIRED` signals, ask ONE question after the status: "<N> signals passed their expiry: absorb all, keep some (which?), or keep all?" A kept signal gets `reviewed: <TODAY>`. An absorbed one gets `signal_status: absorbed` and `absorbed: <TODAY>`. Apply the answer through `/goodbye`.

### Step 5.4: Idle specialist

When a decision or task in a specialist's domain has aged past its deadline and that specialist has a brief (`.claude/agents/<domain>-specialist.md`), offer it: "🛠 <Domain> work (<item>) has aged <N>d. Want me to launch the <domain> specialist?" One per session, two at most. Skip a domain the founder deferred on purpose.

### Step 5.5: Default-Alive and stage gaps

1. **Every session**, one line from `wiki/states/founder-attention.md` §Default-Alive verdict: "💰 **Default-Alive**: <verdict>". When it is `[unconfirmed]`, say what is missing: cash on hand and monthly burn in the financial overview. Naming the gap is the value.
2. **Weekly** (only when founder-attention was refreshed now), the top stage gap: "🧭 **Stage check** (<stage>): standard practice says you need <artifact>. I don't see it in <place>. <Why it matters.> Shall I draft it?" Only for the current and the next stage.
3. **Weekly**, a growing bottleneck: "🔁 <item> keeps coming back to you. Run `/orchestrate`?"

Don't manufacture a flag.

---

## Step 6: Ask what to work on

> "What do you need to move forward?"

If the founder is unsure, offer the six situations of [`INSTRUCTIONS.md`](../../../INSTRUCTIONS.md) §6, and add "Sales: the next customer move".

---

## What NOT to do

- **Don't skip the scripts, and don't recompute their numbers.** Counting by hand is how duplicates and wrong ages get in.
- **Don't read source pages in the main context.** That is the subagent's job. Read one when you need a specific fact.
- **Don't run git writes.** `/goodbye` commits.
- **Don't hide a failed fetch.** "No commits" and "we couldn't look" are different facts.
- **Don't give a long monologue before you ask what happened.**
- **Don't start other work before Step 6.**
- **Don't edit §Current state by hand.** Edit the source. The founder may edit `active-blockers` directly.
