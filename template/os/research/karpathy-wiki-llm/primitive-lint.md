---
title: Lint — periodic health check on the wiki
type: primitive
created: 2026-05-13
source: karpathy-wiki-llm
tags: [wiki-llm, primitive, lint, maintenance]
related: [methodology, primitive-ingest, primitive-query, human-role]
---

# Lint

The operation that keeps the wiki healthy as it grows. Run periodically; catches problems that ingestion missed and surfaces gaps to fill.

## Definition (Karpathy's wording)

From [S1](sources.md#s1--karpathy-llm-wiki-gist-primary):

> "Periodically, ask the LLM to health-check the wiki. Look for: contradictions between pages, stale claims that newer sources have superseded, orphan pages with no inbound links, important concepts mentioned but lacking their own page, missing cross-references, data gaps that could be filled with a web search. The LLM is good at suggesting new questions to investigate and new sources to look for. This keeps the wiki healthy as it grows."

## What lint looks for

Karpathy's enumerated list ([S1](sources.md#s1--karpathy-llm-wiki-gist-primary)):

| Check | What it catches | Why it matters |
|---|---|---|
| **Contradictions between pages** | Page A says X; page B says not-X; neither acknowledges the other | Synthesis can't be trusted if pages disagree silently |
| **Stale claims** | Page asserts something a newer source has superseded; page wasn't updated on ingest | Wiki becomes a record of *what you used to think*, not what you think now |
| **Orphan pages** | Page exists but no other page links to it | Either the page is junk and should be deleted, or other pages should link to it |
| **Missing concept pages** | Concept is mentioned across multiple pages but has no page of its own | Cross-references can't be built to a page that doesn't exist |
| **Missing cross-references** | Page A *should* link to page B but doesn't | Navigation breaks; queries miss relevant context |
| **Data gaps** | Wiki implies a question but doesn't answer it; web search could fill | Surfaces what the wiki doesn't know yet |

The last one is generative: lint doesn't just clean up — it proposes what to *do next*, including new questions and new sources to seek out.

## What lint produces

Lint is a *report*, not a write. It surfaces problems and proposes fixes; the human approves which fixes to apply.

A typical lint output:
- N contradictions found, with page pairs and the conflicting claims
- M stale claims, with the source that supersedes them
- K orphan pages, with proposed link targets or "delete?" verdict
- J missing concept pages, with a proposed slug + which existing pages would link to them
- L missing cross-references, with the proposed link
- A list of "what we should investigate next" — generative

The human reviews; the LLM applies the approved subset; the changes get logged to `log.md`.

## Cadence

[S1](sources.md#s1--karpathy-llm-wiki-gist-primary) says "periodically" but doesn't pin a number. Reasonable cadences observed in practice:

- **Per-N-ingests** (e.g., after every 5 sources) — catches drift early
- **Per-time-interval** (e.g., weekly on a fixed day) — predictable; easy to schedule
- **On-demand** — when something feels off, or before a milestone (e.g., before sharing the wiki)
- **Pre-query** for high-stakes questions — lint the relevant subgraph before synthesizing

The schema doc (`CLAUDE.md` / `AGENTS.md`) should pin the cadence so it actually happens.

## Prompt patterns observed

[S1](sources.md#s1--karpathy-llm-wiki-gist-primary) doesn't publish lint prompts. The pattern community implementations ([S7](sources.md#s7--community-implementations-reference-only)) converge on:

```
Run a lint pass on wiki/. Report (do not modify) the following:
1. Contradictions: page pairs whose claims conflict. Quote both.
2. Stale claims: pages whose claims are superseded by ingests since {date or N entries
   back in log.md}. Show the page, the stale claim, the superseding source.
3. Orphan pages: pages with no inbound links. For each, propose: link from where, or delete?
4. Missing concept pages: concepts mentioned in 3+ pages without their own page.
5. Missing cross-references: page pairs that should link but don't.
6. Data gaps: questions the wiki implies but doesn't answer. Propose a web search or new source.

After the report, wait for me to approve which fixes to apply.
```

A useful refinement: scope the lint to a subgraph rather than the whole wiki, when the wiki is large.

## Failure modes (inferred — not enumerated by Karpathy)

| Mode | What happens | Mitigation |
|---|---|---|
| **False-positive contradictions** | LLM flags two pages as contradictory when they're discussing different aspects of the same thing | Human reviews; over time, schema specifies "what counts as a contradiction" |
| **Missed contradictions** | Real contradictions slip through because they're semantic (different framings of the same disagreement) | Multiple lint passes with different framings; human spot-checks |
| **Lint as deletion engine** | LLM aggressively recommends deleting orphan pages that are actually load-bearing | Human approves all deletions; "delete" never auto-applies |
| **Generative noise** | "Investigate next" suggestions are generic / shallow | Schema requires lint to ground suggestions in specific gaps in the wiki, not generic topic expansion |
| **Lint never runs** | Cadence isn't pinned; "periodically" means "never" | Schema doc pins cadence; consider a cron / GitHub Action |
| **Schema-violating lint** | Lint applies fixes that violate the schema (e.g., creates pages with non-conforming format) | Schema is read-first by every lint pass; lint output is schema-compliant |

## What lint does NOT do (per [S1](sources.md#s1--karpathy-llm-wiki-gist-primary))

- It does not auto-correct. It reports; the human approves.
- It does not run during ingest. Ingest does its own work; lint catches what ingest missed *across* ingests.
- It does not edit `raw/`. Raw is immutable; lint's domain is `wiki/`.

## Open questions

- Should lint write its findings as a wiki page (`wiki/lint/{date}.md`) so the history of lints is itself part of the wiki? Karpathy doesn't say.
- How does lint scale? At ~1000 pages, reading the whole wiki is expensive. Subgraph linting helps; "lint diff vs. last lint" might help more.
- Can lint *de-bloat*? Pages grow with each ingest; over time they become unreadable. A "condense" lint mode is plausible but not in Karpathy's enumeration.

## Related

- [methodology](methodology.md) — overall pattern
- [primitive-ingest](primitive-ingest.md) — what lint catches up on
- [primitive-query](primitive-query.md) — query benefits from a clean wiki; lint keeps it clean
- [human-role](human-role.md) — lint is the most-explicit place where the human is the approver, not the editor
