---
paths:
  - "work/product/scopes/*.md"
  - "work/product/specs/*.md"
---

# Product scopes say what and why, never how

This rule loads when a scope or a spec is read.

## 1. Who owns what

**The founder, acting as PM, owns "what" and "why":**
- the customer problem and the job to be done
- the business reason, commercial impact and size of the opportunity
- visible behavior, workflows and what the interface must do
- acceptance criteria a user can see (Given / When / Then)
- success metrics (activation, retention, conversion)

**Engineering owns "how":**
- database schema, indexes and migrations
- backend architecture and service boundaries
- API routes, payloads and formats
- caching, queues, rate limits and infrastructure
- code organization and algorithms

The people behind these roles are in the Team table of `COMPANY.md`. Without an engineer yet, the split still holds: a scope that prescribes the "how" cannot be judged on its outcome.

## 2. No technical implementation details

**Never add them to a scope.** A spec states behavior, data guarantees and contracts the user or another team can observe, and leaves the implementation to engineering. Strip these when a draft contains them:
- table definitions (`CREATE TABLE`, column types, foreign keys)
- internal API endpoints and JSON bodies
- caching strategies
- server and deployment details
- class definitions, function signatures, code

Say the requirement as experience, speed or a guarantee instead:
- "Search returns within 2 seconds on 50,000 records", not "use an index on…"
- "Users can filter companies by size and city", not "add where clauses on…"
- "Changes persist across sessions", not "store it in table…"

A read-only copy of a developers' spec (`source_of_truth: dev-repo` on its pointer) is exempt. Never edit it here.

## 3. Skeleton of a scope

```markdown
---
title: "<Capability>: product scope"
type: scope
created: YYYY-MM-DD
author: <founder>
technical_owner: <engineer, or "not yet named">
tags: [product, scope, <feature>]
---

# <Capability>: product scope

## 1. Problem and customer need
- Who has this problem?
- What does it cost them?
- Evidence: quotes from interviews, links to signals

## 2. Business value and outcome
- Primary outcome metric, with its target
- Why it moves revenue or retention
- Door type: one-way or two-way
- Out of scope: what we do not build now

## 3. Experience
- The journey from entry to value
- Key states: empty, loading, populated, error
- Tone of the copy

## 4. Acceptance criteria (Given / When / Then)
- The happy path
- Edge cases
- Failures we accept, and how they look

## 5. Measurement
- Which events are tracked?
- Which threshold counts as success, and which one stops the work?
```

A scope carries no `status:` field. Its state lives on its pointer in `wiki/pointers/`. `/pm-gate <path>` audits it.
