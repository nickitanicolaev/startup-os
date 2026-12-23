# Template: type: entity-vendor

**Folder**: `wiki/entities/vendors/<slug>.md`
**Path depth**: 3 levels (raw refs use `../../../raw/...`)

## Authoring discipline

Same as [entity-person](entity-person.md), with sections renamed for tools, APIs and services.
- Every price carries the date it was checked and its source.

## Template

```markdown
---
title: <Vendor name>
type: entity-vendor
created: <YYYY-MM-DD>
sources_raw: [<raw paths>]
tags: [<vendor category>, <pipeline stage or domain>]
---

# <Vendor name>

## TL;DR
<What the vendor is and its current status with us, 1-2 sentences (≤40 words; AGENTS.md Length budgets)>

## What it is and what it does
<Tool, API or service, pricing model, capabilities: what can be verified>

## How we use (or used) it
<Pipeline stage, integration shape, who owns it, current status>

## Adoption and deprecation history
<In date order: first evaluated, adopted, costs that surfaced, replaced. Cite a raw source for each turn.>

## Connections
- Related entities: [Person](../people/x.md) (the owner of the integration)
- Related concepts: [Concept](../../concepts/subdomain/y.md)
- Related decisions: [Decision](../../decisions/YYYY-MM-DD-slug.md)

## Sources

- [<filename>](../../../raw/...): <one-line note>
```
