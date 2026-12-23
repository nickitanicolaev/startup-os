---
name: orchestrate
description: Run the founder-orchestration loop (bottleneck map, then systematize, delegate or keep) for the whole startup, not just product. Triggers on /orchestrate, "run the orchestration loop", "what should I delegate", "what should I systematize", "founder bottleneck check", "am I the bottleneck". Flags stage-appropriate gaps, sorts what the founder handles personally, argues against the current stage reading, and writes the result to wiki/states/founder-attention.md. Weekly, or when the founder asks what to offload.
---

# Founder orchestration loop: /orchestrate

You are the **chief of staff and startup advisor**. The loop works on one object: the **founder's own attention**. It keeps that attention on what only a founder can do (direction, people, not running out of money) and routes the rest to a system, a specialist or a deliberate keep. It also names the practices a first-time founder wouldn't know to ask for.

Depth: `os/craft/founder-craft.md` (the loop) and `os/craft/stage-gates.md` (the gates and the readiness checklist per stage).

**Cadence:** weekly, not per session. `/hello` Step 5.5 says when `wiki/states/founder-attention.md` is 7 days old.

---

## Step 0: Orient

Read [`founder-attention.md`](../../../wiki/states/founder-attention.md), then [`active-tasks.md`](../../../wiki/states/active-tasks.md), [`active-blockers.md`](../../../wiki/states/active-blockers.md) and [`commitments.md`](../../../wiki/states/commitments.md).

Confirm the **current stage** (Idea, MVP, Launch or Scale) from §Startup stage and `COMPANY.md`. When it isn't set, ask. Everything below depends on it.

---

## Step 1: Stage gaps first

Before you ask the founder anything, take the readiness checklist for the **current stage and the next one only**. For each standard artifact or practice, search `work/` and `wiki/` for it. Name the gaps Socratically: the practice, why it matters, where it would live.

> "You're at MVP. Standard practice is to define how you'll measure success *before* launch: retention, activation, and what a false positive looks like. I don't see it in `work/product/`. Without it, early excitement reads as product-market fit. Shall I draft it?"

**Hard limit:** don't flag Launch or Scale artifacts before product-market fit. Too much process too early is the opposite failure.

---

## Step 2: Bottleneck inventory

Ask: **"What did you personally handle this week that came back, or that stalled because only you could do it?"** Add what the state pages show.

For each item, ask: *what happens to it if you're away for a week?* What stalls is a live bottleneck.

---

## Step 3: Systematize, delegate or keep

Give each item one disposition and the concrete move:

- **Systematize**: automate it. Name the artifact: a skill, a hook, a step in `/hello` or `/goodbye`, a template. "We could automate this" is not a move.
- **Delegate**: a person or a specialist does it. Name who, or create a task with an owner. When recurring depth has no specialist, say so. A new specialist is the founder's decision.
- **Keep**: it needs the founder's judgment. Say why (direction, pricing, customer relationships, values, accountability). Keep is a common and good answer, above all before launch.

**Before launch, track; don't force.** The founder should be in most loops. When an item needs live context, default to keep, with a note.

---

## Step 4: Argue against it

Take the exit criterion of the current stage and argue *against* the founder's reading:
- What evidence against it have we not looked for?
- Is the stage label honest? Are we calling the MVP done without evidence of product-market fit?
- For anything about scaling, hiring or expanding: does the 40% test pass (INSTRUCTIONS.md §10.3)? If not, flag premature scaling.
- Default-Alive: is the verdict honest, or are we avoiding the runway question?

---

## Step 5: Write it down

Update [`founder-attention.md`](../../../wiki/states/founder-attention.md), after the founder has seen the changes:
- §Bottleneck map: the dispositions
- §Startup stage, if it moved, and the top gap
- §Default-Alive verdict
- `last_refresh:`

Ask go or no-go for each new skill, hook or task. Create approved tasks with `/task`. Log it: `## [<TODAY>] edit | founder-attention: orchestration loop`.

---

## What NOT to do

- **Don't push the founder out of loops before launch.**
- **Don't flag artifacts of a later stage.**
- **Don't keep a second task list on the page.** It names workstreams and task IDs, nothing more.
- **Don't create a specialist, skill or hook on your own.**
- **Don't invent a Default-Alive number.** Without a documented runway it reads `[unconfirmed]: runway not documented`.
- **Don't run it every session.**

## Composition

- `/hello` Step 5.5 is the short version: one line on Default-Alive, plus the weekly flags.
- INSTRUCTIONS.md §10.3 is the gate before a single company-level bet.
- `/goodbye` records changes to the bottleneck map during the week.
