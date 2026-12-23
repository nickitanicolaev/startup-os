---
title: Methodology — Wiki LLM core concept
type: methodology
created: 2026-05-13
source: karpathy-wiki-llm
tags: [wiki-llm, methodology, ide-analogy]
related: [primitive-ingest, primitive-query, primitive-lint, vs-rag, human-role, memex-bush-1945]
---

# Wiki LLM — core concept

A pattern for building personal knowledge bases where the LLM, not the human, owns the structured wiki. The human curates raw sources and asks questions; the LLM reads, summarizes, cross-references, and maintains the wiki as a persistent artifact that grows over time.

Originated by Andrej Karpathy in an X post on 2026-04-02 ([S2](sources.md#s2--karpathy-llm-knowledge-bases-tweet-primary-partial-access)), expanded the next day into a public gist titled `llm-wiki.md` ([S1](sources.md#s1--karpathy-llm-wiki-gist-primary)).

## The IDE analogy

Karpathy frames the workflow with a software-development analogy. From [S1](sources.md#s1--karpathy-llm-wiki-gist-primary):

> "I have the LLM agent open on one side and Obsidian open on the other. The LLM makes edits based on our conversation, and I browse the results in real time — following links, checking the graph view, reading the updated pages. Obsidian is the IDE; the LLM is the programmer; the wiki is the codebase."

| Software dev | Wiki LLM |
|---|---|
| IDE | Obsidian (or any markdown editor) |
| Programmer | LLM agent (Claude Code, Codex, OpenCode, Pi, etc.) |
| Codebase | The wiki — directory of interlinked markdown files |
| Source tarballs / data feeds | Raw sources (articles, PDFs, podcast notes, screenshots) |
| README + style guide + Makefile | The schema doc (`CLAUDE.md` / `AGENTS.md`) |
| Code review | Human reading wiki diffs in Obsidian |

A note on the human's role: Karpathy does not use the term "product manager" anywhere in [S1](sources.md#s1--karpathy-llm-wiki-gist-primary). He says: *"You're in charge of sourcing, exploration, and asking the right questions. The LLM does all the grunt work."* The "PM" framing PMs sometimes use is an apt extension — humans direct the strategic intent, LLMs execute the bookkeeping — but it's an extension, not Karpathy's wording. See [human-role](human-role.md).

## The core shift

Wiki LLM inverts the standard "RAG over your documents" workflow.

- **RAG**: human owns the wiki / knowledge base; LLM is a query engine that retrieves chunks at question-time.
- **Wiki LLM**: LLM owns the wiki; human is a curator who decides what raw material flows in and reviews what the LLM writes.

Karpathy's framing of why retrieval-only falls short ([S1](sources.md#s1--karpathy-llm-wiki-gist-primary)):

> "Most people's experience with LLMs and documents looks like RAG: you upload a collection of files, the LLM retrieves relevant chunks at query time, and generates an answer. This works, but the LLM is rediscovering knowledge from scratch on every question. There's no accumulation."

The Wiki LLM alternative:

> "Instead of just retrieving from raw documents at query time, the LLM **incrementally builds and maintains a persistent wiki** — a structured, interlinked collection of markdown files that sits between you and the raw sources."

Two consequences:
1. **Knowledge compounds.** Each ingested source updates 10–15 wiki pages, not just adds a chunk to an index. Cross-references, contradictions, and synthesis are computed once and persisted.
2. **The wiki is a readable artifact.** A human can open it, browse it, share it, fork it. RAG indices are not human-browsable in the same way.

See [vs-rag](vs-rag.md) for the full comparison.

## The three-layer architecture

From [S1](sources.md#s1--karpathy-llm-wiki-gist-primary):

```
raw/         ← human owns. Immutable. LLM reads, never writes.
wiki/        ← LLM owns. Structured markdown. Human reads, rarely writes.
schema/      ← Co-evolved. CLAUDE.md / AGENTS.md. Defines conventions.
```

**Raw sources** — *"your curated collection of source documents. Articles, papers, images, data files. These are immutable — the LLM reads from them but never modifies them. This is your source of truth."*

**The wiki** — *"a directory of LLM-generated markdown files. Summaries, entity pages, concept pages, comparisons, an overview, a synthesis. The LLM owns this layer entirely. It creates pages, updates them when new sources arrive, maintains cross-references, and keeps everything consistent. You read it; the LLM writes it."*

**The schema** — *"a document (e.g. CLAUDE.md for Claude Code or AGENTS.md for Codex) that tells the LLM how the wiki is structured, what the conventions are, and what workflows to follow when ingesting sources, answering questions, or maintaining the wiki. This is the key configuration file — it's what makes the LLM a disciplined wiki maintainer rather than a generic chatbot. You and the LLM co-evolve this over time."*

The schema is the highest-leverage artifact. Without it, the LLM behaves inconsistently across sessions. With it, the LLM is a *disciplined* maintainer.

## Two navigational files

`index.md` and `log.md` are operational scaffolding, not part of the three-layer architecture. They make the wiki navigable by both LLM and human.

- **`index.md`** — content-oriented catalog. Every page listed with link + one-line summary, organized by category. The LLM updates it on every ingest. When answering a query, the LLM reads the index *first* to find relevant pages. *"This works surprisingly well at moderate scale (~100 sources, ~hundreds of pages) and avoids the need for embedding-based RAG infrastructure."* ([S1](sources.md#s1--karpathy-llm-wiki-gist-primary))
- **`log.md`** — chronological. Append-only. Each entry: ingest, query, or lint pass. Karpathy suggests a parseable prefix like `## [2026-04-02] ingest | Article Title`, which makes simple unix tools (`grep "^## \[" log.md | tail -5`) sufficient for log inspection.

## The three operations

The whole system runs on three primitives. Each has its own page:

- **[Ingest](primitive-ingest.md)** — raw source enters. LLM reads it, writes a summary page, updates 10–15 existing pages, appends to the log.
- **[Query](primitive-query.md)** — human asks a question. LLM reads relevant wiki pages, synthesizes an answer with citations, optionally files the synthesis back as a new page.
- **[Lint](primitive-lint.md)** — periodic health check. LLM scans for contradictions, stale claims, orphan pages, missing cross-references, gaps to fill.

## Why it works

Karpathy's own diagnosis ([S1](sources.md#s1--karpathy-llm-wiki-gist-primary)):

> "The tedious part of maintaining a knowledge base is not the reading or the thinking — it's the bookkeeping. Updating cross-references, keeping summaries current, noting when new data contradicts old claims, maintaining consistency across dozens of pages. Humans abandon wikis because the maintenance burden grows faster than the value. LLMs don't get bored, don't forget to update a cross-reference, and can touch 15 files in one pass."

The economics are: maintenance cost approaches zero, so the wiki stays maintained, so the wiki stays valuable.

## What "moderate scale" actually means

Per [S1](sources.md#s1--karpathy-llm-wiki-gist-primary):
- Karpathy's own research wiki on a single topic: ~100 sources, "hundreds" of pages
- Reported elsewhere: ~400,000 words across ~100 articles (per secondary coverage; not directly verified in [S1])
- Index-file-based navigation works at this scale; beyond it, you want a real search index ([qmd](https://github.com/tobi/qmd) is recommended, see [S7](sources.md#s7--community-implementations-reference-only))

## What this is NOT

- **Not a product.** The gist is "intentionally abstract" per Karpathy — it describes a pattern, not an implementation. Multiple community implementations exist (see [S7](sources.md#s7--community-implementations-reference-only)) but Karpathy hasn't shipped one himself.
- **Not a replacement for RAG in all cases.** Best-suited for personal/small-team knowledge bases at moderate scale. Karpathy explicitly contrasts it with RAG; whether it *replaces* RAG at production-search scale is not claimed.
- **Not autonomous.** The human is in the loop — choosing sources, supervising ingests, reviewing edits. See [human-role](human-role.md).

## Origin and prior art

The pattern echoes Vannevar Bush's 1945 Memex concept ([memex-bush-1945](memex-bush-1945.md)). Karpathy explicitly cites Bush in [S1](sources.md#s1--karpathy-llm-wiki-gist-primary):

> "The idea is related in spirit to Vannevar Bush's Memex (1945) — a personal, curated knowledge store with associative trails between documents. Bush's vision was closer to this than to what the web became: private, actively curated, with the connections between documents as valuable as the documents themselves. The part he couldn't solve was who does the maintenance. The LLM handles that."
