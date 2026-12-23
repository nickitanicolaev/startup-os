# Template: type: concept

**Folder**: `wiki/concepts/<subdomain>/<slug>.md` (subdomains: brand, product, operations, legal)
**Path depth**: 3 levels (raw refs use `../../../raw/...`)

## Authoring discipline

- Mark synthesis: start it with "(synthesized from ..." when you extract it from the founder's prose.
- Show tensions and open questions. Do not smooth over contested ground.
- `[unwritten: name]` is fine for a concept that should exist and does not yet.

## Template

```markdown
---
title: <Concept name>
type: concept
created: <YYYY-MM-DD>
sources_raw: [<raw paths>]
tags: [<brand|product|operations|legal>, <other tags>]
---

# <Concept name>

## TL;DR
<What this concept is and why it matters to the company (≤40 words; AGENTS.md Length budgets)>

## Definition
<A precise definition. If sources disagree, list the competing definitions.>

## Origin
<Where it first appears: meeting, decision, document or outside source>

## How it shows up here
<Who uses it, which decisions it shaped, which artifacts depend on it. Cite each.>

## Related concepts
<Sibling concepts, and which one replaced which>

## Tensions and open questions
<What is contested or undefined. Omit the section if nothing is.>

## Connections
- Related entities: [Person](../../entities/people/x.md)
- Related concepts: [Concept](../subdomain/z.md)
- Related decisions: [Decision](../../decisions/YYYY-MM-DD-slug.md)

## Sources

- [<filename>](../../../raw/...): <one-line note>
```
