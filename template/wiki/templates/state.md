# Template: type: state

**Folder**: `wiki/states/<state-kind>.md`
**Path depth**: 2 levels (raw refs use `../../raw/...`)
**State pages**:
- `current-sprint.md`
- `pending-decisions.md`
- `active-blockers.md`
- `hot-signals.md`
- `active-tasks.md`
- `commitments.md`
- `founder-attention.md`

`/hello` refreshes the first six every session. `founder-attention.md` is a bottleneck map, refreshed once `last_refresh:` is 7 days old.

## Authoring discipline

- **The `/hello` subagent writes §Current state, §Freshness and `last_refresh:`** under its write allowlist. Do not edit them by hand.
- **Change the source instead**: the decision page, the signal page, the task. `/hello` derives the state from it.
- **`active-tasks.md` is a view of the tracker.** Change tasks with `tracker.py`; `tracker.py view --write` rebuilds the table.
- **`active-blockers.md` and `commitments.md` hold rows the founder dictates.** They have no other source.
- A refresh that fails is reported, never filled in from an older copy.
- Keep the headings and the table columns: `hello_digest.py` reads them by name.

## Frontmatter

- `state_kind: <sprint|decisions|blockers|signals|tasks|commitments|founder-attention>`: required
- `last_refresh: <YYYY-MM-DD>`: required
- `regen_trigger: "/hello"`: required
- `derived_from: [<wiki paths>]`: required

## Template

```markdown
---
title: <State name>
type: state
created: <YYYY-MM-DD>
state_kind: <kind>
last_refresh: <YYYY-MM-DD>
regen_trigger: "/hello"
derived_from: [<wiki paths>]
sources_raw: []
tags: [state, <kind>]
---

# <State name>

## TL;DR
<What this page tracks and its value now (≤40 words; AGENTS.md Length budgets)>

## Current state
<The data>

## Source of truth
<What this page derives from>

## Freshness
- **Snapshot**: <YYYY-MM-DD>

## Connections
- Pages this state aggregates, and overviews that read it

## Sources

- Usually none: a state page aggregates other wiki pages
```
