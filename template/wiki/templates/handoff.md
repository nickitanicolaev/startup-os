# Template: handoff

**File**: `work/<domain>/deliverables/<YYYY-MM-DD>-<slug>.md`, where the domain is what the handoff is about. A handoff is a type (`type: handoff`), not a folder and not a file-name suffix.
**Not a wiki page.** The wiki gets a [pointer](pointer.md) with a `handoff` tag.

A handoff is a document the founder gives to someone who will build or act on it: an engineer, a designer, an accountant. They must be able to start without asking a question back.

## Lifecycle

1. Draft it in its domain folder and register it.
2. Audit it against this template with `/handoff audit`.
3. Validate it when it is ready to send.
4. Send it. Correct errors in place; validate again when a locked fact changes.

## Rules for the body

The AGENTS.md prose floor and length budgets apply, and:
- **The reader has no wiki access.** No `wiki/` links, no task IDs, no links to other `work/` files, no Sources section. State the fact instead of linking the page. Those links live on the pointer.
- **No unconfirmed numbers.** Mark a cost, price or metric nobody confirmed `TBD, do not cite`, or leave it out.
- **Every requirement can be built.** A field, endpoint or criterion that cannot be built as written is an open question. Say so.
- **Out of scope is written down.**
- **One owner and one deadline**, with the event that forces it.
- **References the builder can open are welcome**: design files, vendor API docs, paths in the product repo.

## Template

```markdown
---
title: <Deliverable>: handoff
type: handoff
created: <YYYY-MM-DD>
audience: <name (role)>
wiki_pointer: wiki/pointers/<slug>-status.md
tags: [handoff, <domain>]
---

# <Deliverable>: handoff

> **For:** <who> · **Status:** <draft / ready / delivered> · **Owner:** <who> · **Due:** <YYYY-MM-DD>

## TL;DR
<What to do, why now, the one hard constraint. Up to 5 lines.>

## 1. Context
<The least the reader needs, stated here>

## 2. Scope
### In scope
### Out of scope

## 3. Specification
<Fields, endpoints, layout, data. Unconfirmed numbers read "TBD, do not cite".>

## 4. Acceptance criteria
<How the reader knows it is done. Testable.>

## 5. Open questions
<What is unresolved, and who resolves it>

## References
<Design files, API docs and repo paths the reader can open>
```
