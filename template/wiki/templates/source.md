# Template: type: source

**Folder**: `wiki/sources/<YYYY-MM-DD>-<slug>.md`
**Path depth**: 2 levels (raw refs use `../../raw/...`)
**File name**: the date is `source_date:`, when the raw artifact was made, not when this page was.

## Authoring discipline

- A meeting transcript gets a page in `wiki/meetings/`, not here.
- Any other raw file gets a source page when it deserves its own synthesis. Otherwise cite it from the pages it informs through `sources_raw:`.

## Frontmatter

- `source_date: <YYYY-MM-DD>`: required
- `source_type: pm-note | article | customer-call | voice-memo | chat-thread | external-snapshot`: required
- `provenance: extracted | inferred | ambiguous`: optional

## Template

```markdown
---
title: <Source title>
type: source
created: <YYYY-MM-DD>
source_date: <YYYY-MM-DD>
source_type: article
sources_raw: [<path under raw/>]
tags: [source, <domain>, <topic>]
---

# <Source title>

## TL;DR
<What the source is and what it adds to the wiki (≤40 words; AGENTS.md Length budgets)>

## Citation
- **Raw file**: [`raw/path/file.md`](../../raw/path/file.md)
- **Date**: <YYYY-MM-DD>
- **Author or origin**: <person, publication or context>

## Key claims
1. **<Claim>**: <one line with the supporting detail>

## Key quotes
> "<exact quote>"
> <who, and where in the source>

## Contradictions flagged
<What disagrees with the wiki today. Say it; never absorb it silently.>

## Extensions noted
<New concepts, entities or refinements this source brings>

## Connections
- Related entities, concepts, decisions, signals, meetings, phases

## Sources

- [<filename>](../../raw/...): <the source this page synthesizes>
```
