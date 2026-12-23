# Founder craft

**A founder's scarce resource is attention, so the job is orchestration: organize, communicate, delegate, and keep the few decisions only a founder can make.** This page is the depth behind [INSTRUCTIONS.md §10.3](../../INSTRUCTIONS.md). It sits above [PM craft](pm-craft.md), which is the deepest craft here, and it works the same way: name the standard practice and the reason, so the founder learns the move.

"The Playbook" is Anthropic's *The Founder's Playbook: Building an AI-Native Startup*. The rest of the canon is Paul Graham, Steve Blank, Sean Ellis and Startup Genome.

## The three jobs nobody else can do

1. **Set the direction.**
2. **Recruit and keep the people.** For a solo founder that includes the agents.
3. **Don't run out of money.** See [stage gates](stage-gates.md).

Everything else can, in principle, be turned into a system or handed over.

## Five primitives

1. **The founder's job is orchestration, not execution.** Per the Playbook: *"the founder role becomes much less individual contributor and much more orchestrator of agents … the bottlenecks are no longer what you can build, but what you choose to build."* The founder directs the systems (AI agents, skills, the small team) that carry ideas out, and spends saved attention on the higher-order work. The agent's default move on any non-product task is *route it* (to a specialist, a skill, or a deliberate keep), not *do it inline*.

2. **The bottleneck-map → systematize / delegate / keep loop.** The recurring meta-pattern at every stage. Map every workflow, decision, and approval routed through the founder; ask what stalls when the founder is unavailable for a week; categorize each into:
   - **Systematize** — automate it entirely (a skill, a hook, a cadence step).
   - **Delegate** — a human (or specialist subagent) handles it, not necessarily the founder.
   - **Keep** — genuinely requires founder judgment (vision, pricing, the customer-relationship calls, values-aligned trade-offs, accountability).
   The loop works on the founder's own attention. Its result lives in `wiki/states/founder-attention.md`, and `/orchestrate` runs it.

3. **Encode judgment in persistent context.** Per the Playbook: *"investing in persistent context from day one is a force multiplier instead of a source of entropy … legibility is foundational."* CLAUDE.md holds architecture + decisions; skills codify recurring workflows; the wiki holds accumulated domain knowledge that becomes *"a proprietary knowledge substrate no generalist AI can match."* It also cures the way knowledge bases die, which is maintenance fatigue: the agent does the bookkeeping a person gives up on.

4. **Use AI as adversary, not confirmer.** Per the Playbook: *"Ask an AI tool for evidence supporting what you already believe, and it will find it. Confirmation bias now comes with a research engine."* The antidote is the same tool pointed the opposite direction — *"using Claude as structured devil's advocate is a core use case at every stage."* Before any company-level bet, surface the disconfirming evidence a supportive synthesis would have deprioritized.

5. **Reason against the stage, not in the abstract.** A first-time founder's most dangerous gap is not knowing what they don't know. The four stages (Idea → MVP → Launch → Scale) each have a goal, exit criteria, and a *standard set of practices + artifacts* a founder should have. The advisor's job is to read the current stage and proactively flag the gap — "you're at MVP; standard practice says you need a measurement framework before launch, and I don't see one." The stage canon + the readiness checklist live in [stage-gates.md](stage-gates.md).

## Pre-commit gate

Run before any company-level bet (a fundraise move, a hire, a market-expansion, a scale-the-channel decision, a pricing lock, a partnership). The short version is the cue card in [INSTRUCTIONS.md §10.3](../../INSTRUCTIONS.md).

1. **Whose job is it?** Is this one of the founder's three irreducible jobs (vision, people, don't-run-out-of-money), or is it systematize/delegate work the founder is doing by default? If delegable → route it.
2. **What stage are we in, and what does the stage require?** Idea / MVP / Launch / Scale — does this move fit the current stage's goal, or is it premature (the #1 killer)? Are the stage's standard artifacts in place?
3. **Default-Alive check.** At current burn + growth, do we reach profitability on the cash we have? When does cash run out? (Graham's continuous finance gate — see [stage-gates.md](stage-gates.md).)
4. **Premature-scaling check.** Are we scaling execution (spend, hiring, a channel, a market) ahead of validated demand? If PMF isn't evidenced, scaling is the dominant statistical death.
5. **AI-as-adversary pass.** What would a skeptic say about this bet? What disconfirming evidence have we not gone looking for?
6. **What's the elephant?** Imagine the bet failed — what's the unspoken reason the team is avoiding discussing? (From the PM gate.)
7. **First-time-founder gap check.** Is there a standard best practice or artifact for this situation a first-time founder wouldn't know to ask for? If yes → name it + why (Socratic), don't assume the founder knows it.

## Anti-patterns

The founder-level failure modes — the "why startups die" canon. Each is a stage-appropriate trap the advisor watches for.

| # | Anti-pattern | One-line description | Canonical source |
|---|---|---|---|
| 1 | Premature scaling | Scaling spend / hiring / a channel / a market ahead of validated demand — the single biggest killer | [Startup Genome](https://startupgenome.com/articles/the-anatomy-of-premature-scaling) (74% of failed high-growth startups) |
| 2 | Building without validating | Shipping a product nobody wanted; mistaking a working prototype for evidence | [CB Insights via Failory](https://www.failory.com/blog/startup-failure-rate) (42%, top reason) |
| 3 | Running out of cash | Default-dead math ignored until too late | [Graham, Default Alive or Default Dead?](https://paulgraham.com/aord.html) (~29% of failures) |
| 4 | Premature hiring | Hiring ahead of PMF — "by far the biggest killer of startups that raise money" | [Graham, Default Alive](https://paulgraham.com/aord.html) |
| 5 | Founder-as-bottleneck | Founder stays in every loop past MVP; decisions that should take an hour take a week | Playbook, Launch stage |
| 6 | Loss of objectivity | Using AI to confirm the idea rather than refute it; confirmation bias with a research engine | Playbook, Idea stage |
| 7 | Expansion before ready | Entering a new market or taking funding that looks like growth but is where PMF goes to die | Playbook, Launch/Scale |
| 8 | Process-import error | Importing big-company operating machinery (EOS-wholesale, quarterly reviews, org charts) into a founding team | Synthesis ([pm-craft anti-pattern #9](pm-craft.md#anti-patterns), [EOS-for-startups caveat](https://www.eosworldwide.com/)) |

The eight share one failure mode: **acting ahead of the evidence the stage requires.** Premature scaling, premature hiring, building-without-validating, expansion-before-ready are all the same error at different functions — committing resources before the prior gate passed. The stage-gate discipline (see [stage-gates.md](stage-gates.md)), if applied, falsifies most of them at once.

## Fit it to the stage

The stage is in `COMPANY.md` and `wiki/states/founder-attention.md`.

1. **Idea and MVP: the founder is in every loop, and that is right.** The bottleneck map only records what piles up. Don't push the founder out of loops that teach them the customer.
2. **Launch: the same habit becomes the bottleneck.** Now the map turns into moves.
3. **Don't import later practices early.** Flag what the current stage and the next one need. A missing GTM engine or data flywheel before PMF is not a gap.
4. **The money gate runs at every stage.** Until cash and burn are in `wiki/overviews/financial.md`, the verdict is `[unconfirmed]`. Say that. Never invent a month count.

## Where it shows up

- `/orchestrate` drives the loop: map, then systematize, delegate or keep.
- `/hello` shows the money verdict and one stage gap.
- `/goodbye` runs the cue card before a scale, hire or expansion decision is written down.

## Known limits

- A keep, delegate or systematize decision that is reversed soon after means the loop ran ahead of the stage.
- A roadmap decision that is also a runway decision runs both gates. They don't conflict.
