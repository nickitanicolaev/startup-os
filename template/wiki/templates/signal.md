# Template: type: signal

**Folder**: `wiki/signals/<YYYY-MM-DD>-<slug>.md`
**Path depth**: 2 levels (raw refs use `../../raw/...`)
**File name**: the date is `surfaced:`, the day the signal was first observed.

## Authoring discipline (preserve the user's voice)

A signal is the user's voice, not the founder's judgment.

1. **Quote the user word for word** in §Quote, in the original language. A translation goes in parentheses after it. Paraphrase destroys the signal.
2. **Keep the founder's own Finding and Implication** word for word when they wrote one.
3. **Put synthesis in §Status**, and mark it.

## Frontmatter

- `severity: critical | high | medium | low`: required
- `signal_status: active | absorbed | superseded`: required
- `surfaced: <YYYY-MM-DD>`: required
- `reviewed: <YYYY-MM-DD>`: optional. Set it when the founder keeps an expired signal active; its clock restarts from this date.
- `source_type: meeting | chat | customer-call | founder-observation | external`

## Template

```markdown
---
title: <Short name of the finding>
type: signal
created: <YYYY-MM-DD>
surfaced: <YYYY-MM-DD>
severity: high
signal_status: active
source_type: customer-call
sources_raw: [<raw paths>]
tags: [<domain>, <other tags>]
---

# <Signal name>

## TL;DR
<What was observed, by whom, severity and status (≤40 words; AGENTS.md Length budgets)>

## Finding
<What was observed>

## Quote
<Direct quotes from the source>

## Implication
<What it means for the company>

## Status and how this is being acted on
<The decision page that captures it, the work that addresses it, or the newer signal that replaces it>

## Connections
- Related entities: [Person](../entities/people/x.md)
- Related concepts: [Concept](../concepts/subdomain/y.md)
- Related decisions: [Decision](../decisions/YYYY-MM-DD-slug.md)

## Sources

- [<filename>](../../raw/...): <one-line note>
```
