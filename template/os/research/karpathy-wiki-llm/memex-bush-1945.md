---
title: Memex — Vannevar Bush, 1945
type: comparison
created: 2026-05-13
source: karpathy-wiki-llm
tags: [wiki-llm, memex, bush, history, prior-art]
related: [methodology, vs-rag, human-role]
---

# Memex (Bush, 1945)

The conceptual ancestor Karpathy explicitly cites. *"As We May Think"* by Vannevar Bush ([S4](sources.md#s4--bush-as-we-may-think-primary-archived)), published in *The Atlantic Monthly* in July 1945, proposed a personal knowledge device — the "memex" — that anticipated several core ideas of Wiki LLM by 80 years.

## What Bush actually proposed

From [S4](sources.md#s4--bush-as-we-may-think-primary-archived):

> "A memex is a device in which an individual stores all his books, records, and communications, and which is mechanized so that it may be consulted with exceeding speed and flexibility."

> "It is an enlarged intimate supplement to his memory."

It was a desk. Microfilm reels for storage. Multiple screen viewers. Electromechanical controls. A user sat at it and worked.

The technical prediction was wrong (microfilm is not how this turned out). The conceptual prediction was right: a personal, private, actively-curated knowledge store, where the connections between documents were as valuable as the documents themselves.

## The associative-trail concept

Bush's central insight was about how the human mind works — and how machines should match it ([S4](sources.md#s4--bush-as-we-may-think-primary-archived)):

> "The human mind does not work that way. It operates by association."

> "Selection by association, rather than by indexing, may yet be mechanized."

The "that way" refers to alphabetical indexing, the dominant retrieval mode of 1945. Bush argued that machines could and should support associative retrieval instead — following links between items the way a thinker follows associations between ideas.

The memex was the proposed mechanization of associative trails:

> "The process of tying two items together is the important thing."

> "Thus he goes, building a trail of many items."

> "Before him are the two items to be joined, projected onto adjacent viewing positions."

> "The user taps a single key, and the items are permanently joined."

The user could also annotate trails:

> "Occasionally he inserts a comment of his own, either linking it into the main trail or joining it by a side trail to a particular item."

> "He inserts a page of longhand analysis of his own."

## What carries forward to Wiki LLM

The conceptual core of Bush's vision survives almost intact:

| Bush 1945 | Wiki LLM |
|---|---|
| Personal | Personal — your own wiki, not a public service |
| Private | Private — local files; you control what flows in |
| Actively curated | Actively curated — the human picks raw sources |
| Connections-as-content | Connections-as-content — cross-references and the link graph are first-class |
| Associative not indexed | Both — Wiki LLM uses an index file *and* link-graph navigation |
| Mechanical augmentation of memory | LLM augmentation of memory — same goal, different machinery |

## What Bush didn't solve — and why it matters now

Karpathy's own framing of the gap ([S1](sources.md#s1--karpathy-llm-wiki-gist-primary)):

> "The idea is related in spirit to Vannevar Bush's Memex (1945) — a personal, curated knowledge store with associative trails between documents. Bush's vision was closer to this than to what the web became: private, actively curated, with the connections between documents as valuable as the documents themselves. **The part he couldn't solve was who does the maintenance. The LLM handles that.**"

Bush imagined a single user at a desk, manually building trails. He had no answer for:
- Who writes the summary pages?
- Who updates 15 cross-references when a new source arrives?
- Who notices that two trails contradict each other?
- Who keeps the system in sync with itself as it grows?

The answer in 1945 was *you*. That's why memex-style personal knowledge bases never scaled — the maintenance burden grew faster than the value.

The LLM is the missing piece. It doesn't tire. It can touch 15 files in one pass. It does the bookkeeping no human wants to do. See the parallel passage in [methodology — Why it works](methodology.md#why-it-works).

## What Bush got wrong (and what didn't carry forward)

Two technical predictions that didn't hold:

1. **Microfilm.** Bush spent significant ink on the storage technology — high-resolution microfilm, mechanical retrieval. None of that is how the future turned out. Markdown files in a git repo do the job.
2. **Hyperlinks as a missing primitive.** Bush had to invent the "trail" because hyperlinks didn't exist. The web (Berners-Lee, 1989) solved that — links between documents are now ambient. Wiki LLM inherits this: the LLM creates `[[wikilinks]]` or `[markdown links](path.md)` as ordinary writing operations.

And one conceptual prediction that didn't hold:

3. **The web as memex.** Bush imagined networks of memex users sharing trails. The web realized the connectivity but lost the curation: it became a public, ad-funded, indexed-not-associative information space. Doug Engelbart, who read [S4](sources.md#s4--bush-as-we-may-think-primary-archived) shortly after publication, was inspired to invent the mouse, the word processor, and hyperlinks — but those tools became consumer products before they became personal-knowledge tools. Wiki LLM is, in some sense, the *return* to Bush's original vision: private, curated, associative — but with the maintenance problem solved.

## The lineage: Bush → Engelbart → web → wiki LLM

A rough timeline of how the idea has surfaced:

- **1945** — Bush proposes the memex ([S4](sources.md#s4--bush-as-we-may-think-primary-archived))
- **1968** — Engelbart's "Mother of All Demos" — mouse, hypertext, collaborative editing — directly inspired by [S4](sources.md#s4--bush-as-we-may-think-primary-archived)
- **1989** — Berners-Lee invents the web; hyperlinks become public infrastructure
- **2001** — Wikipedia launches; first proof that crowd-curated wikis can scale
- **2020s** — Personal note-taking systems (Roam, Obsidian, Logseq) revive the personal-wiki idea; users still abandon them due to the maintenance problem Bush couldn't solve
- **2026** — Karpathy proposes Wiki LLM ([S1](sources.md#s1--karpathy-llm-wiki-gist-primary)); the LLM solves the maintenance problem

The pattern is: the conceptual vision is old; what's new in 2026 is that the missing piece — a tireless, capable maintainer — finally exists.

## Related

- [methodology](methodology.md) — what Wiki LLM actually is, with the Bush quote in context
- [vs-rag](vs-rag.md) — the contrast with the dominant alternative
- [human-role](human-role.md) — what the human still has to do (Bush's user did almost everything; Wiki LLM's human does much less)
