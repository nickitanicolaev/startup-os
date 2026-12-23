---
title: Human role — curator, not editor
type: methodology
created: 2026-05-13
source: karpathy-wiki-llm
tags: [wiki-llm, human-role, discipline, workflow]
related: [methodology, primitive-ingest, primitive-query, primitive-lint]
---

# Human role

The discipline that makes Wiki LLM work. The human owns four things; the LLM owns the rest.

## What Karpathy actually says

From [S1](sources.md#s1--karpathy-llm-wiki-gist-primary):

> "You never (or rarely) write the wiki yourself — the LLM writes and maintains all of it. You're in charge of sourcing, exploration, and asking the right questions. The LLM does all the grunt work — the summarizing, cross-referencing, filing, and bookkeeping that makes a knowledge base actually useful over time."

And:

> "The human's job is to curate sources, direct the analysis, ask good questions, and think about what it all means. The LLM's job is everything else."

Note: Karpathy does *not* call the human a "product manager" anywhere in [S1](sources.md#s1--karpathy-llm-wiki-gist-primary). The PM analogy is an apt extension — humans direct strategic intent, LLMs execute the bookkeeping — but read his actual phrasing first: "curator", "in charge of sourcing", "asking the right questions", "thinking about what it all means."

## The four human responsibilities

### 1. Choose what raw data flows in

Sourcing is the first and arguably most important human act. The wiki is downstream of the human's taste in sources — what to read, what to ignore, what to clip from a podcast.

Practical implications:
- Use a clipper (Karpathy mentions Obsidian Web Clipper in [S1](sources.md#s1--karpathy-llm-wiki-gist-primary)) to get sources into `raw/` cheaply
- Don't dump-and-pray — every source the human chooses to ingest is a vote about what matters
- Periodically prune `raw/` for things that turned out not to matter

What this is NOT: "find me sources." The human chooses sources. The LLM may *suggest* sources during lint (data gaps to fill), but the human decides whether to add them.

### 2. Direct the analysis

When ingesting, the human guides what the LLM should emphasize. Per [S1](sources.md#s1--karpathy-llm-wiki-gist-primary):

> "I read the summaries, check the updates, and guide the LLM on what to emphasize."

This is the highest-leverage human action per source. A passive ingest produces a competent summary; a guided ingest produces a summary that fits *this* wiki, with emphasis on what *this* researcher cares about.

### 3. Ask good questions

[Query](primitive-query.md) is human-initiated. The wiki doesn't surface its own questions — the human pushes on it.

This includes:
- Synthesis questions ("what's the through-line connecting X, Y, Z?")
- Comparison questions ("what do A and B disagree on?")
- Gap-finding questions ("what's missing here?") — these often inform what to ingest next
- Format requests ("show me this as a table" / "as slides")

### 4. Think about what it all means

The LLM produces summaries, syntheses, comparisons. None of that is the human's *understanding*. The wiki is a tool for the human's thinking — the human still has to think.

Karpathy's phrasing ([S1](sources.md#s1--karpathy-llm-wiki-gist-primary)): *"think about what it all means."*

This is also the discipline that prevents the wiki from becoming a substitute for thinking. A wiki you don't read or push back on is just compiled noise.

## What the human does NOT do

Three explicit non-actions:

### Never (or rarely) write wiki files by hand

Per [S1](sources.md#s1--karpathy-llm-wiki-gist-primary): *"You never (or rarely) write the wiki yourself."*

Why "rarely" not "never": occasionally a human wants to drop a quick note, make a manual correction, or add a longhand observation. That's allowed. But systematic editing breaks the pattern — if the human edits, the LLM needs to re-read the human's edits before its next pass, and they may conflict with the schema.

If the human keeps wanting to edit, that's a signal: the schema needs updating, the LLM needs better prompts, or the wiki structure isn't right.

### Never edit `raw/` files

`raw/` is immutable. Per [S1](sources.md#s1--karpathy-llm-wiki-gist-primary): *"These are immutable — the LLM reads from them but never modifies them. This is your source of truth."*

If a raw source needs correction (typo in a clipped article), correct it in the wiki layer with a note about the source's error. Don't mutate the source.

### Don't approve LLM edits without reading them

This is the discipline implicit in Karpathy's preference for supervised, one-source-at-a-time ingestion ([S1](sources.md#s1--karpathy-llm-wiki-gist-primary)):

> "Personally I prefer to ingest sources one at a time and stay involved — I read the summaries, check the updates, and guide the LLM on what to emphasize."

The wiki is only as good as the human's reading of it. Auto-approving 15-page diffs without reading defeats the purpose — the LLM might be drifting and you wouldn't know.

## Tooling implications of "human reads, LLM writes"

The split has direct tooling consequences.

### The wiki is a git repo

Per [S1](sources.md#s1--karpathy-llm-wiki-gist-primary): *"The wiki is just a git repo of markdown files. You get version history, branching, and collaboration for free."*

What this gives the human:
- **Audit trail** — every change is a commit; git log shows what the LLM did and when
- **Diff review** — `git diff` is the human's primary interface for "what did the LLM just do"
- **Rollback** — if a lint pass goes wrong, `git reset` undoes it
- **Branching** — try a controversial reorganization on a branch; merge if it works
- **Sync between machines** — push, pull, work from a laptop and a desktop on the same wiki

### Obsidian is the human's read interface

The human reads the wiki in Obsidian — graph view, backlinks, search, link-following — *not* in the agent's terminal output. The agent shows the diff; Obsidian shows the result in context.

The split:
- **Agent terminal**: write side. Conversation with the LLM. Approve/reject diffs.
- **Obsidian**: read side. Browse what was written. Follow links. See graph.

### The schema doc is the human's lever

The schema (`CLAUDE.md` / `AGENTS.md`) is the only file the human edits regularly. It's how the human pins the conventions, the workflows, and the discipline rules — including "don't edit the wiki by hand" and "supervise every ingest."

## Failure modes (inferred)

| Mode | What happens |
|---|---|
| **Silent approval** | Human approves diffs without reading; wiki drifts; trust erodes |
| **Direct editing** | Human edits wiki by hand; LLM next pass conflicts; schema breaks |
| **Source dumping** | Human dumps 100 sources at once; ingest noise overwhelms the wiki's coherence |
| **Question avoidance** | Human only ingests, never queries; wiki accumulates without compounding through use |
| **Wiki as substitute for thinking** | Human reads syntheses, never pushes back, treats the wiki as authoritative |
| **PM-as-coder regression** | Human starts wanting to write the wiki; signals schema problems but easier to just edit; cycle reinforces |

## The asymmetry that makes the pattern work

The human's bandwidth is the bottleneck for *thinking*; the LLM's bandwidth is the bottleneck for *bookkeeping*. Wiki LLM puts each on its strength: human reads, decides, asks, thinks; LLM writes, links, summarizes, syncs.

The discipline isn't about restricting the human — it's about not wasting the human's attention on tasks the LLM does better. The pattern degrades the moment the human starts doing LLM work, or the LLM starts doing human work.

## Related

- [methodology](methodology.md) — why this split exists
- [primitive-ingest](primitive-ingest.md) — where most of the human's per-source attention goes
- [primitive-lint](primitive-lint.md) — where the human approves cleanup decisions
- [memex-bush-1945](memex-bush-1945.md) — Bush's user did everything; Wiki LLM's human does much less
