---
title: Ingest — raw source → structured wiki entries
type: primitive
created: 2026-05-13
source: karpathy-wiki-llm
tags: [wiki-llm, primitive, ingest]
related: [methodology, primitive-query, primitive-lint, human-role]
---

# Ingest

The operation that turns a new raw source into wiki updates. The most-used primitive — every new article, paper, podcast note, or screenshot triggers one.

## Definition (Karpathy's wording)

From [S1](sources.md#s1--karpathy-llm-wiki-gist-primary):

> "You drop a new source into the raw collection and tell the LLM to process it. An example flow: the LLM reads the source, discusses key takeaways with you, writes a summary page in the wiki, updates the index, updates relevant entity and concept pages across the wiki, and appends an entry to the log. A single source might touch 10-15 wiki pages."

## What ingestion produces, per source

Six discrete write operations — only the first is new content; the rest are updates that thread the new source into existing knowledge.

1. **A new summary page** in the wiki for this specific source — title, citation, key claims, quotes worth keeping
2. **An updated `index.md`** — the new page added under its category, with one-line summary
3. **Updates to existing entity pages** — every person, organization, place, or named thing in the source either gets its existing page updated or gets a new page created
4. **Updates to existing concept pages** — every key idea is either threaded into an existing concept page (with the new source cited) or seeds a new concept page
5. **Updates to comparison/synthesis pages** — if the source contradicts or extends a prior synthesis, those pages get updated and the contradiction noted
6. **An appended entry in `log.md`** — chronological record: `## [date] ingest | source title`

Karpathy's number: 10–15 wiki pages touched per source. This is the load-bearing claim about why LLMs are needed for this — humans don't update 10–15 files per source because it's tedious.

## Two operating modes

Karpathy distinguishes between supervised and batch ingestion ([S1](sources.md#s1--karpathy-llm-wiki-gist-primary)):

> "Personally I prefer to ingest sources one at a time and stay involved — I read the summaries, check the updates, and guide the LLM on what to emphasize. But you could also batch-ingest many sources at once with less supervision. It's up to you to develop the workflow that fits your style and document it in the schema for future sessions."

| Mode | When to use | Trade-off |
|---|---|---|
| **Supervised, one source at a time** (Karpathy's default) | Active research; new domain; quality matters more than volume | Slower; deeper trust in the wiki |
| **Batch, less supervision** | Backlog ingestion; well-known domain where the schema is mature | Faster; risks conformist summaries that miss what's actually novel |

The schema doc ([CLAUDE.md / AGENTS.md](methodology.md#the-three-layer-architecture)) is where the human pins which mode is in use, so future sessions don't drift.

## Prompt patterns observed in the wild

Karpathy doesn't publish his exact prompts in [S1](sources.md#s1--karpathy-llm-wiki-gist-primary); the operations are described abstractly. The pattern most community implementations ([S7](sources.md#s7--community-implementations-reference-only)) converge on for ingest:

```
Read the new source at {raw/path/to/file}.
Discuss the 3-5 most important takeaways with me before writing.
Once we agree on emphasis:
  1. Create or update wiki/sources/{slug}.md with a summary
  2. Identify every entity (person/org/place/thing) — update or create their pages
  3. Identify every concept — update or create their pages
  4. Update wiki/index.md
  5. Update any synthesis/comparison pages this source affects or contradicts
  6. Append a one-line entry to wiki/log.md
Show me the diff before applying. Flag any contradictions with existing pages.
```

Variations:
- Some implementations skip the discussion step for batch mode
- Some require the LLM to *propose* the entity/concept list before writing, for human approval
- Some defer the index update to a separate "consolidate" pass (cheaper context per ingest)

## Failure modes (inferred — not enumerated by Karpathy)

These are structural failure modes that follow from the design. [S1](sources.md#s1--karpathy-llm-wiki-gist-primary) does not list failure modes.

| Mode | What happens | Mitigation |
|---|---|---|
| **Conformist summaries** | LLM smooths over what's actually novel, fits the new source into existing frames it shouldn't | Discussion step before writing; explicit "what does this contradict?" prompt |
| **Schema drift** | Without a strong schema doc, page formats diverge across ingests; downstream lint passes flag everything | Pin schema early; treat schema edits as deliberate |
| **Context-window overflow at scale** | At ~hundreds of pages, the LLM can't fit the index + relevant pages + the new source in one context | Use a search tool (qmd) for retrieval into context; iterate over pages |
| **Silent contradictions** | LLM updates a page without flagging that the new source contradicts the old — synthesis quietly pivots | Schema requires contradiction-explicitness; lint catches missed ones |
| **Source-of-truth confusion** | LLM edits a `raw/` file by mistake (treats it as wiki) | Hard schema rule + filesystem permissions if possible |
| **Cross-reference rot** | Page A links to page B; page B gets renamed or deleted; A's link breaks | Lint pass catches; or use Obsidian's link-rename support |
| **Summary inflation** | Each ingest grows pages; pages become unreadable | Periodic prune-and-condense as a lint operation |

## Open questions

- How much of ingest can be automated end-to-end without quality decay? Karpathy's preference is supervised, but he allows batch — at what rate of decay does batch stop being acceptable?
- Does ingestion order matter? If sources A then B yield a different wiki than B then A, the wiki is path-dependent — that's a property worth understanding before making decisions from the wiki.
- How do you handle media types beyond text? [S1](sources.md#s1--karpathy-llm-wiki-gist-primary) notes images can be downloaded locally and viewed in a separate pass; audio, video, structured data are not addressed.

## Related

- [methodology](methodology.md) — overall pattern
- [primitive-query](primitive-query.md) — what you do once the wiki has things in it
- [primitive-lint](primitive-lint.md) — catches the failure modes above after the fact
- [human-role](human-role.md) — the discipline of staying in the loop on ingests
