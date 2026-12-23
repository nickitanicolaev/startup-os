# Template: type: phase

**Folder**: `wiki/phases/phase-<N>-<slug>.md`
**Path depth**: 2 levels (raw refs use `../../raw/...`)

## Authoring discipline

- `/goodbye` adds §Retro when the phase closes. A phase that spans several sessions gets dated subsections; never overwrite one.
- §What shipped is the narrative record of the phase.
- For a pending phase, §Lessons learned holds what earlier phases taught that shapes this one.

## Frontmatter

- `phase_status: done | in-flight | pending`: required
- `phase_number: "<N>"`: required, as a string
- `phase_window: <start> to <end or TBD>`: required

## Template

```markdown
---
title: <Phase N: name>
type: phase
created: <YYYY-MM-DD>
phase_status: pending
phase_number: "<N>"
phase_window: <start> to TBD
sources_raw: [<raw paths, if any>]
tags: [phase, <domain>]
---

# <Phase name>

## TL;DR
<What the phase is, its state, its gate (≤40 words; AGENTS.md Length budgets)>

## Definition and window
<What this phase is, when it started, when it ended or should end>

## Goals and scope
<What it must achieve, what is in, what is out>

## What shipped
<Deliverables, features, decisions. Link task IDs and decision pages.>

## Lessons learned
<What worked, what did not, what to carry forward>

## Carry-forward
<What the next phase inherits, or what we measure at the gate>

## Retro
<Added when the phase closes>

### Wins
### Losses

## Connections
- Related decisions, signals and meetings in this window
- Adjacent phases: previous, next

## Sources

- [<filename>](../../raw/...): <one-line note>
```
