# Execution Guide: Testing Plan

For structuring how to test, optimize, and scale Facebook ad campaigns. This guide produces a concrete testing schedule with decision rules based on data, not feelings.

---

## Core Principle

You are not launching an ad. You are launching a TEST. The goal of the first campaign is not profit. It is DATA. Which angle resonates? Which hook stops the scroll? Which creative format gets clicks?

Winners come from testing. Not from guessing right on the first try.

---

## Metrics That Matter

Set up these columns in Ads Manager before launching. Everything else is noise at the testing stage.

| Metric | What It Tells You | Where to Find It |
|--------|-------------------|------------------|
| **CTR (Link Click-Through Rate)** | Is the creative + hook working? | Ads Manager → Performance |
| **CPC (Cost Per Link Click)** | How expensive is each visitor? | Ads Manager → Performance |
| **CPM (Cost Per 1,000 Impressions)** | Is Facebook rewarding or punishing your ad? | Ads Manager → Performance |
| **Leads / Signups** | Is the landing page converting? | Pixel events or manual count |
| **Cost Per Lead (CPL)** | Bottom line: what does each lead cost? | Amount Spent ÷ Leads |
| **Amount Spent** | Total investment so far | Ads Manager → Performance |

---

## Benchmarks

These are starting benchmarks for South African / emerging market audiences. Adjust based on industry and offer.

| Metric | Strong | Acceptable | Concerning | Action Required |
|--------|--------|------------|------------|-----------------|
| **CTR** | 2%+ | 1.5-2% | 1-1.5% | Under 1% |
| **CPC** | Under R5 | R5-R10 | R10-R15 | Over R15 |
| **CPM** | Under R20 | R20-R30 | R30-R50 | Over R50 |
| **CPL** | Under R30 | R30-R80 | R80-R150 | Over R150 |

**Important:** These benchmarks assume a lead gen offer (free signup). For paid products, CPA targets depend on the product price and margins. The user must define their acceptable CPA.

---

## The 3-Round Testing Framework

### ROUND 1: Initial Test (Days 1-3)

**What you're testing:** Which ANGLE resonates with this audience.

**Setup:**
- 1 campaign, 1 ad set, 2-3 creatives
- Each creative = different angle (from Phase 3 angle mining)
- Same targeting across all creatives
- CBO on — let Facebook allocate budget to the winner

**Rules:**
- Do NOT touch the campaign for 48 hours minimum
- Do NOT edit copy, change images, adjust budget, or modify targeting
- Every edit resets the learning phase and wastes money
- Only intervene if: zero impressions after 24h (budget/billing issue) OR ad rejected

**What to look at after 48-72 hours:**
- Which creative has the highest CTR? That's your winning angle.
- Which creative has the lowest CPC? That's your most efficient hook.
- If CTR is under 1% across ALL creatives → the hooks are weak, not the targeting. Go back to Phase 3 and mine new angles.
- If CTR is above 1.5% but no leads → the landing page is the problem, not the ads.

**Decision matrix after Round 1:**

| CTR | Leads | Diagnosis | Action |
|-----|-------|-----------|--------|
| Above 1.5% | Yes | Winner found | Move to Round 2: optimize |
| Above 1.5% | No | Ad works, page doesn't | Fix landing page. Keep ads running. |
| 1-1.5% | Any | Decent but not great | Test new hooks on the same angles |
| Under 1% | Any | Hooks are weak | Kill campaign. Mine new angles. Relaunch. |

---

### ROUND 2: Optimization (Days 4-6)

**What you're testing:** Hook variations on your winning angle.

**Setup:**
- Kill the losing creatives (lowest CTR)
- Keep the winner running
- Create 2-3 NEW creatives using the SAME winning angle but different hooks
- Example: if "Spinning Wheels" won, write 3 new hooks for the Spinning Wheels angle using different hook methods (Specific Failure, Uncomfortable Comparison, Pattern Interrupt)

**What to look at:**
- Is the new hook beating the original? If yes, you found a stronger entry point.
- Is CPL going down? If yes, the optimization is working.
- Is frequency climbing above 2.0? Your audience is getting tired of seeing the same ad. Time to expand.

**Decision matrix after Round 2:**

| CPL Trend | CTR Trend | Action |
|-----------|-----------|--------|
| Improving | Stable/Up | Scale (move to Round 3) |
| Stable | Stable | Test one more round of hooks, then scale |
| Worsening | Dropping | Creative fatigue. New angles needed. |
| Never good | Never good | Offer or audience mismatch. Revisit diagnostic. |

---

### ROUND 3: Scale or Pivot (Days 7-10)

By now you either have a winner or you know what's not working.

**If you have a winner (profitable CPL for 3+ consecutive days):**

Scale using ONE of these methods:

**Vertical Scaling (increase budget):**
- Increase daily budget by 10-20% every 2-3 days
- Example: R100 → R120 → R144 → R173
- NEVER double the budget overnight (resets learning, spikes CPM)
- If performance dips after a budget increase, hold for 48h before judging

**Horizontal Scaling (expand reach):**
- Duplicate winning ad set into a new campaign
- Test a new audience: lookalike of your leads (1-3%)
- Test a new placement: add Instagram Stories or Reels (with adapted creative)
- Test a new geography if applicable

**If you don't have a winner after 3 rounds:**

| What Failed | Likely Cause | Fix |
|------------|-------------|-----|
| All hooks weak (CTR under 1%) | Angles don't match audience's conversation | Revisit Phase 1 diagnostic. Are you talking about what THEY care about? |
| Clicks but no conversions | Landing page disconnect | Does the page headline match the ad hook? Is the form too long? |
| High CPM (Facebook penalizing you) | Low engagement / relevance | Creative isn't stopping scrolls. Try a completely different format (text-heavy vs photo vs screenshot) |
| Good early, then died | Creative fatigue | Normal. Audiences burn out. Always have new creatives in pipeline. |

---

## Creative Refresh Schedule

Creatives have a shelf life. Plan for it.

| Daily Budget | Creative Lifespan | Refresh Cadence |
|-------------|-------------------|-----------------|
| R50-R150/day | 2-4 weeks | Prep new creatives by week 2 |
| R150-R500/day | 1-2 weeks | Always have 2-3 ready to swap in |
| R500+/day | 5-10 days | Continuous creative pipeline needed |

**Refresh means:** same angle, new hook + new creative format. You're not changing the strategy. You're giving the audience a fresh entry point into the same message.

---

## Testing Plan Template

Output this for the user:

```
TESTING PLAN
════════════════════════════════════

Total Test Budget: [Daily budget × 7 days]
Test Duration: 7-10 days (3 rounds)

ROUND 1: ANGLE TEST (Days 1-3)
──────
Budget: [Daily budget]/day
Creatives: [Number] (one per selected angle)
Targeting: [From campaign structure]
Success metric: CTR above 1.5%
Decision date: Day 3

  What to measure:
  - Highest CTR creative = winning angle
  - Lowest CPC creative = most efficient hook
  - If ALL under 1% CTR → kill and restart with new angles

ROUND 2: HOOK OPTIMIZATION (Days 4-6)
──────
Budget: Same
Action: Kill bottom performer. Add 2-3 new hooks for winning angle.
Success metric: CPL improving or stable
Decision date: Day 6

  What to measure:
  - Best hook variation for winning angle
  - Landing page conversion rate (clicks vs signups)
  - If clicks but no signups → fix landing page

ROUND 3: SCALE OR PIVOT (Days 7-10)
──────
If winner found:
  - Increase budget 20% on Day 7
  - Hold for 48h
  - If stable, increase again Day 9
  - Begin horizontal scaling (lookalike audiences)

If no winner:
  - Review diagnostic answers
  - Mine completely new angles
  - Test different creative formats
  - Consider offer adjustment

KEY BENCHMARKS
──────
CTR target: 1.5%+
CPC target: Under R[X]
CPL target: Under R[X]
Minimum data before judging: 50 link clicks per creative

THE 48-HOUR RULE
──────
Do not change anything for 48 hours after any edit.
Every change resets learning. Patience = cheaper leads.
```

---

## Troubleshooting Quick Reference

| Symptom | Diagnosis | Fix |
|---------|-----------|-----|
| Zero impressions | Budget/billing issue or ad rejected | Check payment method, check ad review status |
| High impressions, zero clicks | Hook isn't working | New hooks. The creative doesn't stop the scroll. |
| Clicks but no page loads | Page is slow or broken | Test page speed. Check URL. Fix mobile experience. |
| Page loads but no signups | Landing page mismatch | Headline must match ad hook. Simplify form. Add proof. |
| Good for 3 days then drops | Creative fatigue | Normal. Swap in fresh creative on the same angle. |
| CPM spiking | Facebook penalizing the ad | Low relevance score. Try new creative format entirely. |
| Great CTR, terrible CPL | Wrong audience or weak page | Clicks are curious but not qualified. Tighten targeting or fix page. |
