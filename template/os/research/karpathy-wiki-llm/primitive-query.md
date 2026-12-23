---
title: Query — read across the wiki, optionally file the answer back
type: primitive
created: 2026-05-13
source: karpathy-wiki-llm
tags: [wiki-llm, primitive, query]
related: [methodology, primitive-ingest, primitive-lint, vs-rag]
---

# Query

The operation that uses the wiki. A question goes in; a synthesized answer comes out. The non-obvious part: good answers are filed back into the wiki, so the act of querying compounds the knowledge base.

## Definition (Karpathy's wording)

From [S1](sources.md#s1--karpathy-llm-wiki-gist-primary):

> "You ask questions against the wiki. The LLM searches for relevant pages, reads them, and synthesizes an answer with citations. Answers can take different forms depending on the question — a markdown page, a comparison table, a slide deck (Marp), a chart (matplotlib), a canvas. The important insight: **good answers can be filed back into the wiki as new pages.** A comparison you asked for, an analysis, a connection you discovered — these are valuable and shouldn't disappear into chat history. This way your explorations compound in the knowledge base just like ingested sources do."

## What query produces

The output shape depends on the question. [S1](sources.md#s1--karpathy-llm-wiki-gist-primary) lists:

- A markdown page (the default)
- A comparison table
- A slide deck via Marp (markdown-based slides; Obsidian has a plugin)
- A chart via matplotlib
- A canvas (Obsidian's freeform 2D canvas)

The shape is chosen by the LLM based on the question. *"What's the through-line connecting X, Y, Z?"* yields a synthesis page. *"What do A and B disagree on?"* yields a comparison table.

## The compounding insight

This is the load-bearing claim of the query primitive: **answers should be filed back as wiki pages.**

The chat-history alternative — where the answer lives only in your conversation transcript — loses the synthesis. Next time you ask a related question, the LLM has to redo the work.

Filing the answer back means:
- Future queries can read the synthesis directly
- Future ingests can update the synthesis when new sources arrive
- Lint passes can flag the synthesis as stale
- You can hand the synthesis to a collaborator without sharing your chat history

## How navigation works

Per [S1](sources.md#s1--karpathy-llm-wiki-gist-primary), at moderate scale (~100 sources, hundreds of pages), the workflow is:

1. **Read `index.md`** — find candidate pages by category and one-line summary
2. **Drill into the candidates** — read the full pages
3. **Synthesize** — assemble an answer with citations to the pages you read
4. **(Optional) File the answer** — create or update a wiki page

This deliberately avoids embedding-based RAG infrastructure. The index file is a flat catalog the LLM can scan; that scan is enough until the wiki gets too big.

When the wiki outgrows index-scanning (Karpathy doesn't pin a number, but implies "well past hundreds of pages"), bring in a search tool. He recommends [qmd](https://github.com/tobi/qmd) ([S7](sources.md#s7--community-implementations-reference-only)) — local hybrid BM25/vector search with LLM re-ranking, available as both CLI and MCP server.

## Prompt patterns observed

[S1](sources.md#s1--karpathy-llm-wiki-gist-primary) doesn't publish prompts. The pattern community implementations ([S7](sources.md#s7--community-implementations-reference-only)) converge on:

```
Question: {your question}.
1. Read wiki/index.md to identify relevant pages.
2. Read those pages.
3. If you need more context, search wiki/ further.
4. Synthesize an answer with inline citations to wiki pages.
5. Propose: should this answer be filed back as a new wiki page? If yes, where?
   Show the proposed page; I'll approve or adjust.
```

For "shape" requests (table, slides, chart), the prompt explicitly names the format.

## Failure modes (inferred — not enumerated by Karpathy)

| Mode | What happens | Mitigation |
|---|---|---|
| **Index-blindness** | LLM reads only the pages it expected to find; misses a related page that didn't appear in the obvious category | Schema requires a search step beyond the index for non-trivial questions |
| **Stale-page synthesis** | LLM cites a page that hasn't been updated since a contradicting source was ingested | Schema requires checking `log.md` for recent ingests on the topic; lint catches over time |
| **Confabulated citations** | LLM cites a wiki page that doesn't exist or doesn't contain the cited claim | Verify citations programmatically; require quotes from the cited page |
| **Failure to file** | Good synthesis disappears into chat history because the LLM didn't propose to file it | Schema requires proposing a file-back step for any non-trivial answer |
| **Over-filing** | Every trivial question becomes a new wiki page; wiki bloats with low-value pages | Human judgment in approving file-backs; lint identifies orphan low-value pages |
| **Format mismatch** | LLM picks the wrong output shape (table when prose is needed, etc.) | Explicit format requests; trust the human to redirect |

## Open questions

- When should answers NOT be filed back? Quick lookups, one-off curiosity, factual questions whose answer is already in a single page — filing these is noise.
- Is there a difference between "synthesis pages" (LLM-authored, citing sources) and "concept pages" (organic from ingestion)? The gist treats the wiki uniformly; in practice these may want different schemas.
- How does the LLM know when it has enough context to answer vs. when it needs to ingest more? The query primitive sometimes ought to surface a missing-source recommendation, but [S1](sources.md#s1--karpathy-llm-wiki-gist-primary) treats this as a lint concern.

## Related

- [methodology](methodology.md) — overall pattern
- [primitive-ingest](primitive-ingest.md) — populates what query reads
- [primitive-lint](primitive-lint.md) — catches stale syntheses, missing pages, weak cross-references
- [vs-rag](vs-rag.md) — the contrast: query reads from a structured artifact, RAG reads from chunks
