# Template: type: entity-company

**Folder**: `wiki/entities/companies/<slug>.md`
**Path depth**: 3 levels (raw refs use `../../../raw/...`)

## Authoring discipline

Same as [entity-person](entity-person.md), with sections renamed for organizations.

## Template

```markdown
---
title: <Company name>
type: entity-company
created: <YYYY-MM-DD>
sources_raw: [<raw paths>]
tags: [<sector>, <relationship type>]
---

# <Company name>

## TL;DR
<What the company is and its relationship to ours, 1-2 sentences (≤40 words; AGENTS.md Length budgets)>

## What they do
<Sector, products, market position: what can be verified>

## Relationship and competitive position
<Customer, competitor, partner, supplier, prospect or advisor organization, and where they fit in our market>

## Where they appear in our history
<Meetings, decisions and signals that mention them. Direct quotes when the wording matters.>

## Connections
- Related entities: [Person](../people/x.md), [Company](other.md), [Vendor](../vendors/y.md)
- Related concepts: [Concept](../../concepts/subdomain/y.md)
- Related decisions: [Decision](../../decisions/YYYY-MM-DD-slug.md)

## Sources

- [<filename>](../../../raw/...): <one-line note>
```
