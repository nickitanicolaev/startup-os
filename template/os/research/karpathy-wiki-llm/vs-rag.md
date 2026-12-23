---
title: Wiki LLM vs RAG
type: comparison
created: 2026-05-13
source: karpathy-wiki-llm
tags: [wiki-llm, rag, comparison]
related: [methodology, primitive-ingest, primitive-query]
---

# Wiki LLM vs RAG

The single comparison that frames Karpathy's whole proposal. Public coverage often framed it as "Karpathy bypasses RAG" ([S6](sources.md#s6--venturebeat-coverage-secondary)). The reality is more nuanced — Wiki LLM is a different operating point with different trade-offs, not a strict replacement.

## What "RAG" means here

For grounding only — Wiki LLM is positioned against the practical RAG that most teams ship, not against the original Lewis et al. paper.

**Original RAG**: Lewis et al., 2020, *"Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks"* ([S5](sources.md#s5--lewis-et-al-retrieval-augmented-generation-background)). Combines a parametric seq2seq generator with a non-parametric dense vector index of Wikipedia, accessed via a neural retriever.

**Practical RAG (what Karpathy contrasts against)**: chunk your documents → embed the chunks → store in a vector DB → at query time, retrieve top-k chunks → stuff them into the LLM context → generate an answer. NotebookLM, ChatGPT file uploads, and most off-the-shelf "talk to your docs" products work this way.

## Karpathy's framing of the contrast

From [S1](sources.md#s1--karpathy-llm-wiki-gist-primary):

> "Most people's experience with LLMs and documents looks like RAG: you upload a collection of files, the LLM retrieves relevant chunks at query time, and generates an answer. This works, but the LLM is rediscovering knowledge from scratch on every question. There's no accumulation. Ask a subtle question that requires synthesizing five documents, and the LLM has to find and piece together the relevant fragments every time. Nothing is built up. NotebookLM, ChatGPT file uploads, and most RAG systems work this way."

The key word: *accumulation*. RAG doesn't accumulate; Wiki LLM does.

## The comparison table

| Dimension | RAG (practical) | Wiki LLM |
|---|---|---|
| **When retrieval happens** | At query time, every question | At ingest time, once per source |
| **Where the structured artifact lives** | Vector DB (opaque to humans) | Markdown files in a directory (browsable, editable) |
| **What gets optimized** | Chunk-relevance to the query | Wiki-coherence over time |
| **What "synthesis" means** | LLM stitches retrieved chunks live | Synthesis is a wiki page; written once, updated on new sources, read at query time |
| **Cross-references** | Implicit in chunk co-retrieval; lost between queries | Explicit, persisted in the wiki |
| **Contradictions** | Rediscovered (or missed) on each query | Flagged at ingest, resolved or annotated; persistent |
| **Scale ceiling** | Hundreds of thousands → millions of docs (vector index) | "Moderate scale" — Karpathy: ~100 sources, hundreds of pages ([S1](sources.md#s1--karpathy-llm-wiki-gist-primary)) |
| **Failure mode** | Retrieval misses the relevant chunk → hallucinated synthesis from incomplete context | Stale wiki — pages haven't been updated for a recent source |
| **Human role** | Passive consumer of answers | Active curator/reviewer; chooses sources, approves wiki edits, runs lint |
| **Auditability** | Hard — what did the model retrieve, why, and was it right? | Easy — git diff on the wiki shows exactly what changed and when |
| **Portability** | Vector DB locked to embedding model & infra | Plain markdown — open in any text editor, any LLM |
| **Setup cost** | Vector DB, embedding pipeline, retriever tuning | A directory, a schema doc, an LLM agent |
| **Per-query cost** | Retrieval + LLM inference | LLM inference only (reads cached wiki) |
| **Per-ingest cost** | Embedding the new doc | LLM reads + edits 10–15 pages — significantly more compute |
| **What you give up** | Up-front compute, persistent artifact, browsability | Sub-second response on millions of docs, search-index scale |

## Where Wiki LLM wins

- **Personal/research/team knowledge bases at moderate scale** — the use case Karpathy himself names ([S1](sources.md#s1--karpathy-llm-wiki-gist-primary))
- **Subtle synthesis questions** that require integrating multiple sources — RAG forces re-stitching every time; the wiki has the synthesis as a page
- **Auditability requirements** — every change to the knowledge has a git commit
- **Multi-LLM portability** — markdown is universal; any agent can read it
- **Long-lived domains** — research projects spanning months; the wiki *compounds*
- **Where the human wants to read the artifact**, not just the answers — the wiki is itself the deliverable

## Where RAG wins (or remains the only option)

These are not in [S1](sources.md#s1--karpathy-llm-wiki-gist-primary) — inferred from the structural properties of each approach:

- **Production search at scale** — millions of documents, sub-second queries; ingest cost of "edit 10–15 wiki pages per doc" is infeasible
- **High write velocity, low read velocity** — when documents arrive faster than they'd be queried, ingest cost dominates and RAG wins
- **Disposable / one-off queries** over a corpus you'll never query again — the wiki investment doesn't pay back
- **Domains where you don't want the LLM authoring synthesis** — RAG retrieves; you write the synthesis yourself
- **Compliance/legal contexts** where every answer must be traceable to specific source passages, not LLM-authored summaries

## "RAG-replacement" vs "RAG alternative"

Public coverage of [S1](sources.md#s1--karpathy-llm-wiki-gist-primary) often framed the contrast as bypass or replacement (e.g., [S6](sources.md#s6--venturebeat-coverage-secondary)'s headline: *"…architecture that bypasses RAG…"*).

Karpathy himself does not say "replaces RAG." He says it's *different*: the LLM "rediscovers knowledge from scratch on every question" with RAG vs. "incrementally builds and maintains a persistent wiki" with Wiki LLM. He notes the index-file approach "avoids the need for embedding-based RAG infrastructure" *at moderate scale* — which is a scope, not a universal claim.

The honest framing: Wiki LLM is a **different operating point** on the same problem (using LLMs with corpora). It pushes compute earlier (ingest-time) to make queries cheaper and answers richer. That trade is good for the use case Karpathy names; it's not free and not universal.

## A hybrid is plausible

[S1](sources.md#s1--karpathy-llm-wiki-gist-primary) hints at this: at large scale, the wiki itself wants a search index. [qmd](https://github.com/tobi/qmd) ([S7](sources.md#s7--community-implementations-reference-only)) — recommended by Karpathy — does hybrid BM25 + vector search over markdown files. So the production version of Wiki LLM is *itself* a kind of RAG over the wiki.

The interesting layering: raw sources → LLM-authored wiki → search/RAG over the wiki at query time. The LLM has done the synthesis work in advance; retrieval at query time is over a much smaller, cleaner, human-readable corpus.

## Related

- [methodology](methodology.md) — what Wiki LLM is
- [primitive-ingest](primitive-ingest.md) — where the ingest-time cost lives
- [primitive-query](primitive-query.md) — where the query-time payoff lives
- [memex-bush-1945](memex-bush-1945.md) — the older idea both approaches descend from
