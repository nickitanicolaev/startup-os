# Template: type: entity-person

**Folder**: `wiki/entities/people/<slug>.md`
**Path depth**: 3 levels (raw refs use `../../../raw/...`)
**Variants**: `entity-company` (organizations) and `entity-vendor` (tools, APIs, services) share this structure with renamed sections.

## Authoring discipline

- Quote the founder's judgment and the user's voice word for word where the wording matters.
- Mark synthesis: start it with "(synthesized from ...". Never present an extracted reason as the founder's words.
- Keep only what the work needs. A person page holds professional context, not private life.

## Template

```markdown
---
title: <First Last, or First if the surname is unknown>
type: entity-person
created: <YYYY-MM-DD>
sources_raw: [<raw paths>]
tags: [<role>, <domain>]
---

# <Name>

## TL;DR
<Who they are and their relationship to the company, 1-2 sentences (≤40 words; AGENTS.md Length budgets)>

## Background
<Role, organization, expertise: what can be verified>

## Relationship to the company
<Founder, co-founder, advisor, customer, evaluator, vendor contact. The current arrangement: NDA, equity, working agreement.>

## Signal history
<What they said or did that matters, with citations. Prefer direct quotes.>

## Connections
- Related entities: [Person](other.md), [Company](../companies/x.md), [Vendor](../vendors/y.md)
- Related concepts: [Concept](../../concepts/subdomain/y.md) or `[unwritten: name]`
- Related decisions: [Decision](../../decisions/YYYY-MM-DD-slug.md)

## Sources

- [<filename>](../../../raw/...): <one-line note>
```
