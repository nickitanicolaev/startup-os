# Template: roadmap

**File**: `work/product/reference/roadmap-<version>.md`. A roadmap is living truth, so it is a `reference/` document and is never `/consumed`.
**Not a wiki page.** The wiki gets a [pointer](pointer.md).
**Internal only.** Partners and investors get a view derived for them, never this file.

## What a roadmap is here

An ordered chain of phases, each ending at a named gate. The order and the gates are the commitment. Dates are not.

**Dates.** No forward dates, with two exceptions:
- A deadline set from outside (a law, a partner, the runway) gets its date and its driver.
- At most one date commitment at a time, on a phase whose discovery is finished.

Past dates are always recorded, as `YYYY-MM-DD`.

## Status

- **✅ done**: the gate passed and the founder confirmed. Never inferred from commits or merges. Shipped is not done.
- **🟡 in progress**: work started and its owner confirmed.
- **🔴 paused or blocked**: always with its cause and date.
- **⬜ pending**: behind a named gate.

Every change of status carries a date and who confirmed it, and updates the spine, the phase heading and the "Last updated" line on the same day.

## Rules for a phase

- **Outcome first**: the customer or business result, never the artifact.
- **2 to 4 lines of prose**, then the gate. Task detail belongs in the tracker, specs in `work/product/specs/`.
- **The gate is a condition an outsider could check.** On the riskiest phases it has two sides: what passes and what kills.
- **Detail thins with distance.** NOW is full, NEXT is rough, LATER is a direction.
- **Ideas without a phase stay out.**
- **No unconfirmed numbers and no technical design.**

## Updates

- Same day: a change of status, a gate verdict, a change of scope or funding.
- At least monthly: check every status, and record the review even when nothing changed.
- Older than 3 months: presumed stale. Review it before you cite it.

## Template

```markdown
---
title: "Roadmap: <product> <version>"
type: roadmap
created: <YYYY-MM-DD>
last_updated: <YYYY-MM-DD>
sources_wiki: [<pages this roadmap leans on>]
tags: [roadmap]
---

# Roadmap: <product> <version>

**Vision:** <the world when this works, one line>
**This roadmap ends at one decision:** <the verdict the phases lead to>
**Owner:** <founder>
**Legend:** ✅ gate passed · 🟡 in progress · 🔴 paused (cause, date) · ⬜ pending

    Phase 1 <status> ──▶ Phase 2 <status> ──▶ Phase N <status>

_Last updated <YYYY-MM-DD>: <what changed and why>._

## Phase <N>: <plain name> <status> <NOW|NEXT|LATER>

<Outcome. Then status facts with dates, what is out, the top risk.>

**⟶ Gate to phase <N+1>:** <condition>. Kill condition: <condition or "TBD (founder)">.

## Done

- **Phase <N>: <name> ✅ <YYYY-MM-DD>**: <what the gate proved>

## Wiki references

- **Phase <N>:** [<page>](../../../wiki/...)
```
