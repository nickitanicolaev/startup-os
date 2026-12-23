# Template: type: overview

**Folder**: `wiki/overviews/<domain>.md`, one per domain
**Path depth**: 2 levels (raw refs use `../../raw/...`)

## Authoring discipline

An overview is what a specialist reads at launch.

1. **Mirror, do not extend.** §Active state reflects what is true now. New judgments go into a decision page first.
2. **Link widely.** An overview is a dashboard. The truth lives on the pages it links.
3. **Name the lag.** If the facts have moved since the last update, say so in the TL;DR.
4. **Mark what nobody confirmed** with `[unconfirmed]`. Specialists must not treat it as fact.

## Frontmatter

- `domain: <brand|design|financial|fundraise-ir|legal|marketing|operations|product|sales|team-coordination>`: required
- `lock_status: <free text>`: optional, for a domain with a locked direction

## Template

```markdown
---
title: <Domain> overview
type: overview
created: <YYYY-MM-DD>
domain: <domain>
sources_raw: []
tags: [overview, <domain>]
---

# <Domain> overview

## TL;DR
<What is locked, in flight and pending (≤40 words; AGENTS.md Length budgets)>

## Active state
<Status of every workstream and artifact in the domain>

## Stable principles (rarely changes)
<Conventions that survive across phases>

## Active concepts
## Active decisions
## Active signals
## Active phases / workstreams
<Links to the pages of this domain>

## Connections
- Related overviews, people and meetings

## Sources

- Usually none: an overview aggregates pages that cite raw/ themselves
```
