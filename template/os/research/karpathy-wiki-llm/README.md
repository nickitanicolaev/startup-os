---
title: Karpathy Wiki LLM — research notes (MOC)
type: moc
created: 2026-05-13
source: karpathy-wiki-llm
tags: [wiki-llm, memex, moc, index]
---

# Karpathy's Wiki LLM / Memex methodology

A vault-ready research deliverable on Andrej Karpathy's "LLM Wiki" pattern — published as a tweet on **2026-04-02** and as a public gist (`llm-wiki.md`) on **2026-04-04** ([S1](sources.md#s1--karpathy-llm-wiki-gist-primary)). The pattern proposes that the LLM, not the human, owns and maintains a structured personal knowledge base. The human curates raw sources, asks questions, and reviews — never writes the wiki by hand.

This vault is itself an instance of what it describes: structured markdown, cross-linked, with a single source-of-truth bibliography in [sources.md](sources.md).

## TL;DR

- **Pattern**: Three layers — `raw/` (immutable sources), `wiki/` (LLM-authored, structured), schema doc (`CLAUDE.md`/`AGENTS.md`, co-evolved). Three operations — Ingest, Query, Lint.
- **Karpathy's own framing**: *"Obsidian is the IDE; the LLM is the programmer; the wiki is the codebase."* ([S1](sources.md#s1--karpathy-llm-wiki-gist-primary))
- **Why now**: Bush proposed the personal-knowledge-store idea in 1945. The piece he couldn't solve was *who does the maintenance*. The LLM is that piece. ([memex-bush-1945](memex-bush-1945.md))
- **Vs RAG**: RAG retrieves at query time and rediscovers knowledge each time. Wiki LLM compiles knowledge into a persistent, browsable wiki. Different operating point, not strict replacement. ([vs-rag](vs-rag.md))
- **Scale tested by Karpathy**: ~100 sources, hundreds of pages on a single research topic ([S1](sources.md#s1--karpathy-llm-wiki-gist-primary)).

## File map

| File | What it covers |
|---|---|
| [methodology](methodology.md) | Core concept; the IDE/programmer/codebase analogy; three-layer architecture; navigation; why it works |
| [primitive-ingest](primitive-ingest.md) | The Ingest operation; what it produces; supervised vs batch; failure modes |
| [primitive-query](primitive-query.md) | The Query operation; output shapes; the compounding insight (file answers back); failure modes |
| [primitive-lint](primitive-lint.md) | The Lint operation; the six checks Karpathy enumerates; cadence; failure modes |
| [memex-bush-1945](memex-bush-1945.md) | Vannevar Bush's 1945 Memex; what carries forward; what the LLM newly solves; lineage |
| [vs-rag](vs-rag.md) | The full comparison table; where each wins; why "RAG-replacement" is too strong |
| [human-role](human-role.md) | What the human owns (sourcing, direction, questions, thinking); what they don't (writing wiki, editing raw, blind approvals); tooling implications |
| [sources](sources.md) | Bibliography. Every quote in this vault traces back here. |

## Suggested reading order

Start with **methodology** for the shape of the thing.

1. [methodology](methodology.md) — the whole pattern, summarized
2. [memex-bush-1945](memex-bush-1945.md) — where the idea comes from (Bush) and what was missing for 80 years
3. [primitive-ingest](primitive-ingest.md) → [primitive-query](primitive-query.md) → [primitive-lint](primitive-lint.md) — the three operations, in dependency order
4. [vs-rag](vs-rag.md) — the contrast that makes the proposal interesting
5. [human-role](human-role.md) — the discipline that makes it work
6. [sources](sources.md) — verify any specific claim against the primary text

## What this vault is NOT

- **Not an implementation guide.** No code, no prompt scripts, no vault templates. The brief was research, not a working setup. Multiple community implementations exist ([S7](sources.md#s7--community-implementations-reference-only)) — pick one and adapt, or build your own.
- **Not a critique.** Per the brief, no editorializing on whether Wiki LLM beats RAG. The comparison in [vs-rag](vs-rag.md) is structural, not evaluative.
- **Not exhaustive on Karpathy's tweets.** X.com is gated to unauthenticated fetches (HTTP 402). The gist [S1](sources.md#s1--karpathy-llm-wiki-gist-primary) is Karpathy's own ~24h-later expansion of the original tweet, so it captures the substantive content. Tweets [S2](sources.md#s2--karpathy-llm-knowledge-bases-tweet-primary-partial-access) and [S3](sources.md#s3--karpathy-farzapedia-follow-up-tweet-primary-gated) are referenced but not fully fetched.

## Coverage gaps acknowledged

- Original tweet text (full) — see [S2](sources.md#s2--karpathy-llm-knowledge-bases-tweet-primary-partial-access)
- Karpathy's failure-mode enumeration — none in [S1](sources.md#s1--karpathy-llm-wiki-gist-primary). Failure modes in the primitive notes are inferred from structural properties; marked as inference where used.
- Methodology evolution over time — only ~5 weeks of public discussion at accessed-date (2026-05-13). Pattern hasn't been observed evolving yet.

## Provenance

- **Researched**: 2026-05-13
- **Researcher**: Claude (Opus 4.7), with PM oversight
- **Method**: WebSearch + WebFetch on primary sources (Karpathy gist, Bush essay archives, Lewis et al. arXiv); secondary sources used only where primary was gated
- **Citation discipline**: every factual claim cited inline with [S#] keys to [sources.md](sources.md); inferences explicitly marked
