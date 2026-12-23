# Template: type: synthesis

**Folder**: `wiki/synthesis/<slug>.md`
**Path depth**: 2 levels (raw refs use `../../raw/...`)
**File name**: describes the question or the finding, with no date.

## Authoring discipline

- Filed from a `/query` answer that will be useful again. The founder decides; `/query` only proposes.
- Cite every claim inline.
- Say what the wiki does not support yet.

## Which type is it?

- **Concept**: a pattern or term that recurs across sources
- **Source**: what one source contributed
- **Synthesis**: what the wiki says about a question
- **Overview**: the dashboard of a domain

A synthesis page cited in 5 or more places may deserve promotion to a concept at the next `/lint`.

## Frontmatter

- `question: <the founder's question, word for word>`: required
- `sources_wiki: [<wiki pages cited>]`: required

## Template

```markdown
---
title: <Question or finding>
type: synthesis
created: <YYYY-MM-DD>
question: <the founder's question, word for word>
sources_raw: []
sources_wiki: [<wiki pages cited>]
tags: [synthesis, <domain>, <topic>]
---

# <Synthesis title>

## TL;DR
<The answer (≤40 words; AGENTS.md Length budgets)>

## Question
<Word for word>

## Scope
<What was searched, what was left out, why>

## Finding
<The synthesis. Every claim links its page: "Users drop off at step 2 ([signal](../signals/YYYY-MM-DD-slug.md))." A comparison uses a table.>

## Limitations
<What is missing, which claims are unverified, which pages should exist>

## Connections
- Related entities, concepts, decisions, signals, meetings, phases

## Sources

**Wiki**:
- [<page>](../path/page.md): <what it contributed>

**Raw** (only when cited directly):
- [<filename>](../../raw/...): <one-line note>
```
