---
title: Sources & bibliography
type: source
created: 2026-05-13
source: karpathy-wiki-llm
tags: [wiki-llm, memex, sources, bibliography]
---

# Sources

Every factual claim in this vault traces back here. Quotes are verbatim where indicated; paraphrases are not used as if quoting. Accessed-date is the same for all entries: **2026-05-13**.

---

## S1 — Karpathy, *llm-wiki* gist (PRIMARY)

- **Author**: Andrej Karpathy (@karpathy)
- **Title**: `llm-wiki.md`
- **Type**: GitHub gist
- **Published**: 2026-04-04
- **URL**: https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f
- **Accessed**: 2026-05-13
- **Status at access**: 5,000+ stars, 5,000+ forks, 100+ comments
- **Why canonical**: This is Karpathy's own expanded write-up of the methodology, published one day after his original viral tweet. He explicitly calls it "an idea file" meant to be copy-pasted to an LLM agent. It is the longest first-person statement of the methodology that exists.

Key verbatim quotes used elsewhere in this vault:

> "Most people's experience with LLMs and documents looks like RAG: you upload a collection of files, the LLM retrieves relevant chunks at query time, and generates an answer. This works, but the LLM is rediscovering knowledge from scratch on every question. There's no accumulation."

> "Instead of just retrieving from raw documents at query time, the LLM **incrementally builds and maintains a persistent wiki** — a structured, interlinked collection of markdown files that sits between you and the raw sources."

> "The wiki is a persistent, compounding artifact."

> "You never (or rarely) write the wiki yourself — the LLM writes and maintains all of it. You're in charge of sourcing, exploration, and asking the right questions. The LLM does all the grunt work — the summarizing, cross-referencing, filing, and bookkeeping that makes a knowledge base actually useful over time."

> "Obsidian is the IDE; the LLM is the programmer; the wiki is the codebase."

> "The tedious part of maintaining a knowledge base is not the reading or the thinking — it's the bookkeeping. Updating cross-references, keeping summaries current, noting when new data contradicts old claims, maintaining consistency across dozens of pages. Humans abandon wikis because the maintenance burden grows faster than the value. LLMs don't get bored, don't forget to update a cross-reference, and can touch 15 files in one pass."

> "The idea is related in spirit to Vannevar Bush's Memex (1945) — a personal, curated knowledge store with associative trails between documents. Bush's vision was closer to this than to what the web became: private, actively curated, with the connections between documents as valuable as the documents themselves. The part he couldn't solve was who does the maintenance. The LLM handles that."

On Ingest:
> "You drop a new source into the raw collection and tell the LLM to process it. An example flow: the LLM reads the source, discusses key takeaways with you, writes a summary page in the wiki, updates the index, updates relevant entity and concept pages across the wiki, and appends an entry to the log. A single source might touch 10-15 wiki pages."

> "Personally I prefer to ingest sources one at a time and stay involved — I read the summaries, check the updates, and guide the LLM on what to emphasize. But you could also batch-ingest many sources at once with less supervision."

On Query:
> "You ask questions against the wiki. The LLM searches for relevant pages, reads them, and synthesizes an answer with citations. Answers can take different forms depending on the question — a markdown page, a comparison table, a slide deck (Marp), a chart (matplotlib), a canvas. The important insight: **good answers can be filed back into the wiki as new pages.**"

On Lint:
> "Periodically, ask the LLM to health-check the wiki. Look for: contradictions between pages, stale claims that newer sources have superseded, orphan pages with no inbound links, important concepts mentioned but lacking their own page, missing cross-references, data gaps that could be filled with a web search."

On scale:
> "This works surprisingly well at moderate scale (~100 sources, ~hundreds of pages) and avoids the need for embedding-based RAG infrastructure."

On the schema layer:
> "A document (e.g. CLAUDE.md for Claude Code or AGENTS.md for Codex) that tells the LLM how the wiki is structured, what the conventions are, and what workflows to follow when ingesting sources, answering questions, or maintaining the wiki. This is the key configuration file — it's what makes the LLM a disciplined wiki maintainer rather than a generic chatbot. You and the LLM co-evolve this over time as you figure out what works for your domain."

On `index.md` and `log.md`:
> "**index.md** is content-oriented. It's a catalog of everything in the wiki — each page listed with a link, a one-line summary, and optionally metadata like date or source count. Organized by category (entities, concepts, sources, etc.). The LLM updates it on every ingest."

> "**log.md** is chronological. It's an append-only record of what happened and when — ingests, queries, lint passes."

On version control:
> "The wiki is just a git repo of markdown files. You get version history, branching, and collaboration for free."

---

## S2 — Karpathy, *LLM Knowledge Bases* tweet (PRIMARY, partial access)

- **Author**: Andrej Karpathy (@karpathy)
- **Title**: "LLM Knowledge Bases" (no formal title; opening line of the tweet)
- **Type**: X/Twitter post
- **Published**: 2026-04-02 (UTC; widely discussed 2026-04-03)
- **URL**: https://x.com/karpathy/status/2039805659525644595
- **Access status**: X.com gates content via HTTP 402 to unauthenticated fetches. Full text not retrievable directly. Partial text available via secondary quotes.
- **Why included**: This is the original viral post that preceded [S1] by ~24h. The gist is Karpathy's own expansion of this tweet, so [S1] supersedes it for substantive content.

Partial verbatim opening (per multiple secondary sources quoting the tweet):
> "LLM Knowledge Bases. Something I'm finding very useful recently: using LLMs to build personal knowledge bases for various topics of research interest. In this way, a large fraction of my recent token throughput is going less into manipulating code, and more into manipulating [text continues]…"

Note: complete tweet text not independently verified at accessed-date. [unverified] for any quote attributed to the tweet beyond the opening above.

---

## S3 — Karpathy, *Farzapedia* follow-up tweet (PRIMARY, gated)

- **Author**: Andrej Karpathy (@karpathy)
- **Type**: X/Twitter post
- **Published**: 2026-04-04 or shortly after
- **URL**: https://x.com/karpathy/status/2040572272944324650
- **Access status**: Gated (HTTP 402)
- **Significance**: Karpathy points to "Farzapedia, personal wikipedia of Farza" as a community example following his Wiki LLM tweet. He praises it as a model of "personalization" — the memory artifact is "Explicit" rather than the opaque-AI-memory status quo.

Partial verbatim (per search-result snippet, not independently fetched):
> "Farzapedia, personal wikipedia of Farza, good example following my Wiki LLM tweet. I really like this approach to personalization in a number of ways, compared to 'status quo' of an AI that allegedly gets better the more you use it or something: 1. Explicit. The memory artifact…"

[unverified] for the full text past the snippet above.

---

## S4 — Bush, *As We May Think* (PRIMARY, archived)

- **Author**: Vannevar Bush
- **Title**: "As We May Think"
- **Publication**: *The Atlantic Monthly*, July 1945 (also abridged in *Life Magazine*, 1945-09-10)
- **URL** (HTML, sectioned): https://www.w3.org/History/1945/vbush/
- **URL** (PDF, MIT): https://web.mit.edu/sts.035/www/PDFs/think.pdf
- **URL** (PDF, Internet Archive): https://ia903406.us.archive.org/10/items/Vannevar_Bush_As_We_May_Think_Atlantic_Monthly_1945-07/Vannevar_Bush_As_We_May_Think_Atlantic_Monthly_1945-07.pdf
- **Accessed**: 2026-05-13 (W3C section 6 + section 7 fetched)
- **Why included**: The Memex original. Karpathy explicitly cites Bush in [S1].

Key verbatim quotes (from W3C sections 6–7):

> "A memex is a device in which an individual stores all his books, records, and communications, and which is mechanized so that it may be consulted with exceeding speed and flexibility."

> "It is an enlarged intimate supplement to his memory."

> "The human mind does not work that way. It operates by association."

> "Selection by association, rather than by indexing, may yet be mechanized."

> "One cannot hope thus to equal the speed and flexibility with which the mind follows an associative trail, but it should be possible to beat the mind decisively in regard to the permanence and clarity of the items resurrected from storage."

> "The process of tying two items together is the important thing."

> "Thus he goes, building a trail of many items."

> "Before him are the two items to be joined, projected onto adjacent viewing positions."

> "The user taps a single key, and the items are permanently joined."

> "Occasionally he inserts a comment of his own, either linking it into the main trail or joining it by a side trail to a particular item."

> "He inserts a page of longhand analysis of his own."

---

## S5 — Lewis et al., *Retrieval-Augmented Generation* (BACKGROUND)

- **Authors**: Patrick Lewis et al. (12 authors total)
- **Title**: "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks"
- **Publication**: NeurIPS 2020
- **arXiv**: https://arxiv.org/abs/2005.11401
- **PDF**: https://arxiv.org/pdf/2005.11401
- **First submitted**: 2020-05-22
- **Why included**: This is the canonical RAG reference — used in [vs-rag](vs-rag.md) only to anchor what "RAG-replacement" means. Not deep-researched.

Verbatim from abstract (per search-result summary):
> "RAG models use a pre-trained seq2seq transformer as parametric memory, and a dense vector index of Wikipedia as non-parametric memory, accessed with a pre-trained neural retriever."

---

## S6 — VentureBeat coverage (SECONDARY)

- **Outlet**: VentureBeat
- **Headline**: "Karpathy shares 'LLM Knowledge Base' architecture that bypasses RAG with an evolving markdown library maintained by AI"
- **URL**: https://venturebeat.com/data/karpathy-shares-llm-knowledge-base-architecture-that-bypasses-rag-with-an
- **Access status**: HTTP 429 at accessed-date (rate-limited); content visible only via search-result snippets
- **Why included**: Mainstream-tech reporting that frames the methodology as a "RAG bypass." Useful for confirming the public framing landed; not used for substantive claims since [S1] is the primary.

[unverified] for any direct quote attributed to this article.

---

## S7 — Community implementations (REFERENCE only)

These are open-source attempts at implementing the pattern. Not researched in depth — listed because the existence of multiple independent implementations within ~5 weeks of [S1] is itself signal that the pattern is reproducible.

- **Ar9av/obsidian-wiki** — https://github.com/Ar9av/obsidian-wiki — "Framework for AI agents to build and maintain an Obsidian wiki using Karpathy's LLM Wiki pattern"
- **kytmanov/obsidian-llm-wiki-local** — https://github.com/kytmanov/obsidian-llm-wiki-local — Local-first variant using Ollama
- **tobi/qmd** — https://github.com/tobi/qmd — Local search engine for markdown files (BM25 + vector + LLM re-rank), explicitly recommended in [S1] as the "obvious" CLI tool for scaling beyond ~100 sources

---

## Sources NOT used (and why)

- **Generic Obsidian tutorials** (TheToolNerd, MindStudio, Codersera, etc.) — fail the brief's hard-exclude on tutorials/marketing. Cited only when they happened to quote primary text I couldn't otherwise reach.
- **AI-hype Substack think-pieces** — fail the brief's hard-exclude on speculative think-pieces without primary-source grounding.
- **Vendor marketing** (Notion AI, Mem.ai, Reflect, Tana) — fail the brief's hard-exclude.
- **Karpathy podcast appearances** — none surfaced in 2026 timeframe discussing this specific methodology. His Lex Fridman appearance predates the gist.

## Coverage gaps acknowledged

- **Original tweet text** ([S2]) — full text not independently fetched; only opening sentence verified via secondary quotes. Substantive content captured via [S1] (the gist Karpathy himself wrote as a 1-day-later expansion).
- **Karpathy's contradictions over time** — none surfaced in research window (gist published 2026-04-04, accessed 2026-05-13, so only ~5 weeks of public discussion). The methodology has not yet been observed evolving.
- **Failure modes from Karpathy himself** — the gist does not enumerate failure modes. Failure modes in [primitive-ingest](primitive-ingest.md), [primitive-query](primitive-query.md), [primitive-lint](primitive-lint.md) are inferred from the methodology's structural properties, not quoted from Karpathy. Marked as inference where used.
