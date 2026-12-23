# PM craft

**PM craft is deciding what is worth building before you build it, and checking the outcome after you ship.** It is not ticket throughput, roadmap upkeep or passing on what stakeholders ask for. Marty Cagan calls that "product management theater" ([Cagan via Lenny 2023](https://www.lennysnewsletter.com/p/product-management-theater-marty)).

This page is the depth behind [INSTRUCTIONS.md §10.1](../../INSTRUCTIONS.md). It governs product decisions. [Founder craft](founder-craft.md) governs the company-level bets above it. A decision that is both runs both gates.

The canon was written for product organizations with several teams. Its primitives transfer to a founding team. Its machinery (the team of three, quarterly roadmap reviews, RICE by default) does not.

## Five primitives

Drawn from where Cagan, Doshi, Rachitsky, Torres, Perri and Gupta agree:

1. **PM craft is outcomes-first.** A commitment is incomplete without (a) a named outcome it serves and (b) a way to measure whether it moved the outcome. Per Melissa Perri's *Escape the Build Trap*: *"Definition of done should be based on actually achieving the outcomes you're targeting. It's not v1 of a release, but rather when you've iterated toward a solution that accomplishes what you've set out to accomplish."* ([Perri 2018](https://www.amazon.com/Escaping-Build-Trap-Effective-Management/dp/149197379X))

2. **Problem precedes solution.** Every decision doc, roadmap commitment, or spec must name the customer problem before naming the proposed solution. Cagan's canonical distinction: *"Bad teams ask 'What do stakeholders want?' Great teams ask 'What problems need solving?'"* ([Cagan via theproductheart 2022](https://www.theproductheart.com/p/marty-cagan-the-product-heart))

3. **Decisions are typed by reversibility.** One-way doors (irreversible — selling the company, public commitments, shutting down a workstream) get deliberation; two-way doors (reversible — launching a feature, trying a marketing channel, pricing change) get speed. Treating them the same is the dominant decision-quality failure ([Bezos 2015](https://www.cnbc.com/2018/11/19/jeff-bezos-simple-strategy-for-answering-amazons-hardest-questions--.html)). Bezos companion rule: *"Most decisions should probably be made with somewhere around 70 percent of the information you wish you had."*

4. **Effort is typed by leverage.** Shreyas Doshi's LNO framework: Leverage tasks (do excellently — strategic decisions, customer conversations, alignment docs) deserve disproportionate care; Neutral tasks deserve competent execution; Overhead tasks deserve speed ([Doshi 2020](https://coda.io/@shreyas/lno-framework)). The failure mode: spending Leverage-grade effort on Overhead tasks.

5. **In a founding team, invert the canon's time allocation.** Aakash Gupta's senior-PM weighting is >60% People / ~25% Process / ~15% Product ([Gupta 2024](https://www.aakashg.com/product-process-and-people/)). For a founder who is also the PM of a small team before product-market fit (PMF), this turns into roughly **70% Product / 20% Process / 10% People**. That split is our inference, not a cited figure. When canon advice assumes a team of three or a product org, surface the mismatch rather than applying it literally.

## Pre-commit gate

The depth behind the cue card in [INSTRUCTIONS.md §10.1](../../INSTRUCTIONS.md). Run before committing any decision doc, roadmap commitment, prioritization output, sprint plan, or PM judgment artifact. Pass = ship. Fail = revise or surface explicitly.

1. **Outcome named?** Does the artifact name the outcome it serves, in measurable terms? If no → revise.
2. **Problem before solution?** Does the artifact frame the customer problem before proposing the solution? If no → revise.
3. **Door type identified?** Is the decision tagged one-way (irreversible) or two-way (reversible)? Is the deliberation level matched to the door type? Two-way being treated like one-way → speed up. One-way being treated like two-way → slow down.
4. **Leverage tier identified?** L / N / O tag applied? Is the rigor matched to the tier? Overhead getting Leverage-grade analysis → cut. Leverage getting Overhead-grade analysis → escalate.
5. **Falsifiability surfaced?** What evidence would disprove the proposed view? If not surfaced → surface it. Per Saffo's "strong opinions, weakly held" — commit fast, then actively seek disconfirming evidence ([Saffo via Murphy 2010](https://www.skmurphy.com/blog/2010/08/16/paul-saffo-forecasting-is-strong-opinions-weakly-held/)).
6. **Elephant check.** Is there a concern the team is collectively avoiding? Pre-mortem mini-pass: imagine the decision failed — what was the unspoken reason? ([Doshi 2023](https://coda.io/@shreyas/pre-mortems))
7. **Founder-PM context fit.** Is the artifact assuming a team-of-three / org structure / process cadence (RICE-as-default, weekly roadmap reviews, P/Pr/Pe time allocation) that doesn't match the team's real size and stage? If yes → re-scope.
8. **Anti-pattern scan.** Is this artifact exhibiting one of the nine anti-patterns below? If yes → revise.

### How to use a failed check

Take a `pending` decision page, walk checks 1 to 7 and the anti-pattern scan, and write each failure into the page as a concrete change. Four failures come up most:
- **No outcome.** The page compares options and never says what the pick would unblock. A hold without a success condition never ends.
- **The wrong door.** A choice that can be undone gets weeks of analysis. Decide, name the fallback, move.
- **The silent elephant.** The option with the longest document is winning because it is the longest. Depth of work is not evidence.
- **A borrowed process.** A step needs a role the team doesn't have. Drop the step or name who does it.

## When not to run it

Skip the gate, or run a light version, for:
1. operations and infrastructure with no product bet
2. invoices and receipts
3. engineering work under a scope that already passed
4. mechanical wiki edits
5. execution of a decision that is already locked

Ask: "Does this commit the company to a customer-facing bet, a one-way door, or a priority for scarce founder time?" If not, skip it. The opposite failure is worse: never running the gate on real bets because everyone is busy shipping.

## Anti-patterns

| # | Anti-pattern | One-line description | Canonical source |
|---|---|---|---|
| 1 | Feature factory | Celebrating shipped features without measuring outcomes | [Dalmijn 2023](https://medium.com/@mdalmijn/widespread-product-management-anti-patterns-efa09207a24d) |
| 2 | Falling in love with the solution | Defending a proposed solution past the point evidence supports it | [Premier Agile 2023](https://premieragile.com/product-discovery-anti-patterns/) |
| 3 | Stakeholder-request-as-roadmap | Treating stakeholder asks as the product strategy | [Cagan via Lenny 2023](https://www.lennysnewsletter.com/p/product-management-theater-marty) |
| 4 | Output-as-success | Defining "done" as "shipped" rather than "outcome achieved" | [Perri 2018](https://www.amazon.com/Escaping-Build-Trap-Effective-Management/dp/149197379X) |
| 5 | Opinion-as-data | Using PM (or HiPPO) opinion in place of customer evidence | [Age-of-Product 2023](https://age-of-product.com/product-discovery-anti-patterns/) |
| 6 | Jira-ticket-PM | Measuring PM value by ticket throughput rather than business trajectory | [Doshi 2020](https://shreyasdoshi.com/good-product-managers-great-product-managers/) |
| 7 | Premature roadmap commitment | Committing to specific solutions before opportunities are validated | [Cagan via Lenny 2023](https://www.lennysnewsletter.com/p/product-management-theater-marty), [Torres 2021](https://www.producttalk.org/opportunity-solution-trees/) |
| 8 | Decision-doc bloat | Treating two-way-door decisions like one-way doors; exhaustive analysis on reversible choices | [Bezos via Cub Think Tank 2023](https://www.cubthinktank.com/posts/article-two-door) |
| 9 | Process-import error | Applying senior-PM-at-large-org practices (RICE-as-default, quarterly roadmap reviews, P/Pr/Pe time allocation) to a founder-PM in a small team before PMF | Synthesis ([Gupta 2024](https://www.aakashg.com/product-process-and-people/), [First Round 2020](https://review.firstround.com/when-to-hire-your-first-pm/)) |

The nine anti-patterns share one failure mode: **confusing motion with progress** — the PM does work (ships features, files tickets, writes decision docs, runs roadmap reviews), but the work isn't connected to a falsifiable outcome. The "outcomes > outputs" rule, if applied, falsifies most of the others at once.

## A founder who is also the PM

1. **Customer access is the load-bearing skill.** Teresa Torres asks for weekly customer contact ([Torres 2021](https://www.producttalk.org/opportunity-solution-trees/)). Without a PM team to delegate to, that applies harder. The common miss is a sales call that never becomes a signal page.
2. **Judgment over coordination.** With a few people, the constraint is the quality of the calls you make, not alignment.
3. **Speed over certainty, within reason.** Before PMF most commitments are provisional, so most doors swing both ways. Over-deliberating burns runway.
4. **Learning over output.** The question is "which opportunity is worth exploring next?", not "which feature ships next?" An opportunity tree helps more than a score.
5. **The wiki is the operating model.** Judgment that lives in one head drifts from week to week. Written and cited, it holds.

## Known limits

- The canon here comes largely from articles and interviews, not from the full books. When a decision turns on what an author exactly said, read the chapter first.
- Every 90 days, check whether the gate caught a real failure. If it caught none in three live decisions, it is decoration: change it.
