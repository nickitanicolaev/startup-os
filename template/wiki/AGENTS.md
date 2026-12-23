# wiki/ — schema

## 1. Identity

The company's memory: a wiki that an LLM agent writes and maintains, after Andrej Karpathy's LLM Wiki pattern. The founder curates raw sources and asks questions. The agent writes the pages.

The workspace contract is [`../AGENTS.md`](../AGENTS.md). This file is the schema of the wiki: page types, frontmatter, names, workflows and source policy. Most sessions need only the contract. Writing wiki pages (`/ingest`, `/lint`, manual edits) needs both.

---

## 2. Decisions pinned for this wiki

- **Schema home**: this file. `wiki/CLAUDE.md` imports it for Claude Code.
- **Scale**: up to a few hundred pages
- **Supervision**: the founder reviews every new or changed entity page
- **Links**: markdown links `[text](<relative path>)`, not wikilinks

---

## 3. Layout (with hard rules)

### Layout

```
wiki/
├── AGENTS.md                    # this file (CLAUDE.md imports it)
├── README.md                    # for human readers
├── index.md                     # catalog of every wiki page
├── log.md                       # operation log, newest entry first
├── entities/{people,companies,vendors}/
├── concepts/{brand,product,operations,legal}/
├── decisions/                   # YYYY-MM-DD-<slug>.md, date = raised; one page per decision
├── signals/                     # YYYY-MM-DD-<slug>.md, date = surfaced; one page per signal
├── meetings/                    # YYYY-MM-DD-<slug>-synthesis.md
├── phases/                      # phase-<N>-<slug>.md, what a phase taught us
├── overviews/                   # <domain>.md, one dashboard per domain
├── states/                      # 7 state pages: 6 per session, founder-attention weekly
├── sources/                     # YYYY-MM-DD-<slug>.md, one page per raw source that is not a meeting
├── synthesis/                   # <slug>.md, answers filed back by /query (NOT pointers)
├── pointers/                    # <slug>-status.md, stubs for work/ documents
└── templates/                   # one file per page type
```

### Hard rules

1. `raw/` is **immutable**. Never edit, rename or delete files there. Read freely. A hook enforces this.
2. `wiki/` is yours to write, **with the founder's review on every change**. The founder can also edit by hand.
3. Update `wiki/index.md` and add an entry to `wiki/log.md` on every operation that changes wiki content. This rule is the easiest one to let slip.
4. Cite sources explicitly (§9).
5. Never edit a page outside the scope of the current operation. If a page needs an edit, propose it.
6. In `wiki/states/`, §Current state, §Freshness and `last_refresh:` are rewritten by the `/hello` subagent. Don't edit them by hand. Edit the source they come from. One exception: the founder may edit §Current state of `active-blockers.md`.
7. **State pages are a cache, not knowledge.** They are re-derived at each refresh and are never a source of truth. The knowledge checks of `/lint` skip them. `active-tasks.md` is a view of the tracker, never a second task list.

---

## 4. Naming conventions

- Page files: `kebab-case.md`. Titles in `title:`: Title Case. Folders: lowercase plural.
- Internal links are relative. Links to raw files: `../../raw/...` from two-level pages, `../../../raw/...` from entity and concept pages.
- Date-prefixed names (`decisions/`, `signals/`, `meetings/`, `sources/`) use `YYYY-MM-DD`. The date means: raised, surfaced, meeting date, source date.

---

## 5. Frontmatter schema

Every wiki page MUST have:

```yaml
---
title: <Human Readable Title>
type: <type, see below>
created: <YYYY-MM-DD>
sources_raw: [<paths under raw/>, ...]
tags: [<tag>, ...]
---
```

**Fields per type.** The full reference is in each type's template (index: [`templates/README.md`](templates/README.md)). Summary:

| Type | Folder | Type-specific required fields |
|------|--------|-------------------------------|
| `entity-person` / `entity-company` / `entity-vendor` | `entities/{people,companies,vendors}/` | none |
| `concept` | `concepts/{subdomain}/` | none |
| `decision` | `decisions/` | `decision_status: pending\|resolved\|superseded`, `raised:`; on pending: a dated `decision_deadline:` and `default_if_no_decision:` (what happens if it passes undecided), optional `blocks:`; `/hello` flags a pending decision without both |
| `signal` | `signals/` | `severity:`, `signal_status: active\|absorbed\|superseded`, `surfaced:`, `source_type:`; optional `reviewed:` (restarts the expiry clock when the founder keeps an expired signal) |
| `meeting` | `meetings/` | `meeting_date:`, `participants:`, `format:`, `language:` |
| `phase` | `phases/` | `phase_status:`, `phase_number:`, `phase_window:` |
| `overview` | `overviews/` | `domain:` |
| `state` | `states/` | `state_kind:`, `last_refresh:`, `regen_trigger:`, `derived_from:` |
| `source` | `sources/` | `source_date:`, `source_type:`; optional `provenance:` |
| `synthesis` | `synthesis/` | `question:` (the founder's words), `sources_wiki:` |
| `pointer` | `pointers/` | `artifact_path:`, `artifact_status: in-progress\|validated\|archived`, `registered:`, and `validated:` at sign-off. Optional lifecycle fields: [`templates/pointer.md`](templates/pointer.md) |

Notes that cut across types:
- **No generic `status:` field.** Lifecycle lives in the type-specific fields. The state of a `work/` document lives only in its pointer's `artifact_status:`.
- **`founder-attention.md`** refreshes weekly, not per session, to keep the session start small.
- **`source_killed: <YYYY-MM-DD>`** marks a page whose `work/` document was killed while the page still states its facts as current. Clear it when the founder has reconciled them.
- Optional on any page: `last_updated:`, `provenance: extracted|inferred|ambiguous`.

---

## 6. Page templates by type

Templates live in `wiki/templates/<type>.md`, with the frontmatter and the authoring discipline of the type.

**Path depth**: 3 levels for entity and concept pages, 2 levels for everything else.

**To write a new page**: open the type's template, copy its block to the new path, fill it, and follow its discipline. **If you want to deviate from a template, propose a schema edit first.**

---

## 7. Workflows per operation

### Workflow primitives

Each has a skill in `.claude/skills/`. These rules bind whatever the skill says:
- **`/ingest`**: supervised, one source at a time. Discuss 3–5 takeaways and wait for the founder's emphasis before writing. Show the diff before applying.
- **`/query`**: filing an answer to `wiki/synthesis/<slug>.md` is offered, never forced.
- **`/lint`**: reports only. The founder approves the fixes. Weekly or after every 5 raw additions, whichever comes first. Log: `## [YYYY-MM-DD] lint | found N issues, fixed M`.

### Work-artifact lifecycle — register / validate / retire

**Distinct from `/ingest`**: `/ingest` is for `raw/` sources (captured from outside); this lifecycle is for `work/` documents (written by us). The two never overlap: a `work/` file is never ingested (circular), and a `raw/` source never gets a pointer.

The one rule: **from outside, `/ingest`. Written by us, author it in `work/`, register, validate.**

- **Where documents live**: `work/<domain>/<kind>/`.
  - Domains: `analysis`, `brand`, `finance`, `legal`, `marketing`, `operations`, `product`, `relations`, `research`, `sales`.
  - Kinds: `reference/` (living truth), `deliverables/` (one-time), `deliverables/done/` (consumed), `archived/` (replaced or dead).
  - Never a bare `.md` at the domain root, except its `README.md`. ALWAYS ask the founder "deliverable or reference?" before creating, with your own lean. The test: will it be kept current (reference), or does it drive one action (deliverable)?
  - `work/product/` also carries `scopes/` and `specs/`.
  - Exempt from the kind folders: `work/research/`.
- **`/register`** (a hook reminds you when a `work/` file is created): write `wiki/pointers/<slug>-status.md`. It describes and links, with **NO substantive claims** ("a draft exists at X", never "the conclusion of X is Y"). `register_pointer.py` writes the pointer, the index line, the log entry and the task. A new deliverable gets **one task gate** ("task + deadline, or none?"): tracker first, then a checkbox on the document.
- **`/validate <path>`** (only on explicit sign-off): set `artifact_status: validated` and the date. **Substantive conclusions enter the wiki ONLY here.** Add the key conclusions to the pointer, then write the durable residue (a decision page through the §10.1 gate, a concept page, or an overview row), citing the document. The residue is the locked fact, NOT the whole document. Set the task to done.
- **Retire: three dispositions, each a verb. The deciding question is "does a named successor replace it?"**
  - `/consumed`: succeeded, residue banked, no successor. Moves to `deliverables/done/`, the pointer stays `validated` with `consumed:`, the task stays done. Stops without a residue page; refuses reference documents, scopes and specs.
  - `/supersede <old> [<new>]`: replaced. Moves to `archived/`, the pointer becomes `archived` with a link to the successor, the task is cancelled.
  - `/kill`: abandoned or dead. Moves to `archived/` with `dead: true`; the facts of a validated document are reconciled with the founder first.

  All three propose first: every link follows the moved file, on every page type, after one batched approval. Link text, `wiki/log.md` and `archive/` stay untouched. Don't move the file and fix the links by hand.
- **`/handoff`**: a handoff is a `type:`, not a folder. It is born in its domain's `deliverables/` with `type: handoff`, and its pointer carries a `handoff` tag.
- **No pointer needed**: `work/research/`, a corpus cited through `sources_raw:`. A pointer on a folder's `README.md` covers every document under that folder.

**The load-bearing discipline**: the pointer stays descriptive-plus-link until validation. Absorbing draft claims early makes the wiki cite work-in-progress as settled fact — the failure this lifecycle exists to prevent.

### Specialists

Each specialist reads `wiki/overviews/<domain>.md` as its state when it starts, and the other overviews its brief names. If the overview is missing or malformed, it says so and stops. Update the overview, and the next launch picks it up. No agent file changes.

---

## 8. Cadence and discipline

- Lint weekly or after every 5 raw additions, whichever comes first.
- The founder reviews every operation that changes wiki content.
- Only the `/hello` subagent writes to `wiki/states/`, and only to the pages its sentinel lists. `tracker.py view --write` rebuilds the task table.
- If you want to break a rule here, propose a schema edit first. When a rule isn't working, raise it. When you repeat the same correction, write it down as a rule.

### What NOT to put in this file

- **Domain knowledge**: it goes in wiki pages. The schema is *how* to maintain the wiki, not *what* it contains.
- **Company facts**: they go in `COMPANY.md`.
- **Things that change every session**: they go in state pages.

Keep it under 500 lines. Don't describe the wiki you wish you had. Describe what you will actually follow.

---

## 9. Source policy

- **`sources_raw:`** lists paths under `raw/`. One exception: a research dossier in `work/research/` may appear there when it is the source of a concept page. A deliverable never does; it gets a pointer (§7).
- Cite inline in the body: `[(raw)](../../raw/...)`.
- Mark a claim that comes from the founder's head as `[unverified]` or `[provenance: inferred]`. Never invent a citation.
- Capture meetings and customer calls as they happen. A founder's note after the fact is fine for observations and decisions; a one-way door deserves a note in `raw/pm-notes/` on the day it is decided.
- Sourcing is by hand until someone decides otherwise. When `/lint` keeps finding questions the wiki can't answer, capture that channel as it happens.

---

## 10. Before a bulk move

1. Search for links into the folder from live pages before you archive it or replace paths.
2. After a scripted rewrite, spot-check the files that contain the links, not only the files they point to.

---

## 11. Related

- [`../AGENTS.md`](../AGENTS.md): workspace contract
- [`../os/design-notes.md`](../os/design-notes.md): why the rules are what they are
- [`templates/README.md`](templates/README.md): template index
