# PM document workflow

**Every PM document has a place on two axes: altitude (from "why" down to "how exactly") and lifecycle (living reference or one-time deliverable).** This page is a map. The rules are in [wiki/AGENTS.md §7](../../wiki/AGENTS.md), and they win if the two disagree.

- **Altitude.** Each layer limits the one below it. Strategy limits the roadmap, a decision limits the scope, the scope limits the spec. Never specify what the scope deferred.
- **Lifecycle.** High layers are mostly references. Low layers are mostly deliverables.

## The ladder

| Layer | Answers | Lives in | What stays after `/validate` |
|---|---|---|---|
| 1. Vision | Why do we exist? | `work/product/reference/` | |
| 2. Strategy | How do we win? | `work/product/reference/` | |
| 3. Roadmap | In what order do we bet? | `work/product/reference/` | |
| 4. Opportunity | Is this problem real and worth it? | `wiki/signals/`, `work/product/deliverables/` | a signal page |
| 5. Decision | Which option, and why? | `wiki/decisions/` | the page itself, through §10.1 |
| 6. Scope | What is in, deferred, out? | `work/product/scopes/` | a decision page |
| 7. Spec | What exactly does it do? | `work/product/specs/` | a concept page |
| 8. Handoff | What does the builder need? | `work/product/deliverables/`, `type: handoff` | |

## From input to outcome

1. A call, meeting or number lands in `raw/`.
2. `/ingest` folds it into the wiki.
3. Frame the opportunity. Don't jump to a solution.
4. Decide the bet on a decision page, through the §10.1 cue card.
5. Write the scope, then `/register` it.
6. Write the spec for what is in scope, or cite the developers' own spec by path.
7. `/validate` when the founder signs off.
8. `/handoff`, with a task in the tracker.
9. What happened after the release comes back as new input.

## Scope and spec

- **A scope is the boundary.** It says what and why. **A spec is the behavior.** It says how the part in scope works.
- The founder owns the scope. The backend spec usually belongs to the developers, in the dev repo. A copy here is a snapshot that nobody edits.
- A scope never contains database schemas, API endpoints, server or cache settings, or class and function code. `/pm-gate` checks this. A pass is 60 of 100, or 80 with `--strict` at a stage gate, and a technical leak costs 30.

## Retiring

- Scope or spec: `/supersede` or `/kill`, never `/consumed`
- One-time deliverable: `/consumed` when it did its job
- Reference: keep it current, or `/supersede` it
