# Stage gates

**Four checks guard against the deaths that actually happen: scaling too early, building what nobody wants, and running out of cash.** Each one tells the founder whether the right to the next stage is earned, and it fires before money is committed. Part 2 lists what a founder should have at each stage, so the agent can point at what is missing.

The short version is the cue card in [INSTRUCTIONS.md §10.3](../../INSTRUCTIONS.md). The craft around it is [founder craft](founder-craft.md).

## Part 1 — The four gates

Each gate: *what it tests / what it gates / what fires it / what failure looks like.*

### Gate 1 — The Idea Maze (idea-stage gate)

- **Tests**: whether the founder has a "bird's-eye view of the idea maze" — the history, players, prior attempts, and dead bodies of the market — rather than pattern-matching a surface idea.
- **Gates**: entry into serious validation work (committing real time to customer discovery).
- **Fires when**: a new product direction or pivot is proposed.
- **Failure**: building in a market whose dead-ends you haven't mapped; rediscovering why prior attempts failed, the expensive way.
- **Source**: [Balaji Srinivasan / cdixon, The Idea Maze](https://cdixon.org/2013/08/04/the-idea-maze/) (a16z reportedly uses it to assess founders).

### Gate 2 — The Sean Ellis 40% test (PMF gate)

- **Tests**: product-market fit, operationally. Ask active users: *"How would you feel if you could no longer use this product?"* ≥40% answering "very disappointed" is the empirical PMF threshold.
- **Gates**: the transition from MVP to Launch — i.e., the right to scale acquisition. **No 40%-test evidence → no scaling.**
- **Fires when**: any decision to scale a channel, spend on CAC, or expand the market.
- **Failure**: mistaking early traction (founder's friends, an investor's portfolio, a Hacker News spike) for PMF and scaling on it; the spike fades by week six.
- **Source**: [Sean Ellis, the 40% test](https://en.wikipedia.org/wiki/Product-market_fit) (derived across 100+ startups); the Playbook names it as the MVP-stage litmus.

### Gate 3 — Default Alive / Default Dead (continuous finance gate)

- **Tests**: *"Assuming expenses constant and revenue growth as it's been, do you make it to profitability on the money you have left?"* If yes → default alive. If no → default dead.
- **Gates**: nothing single — it runs *continuously* (Graham's point is it's the decisive question for any company past ~8–9 months, checked every session, not at a milestone).
- **Fires when**: every session (`/hello` shows the one-line verdict); harder before any spend or hire.
- **Failure**: discovering you're default-dead too late to do anything but a panicked raise or shutdown.
- **Source**: [Paul Graham, Default Alive or Default Dead?](https://paulgraham.com/aord.html).
- **While cash and burn are unknown**: the verdict is `[unconfirmed]`. Name the missing numbers in `wiki/overviews/financial.md`; don't invent a month count.

### Gate 4 — The Customer-Development sequence (don't-scale-before-validation gate)

- **Tests**: whether validation is genuinely complete before the founder spends on growth. Blank's sequence — Customer Discovery → Validation → Creation → Company Building — puts a hard barrier: don't enter Creation (scaling acquisition) until Validation produced a repeatable, scalable motion.
- **Gates**: the spend/scale decision specifically.
- **Fires when**: any "let's scale outbound / turn on paid / hire a salesperson" decision.
- **Failure**: premature scaling — the #1 statistical killer (Startup Genome: 74%). Spending on CAC before unit economics work; scaling marketing before the product is ready.
- **Source**: [Steve Blank, Customer Development / The Four Steps to the Epiphany](https://en.wikipedia.org/wiki/Customer_development); [Startup Genome, Anatomy of Premature Scaling](https://startupgenome.com/articles/the-anatomy-of-premature-scaling).

### The statistical grounding (why these four)

- **Premature scaling** = #1 killer: 74% of failed high-growth startups (Startup Genome). Gates 2 + 4 defend against it.
- **No PMF / building what nobody wants** = #2: 42% of failures (CB Insights). Gates 1 + 2 defend against it.
- **Running out of cash** ≈ #3: ~29% of failures. Gate 3 defends against it.

The gates are chosen to be the live guardrails against the deaths that actually happen, not a comprehensive checklist.


## Part 2 — The stage-readiness checklist (the proactive gap-spotter)

For each stage: the standard artifacts + practices a founder should have, with the `work/`/`wiki/` location each would live in (so a gap-check is concrete, not vague). The advisor (`/hello` and `/orchestrate`) reads the current stage from `wiki/states/founder-attention.md` and surfaces what's missing — Socratically (name the practice + why).

> **Stage-scope discipline.** Only flag artifacts for the *current* stage and the immediate next one. Flagging Launch/Scale artifacts (GTM engine, compliance workstream, data flywheel) while a team is pre-PMF is process-import error ([founder-craft anti-pattern #8](founder-craft.md#anti-patterns)) — the opposite failure. The checklist is stage-scoped for exactly this reason.

### Idea stage — should have / be doing

- A **testable problem hypothesis** (specific: who, how often, how severely, what they do now) → `work/research/` or a `wiki/concepts/product/` problem framing.
- **Customer-discovery interviews** with the validated target profile (the Mom Test shape: ask about the last time they hit the problem, not hypothetical futures).
- A **competitive landscape** (direct / indirect / adjacent), with the strongest counterargument for each competitor surfaced (competitor-neglect antidote).
- A **structured devil's-advocate pass** on the idea (disconfirming evidence actively sought).
- **Exit criterion tracked**: problem-solution fit (real problem + solution addresses the *revealed* problem + enough signal to justify building).

### MVP stage — should have / be doing

- A **written architecture doc / CLAUDE.md** for the product codebase (persistent context; prevents agentic drift). It lives in the dev repo.
- A **defined scope doc** — what the MVP does, what it deliberately does NOT, and what user evidence would justify adding something → `work/product/`.
- A **measurement framework defined BEFORE launch** — retention benchmarks, activation criteria, Day-7/Day-30 targets, and a written definition of a *false positive* → `work/product/` or a `wiki/concepts/product/` page. (This is the most-commonly-missing MVP artifact.)
- A **first-pass security review** before any real user touches the app.
- **Exit criterion tracked**: genuine PMF evidence (retention + revenue + referral); the 40% test (Gate 2).

### Launch stage — should have / be doing

- A **bottleneck audit** of everything the founder personally handles, classified systematize/delegate/keep → `wiki/states/founder-attention.md` (the `/orchestrate` loop).
- **Lightweight repeatable PM processes** that run without founder intervention: a defined sprint cadence, a minimum spec template, a bug-triage decision tree, a weekly metrics brief pulling from real data → `work/product/` + the `/hello` and `/goodbye` rituals.
- **Security + compliance as a continuous workstream** (not a one-time project), oriented to the frameworks the target market requires.
- **Defensible unit economics** — CAC, LTV, payback period you can defend → `wiki/overviews/financial.md`.
- **Exit criterion tracked**: growth is channel-driven + repeatable; product handles production load; ops run without founder bottlenecks.

### Scale stage — should have / be doing

- A **real GTM function** (segmentation, messaging architecture, sales playbooks, investor-facing metrics narratives).
- A **data flywheel** (the behavioral fingerprint of your users; a moat a copycat can't recreate).
- **Workflow lock-in** (integrations + automations users build on top of you).
- **Org infrastructure** (hiring, payroll, accounting, legal operations) + governance/compliance for external scrutiny.
- **Exit criterion tracked**: company runs without founder running day-to-day; growth systematic + auditable; moat survives "if a funded incumbent copied you today, would users stay?"

## Known limits

- **The stage is set by judgment.** It is in `COMPANY.md` and `wiki/states/founder-attention.md`. A stage label that is wrong makes every flag wrong. Check it at each `/orchestrate` run.
- **The 40% test needs active users.** Before launch it has no data. Name it as the evidence that Launch will ask for, not as a failure today.
