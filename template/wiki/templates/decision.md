# Template: type: decision

**Folder**: `wiki/decisions/<YYYY-MM-DD>-<slug>.md`
**Path depth**: 2 levels (raw refs use `../../raw/...`)
**File name**: the date is `raised:`, the day the decision first came up. It never changes, so the name survives every status.

## Authoring discipline (preserve the founder's judgment)

1. **Quote the founder's reasoning word for word**, above all the *because* of a recommendation.
2. **Mark synthesis**: "(synthesized from ..." or `provenance: inferred`. Never present an extracted reason as the founder's words.
3. **Keep the option letters** (A, B, C) once they are used. People refer back to them.

## Frontmatter

- `decision_status: pending | resolved | superseded`: required
- `raised: <YYYY-MM-DD>`: required
- `decision_deadline: <YYYY-MM-DD or a named event>`: expected on a pending decision. It drives the `/hello` aging flag.
- `default_if_no_decision: <one line>`: required on a pending decision with a dated deadline. It says what happens if the date passes, so `/hello` can say "default applies, confirm" instead of letting the decision drift.
- `blocks: [<task IDs, decision slugs or phases>]`: optional. What this decision holds up. A pending decision with no deadline and no `blocks` may not be a decision yet.

## Template

```markdown
---
title: <Short, action-oriented name>
type: decision
created: <YYYY-MM-DD>
raised: <YYYY-MM-DD>
decision_status: pending
decision_deadline:
default_if_no_decision:
blocks: []
sources_raw: [<raw paths>]
tags: [<domain>, <other tags>]
---

# <Decision name>

## TL;DR
<What is being decided, by whom, its state, and the recommended option while pending (≤40 words; AGENTS.md Length budgets)>

## Context
<Why this decision is needed, what triggered it, what is at stake, one-way or two-way door>

## Options considered
<A, B, C with one paragraph each>

## Recommended
<The option and the reason. Keep the founder's wording.>

## Blocking
<What stops this decision from being made or carried out>

## Outcome
<Resolved: what was decided and when. Pending: "PENDING". Superseded: link the successor.>

## Connections
- Related entities: [Person](../entities/people/x.md)
- Related concepts: [Concept](../concepts/subdomain/y.md)
- Related decisions: blocks, blocked by, supersedes [Decision](YYYY-MM-DD-slug.md)

## Sources

- [<filename>](../../raw/...): <one-line note>
```
