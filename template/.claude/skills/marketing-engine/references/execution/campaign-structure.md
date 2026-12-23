# Execution Guide: Facebook Campaign Structure

For setting up Meta ad campaigns. This guide produces the exact campaign settings, ad set configuration, and ad-level setup based on the strategic brief.

---

## Core Principle

The campaign structure exists to let Facebook's AI find your audience. Your job is to give it the right creative, the right objective, and enough budget to learn. Then get out of the way.

---

## Campaign Objective Selection

The objective tells Facebook what kind of person to show your ad to. Pick wrong and you'll get the wrong people.

| Your Goal | Objective | Why |
|-----------|-----------|-----|
| Email signups / lead gen (conversion happens on YOUR page) | **Traffic** | Sends people to your landing page where you control the conversion |
| Lead form on Facebook itself | **Leads** | Use only if your form is inside Facebook (Lead Form ads) |
| Sales / purchases on your site | **Sales** | Only if pixel has 50+ conversion events per week to optimize against |
| Brand awareness / reach | **Awareness** | Almost never the right choice for direct response. Skip this. |

**Rule:** If you're sending people to a landing page where they fill out a form or buy, use Traffic. Switch to Sales only after your pixel has enough conversion data (50+ events/week) to optimize against.

---

## Campaign Structure

Start lean. One campaign. One ad set. Multiple creatives testing different angles/hooks.

```
CAMPAIGN (Daily Budget: set by user)
├── Bid Strategy: Highest Volume (let Facebook optimize)
├── Budget Type: Campaign Budget Optimization (CBO) = ON
│
└── AD SET 1 (Broad targeting)
    ├── Creative 1: [Angle A, Hook variation 1]
    ├── Creative 2: [Angle B, Hook variation 1]
    └── Creative 3: [Angle C, Hook variation 1]
```

**Why this structure:**
- CBO lets Facebook shift budget to the winning creative automatically
- One ad set = all budget concentrated = faster learning
- 2-3 creatives per ad set = enough variation to test without splitting budget too thin
- Each creative tests a DIFFERENT ANGLE (not just different images of the same message)

**When to expand:**
- After Round 1 data (see testing-plan.md), duplicate winning ad into a new ad set with a different audience
- Never run more than 3-4 ad sets per campaign at small budgets

---

## Ad Set Settings

### Targeting

The diagnostic determines your targeting approach:

**Problem Aware / Unaware audience (cold traffic):**
- Go BROAD. Age + gender + location. Minimal interests.
- Facebook's AI is better at finding your audience than you are at guessing interests.
- If you must add interests, pick 2-3 max that are BEHAVIORS not demographics.
- Good interests: specific books they'd read, specific people they'd follow, specific tools they'd use.
- Bad interests: broad categories like "fitness" or "business."

**Solution Aware / Product Aware audience (warmer):**
- Retargeting: website visitors, video viewers, page engagers
- Lookalike audiences based on your best customers or leads
- These audiences are smaller but higher intent

### Audience Size Guidelines
- Cold traffic interests: 500K-5M (sweet spot for most budgets)
- Lookalike audiences: 1-3% of source
- Retargeting: whatever size you have (even 1,000 is fine)

### Placements

Start with manual placements. Pick only:
- **Facebook Feed**
- **Instagram Feed**

Turn off everything else (Stories, Reels, Audience Network, Messenger). These can work, but they need different creatives. Test them separately later.

**Exception:** If the user specifically requested Reels or Stories format, include those placements.

### Other Ad Set Settings
- Conversion location: Website
- Optimization event: Link Clicks (switch to custom conversion after 50+ events)
- Attribution: 7-day click, 1-day view (default)
- Start date: next day at midnight (gives Facebook time to review)

---

## Ad-Level Settings

### For Each Creative:

**Ad Name:** `[Angle Name] - [Hook Type] - [Creative Format]`
Example: "Spinning Wheels - Specific Failure - Text Heavy"

**Identity:** Select the Facebook Page (must be active with posts)

**Format:** Single image or single video (not carousel for first test)

**Copy fields:**
- Primary text: paste the ad copy from Phase 4
- Headline: Title Case, under 40 characters (from Phase 4 output)
- Description: under 30 characters, intriguing (often hidden on mobile, don't put critical info here)

**CTA button selection:**

| Funnel Stage | CTA Button | Why |
|-------------|------------|-----|
| Lead gen (free offer) | **Learn More** | Non-threatening. Doesn't scare cold traffic. |
| Low-price purchase | **Get Offer** | Implies value without commitment |
| High-price purchase | **Learn More** | Still non-threatening at high price. Let the page sell. |
| Retargeting | **Sign Up** or **Get Offer** | They already know you. Be more direct. |

**Never use "Sign Up" for cold traffic.** It triggers the commitment defense before they know what they're getting.

**Other ad settings:**
- Advantage+ Creative: OFF (you want to control what people see)
- Tracking: Confirm pixel is selected and firing
- URL parameters: add UTM tags for tracking (utm_source=facebook&utm_medium=paid&utm_campaign=[campaign-name])

---

## Pixel & Tracking Checklist

Before launching, confirm:
- [ ] Meta Pixel is installed on the landing page
- [ ] Pixel is firing on page load (test with Meta Pixel Helper Chrome extension)
- [ ] Thank-you/confirmation page has a separate event (for conversion tracking)
- [ ] UTM parameters are set on the ad URL
- [ ] Landing page loads under 3 seconds on mobile

---

## Budget Guidelines

The budget must allow enough impressions to exit Facebook's learning phase.

| Daily Budget | What It Gets You | Minimum Test Duration |
|-------------|-----------------|----------------------|
| R50-R100/day | ~2,000-5,000 impressions/day. Slow learning. | 5-7 days |
| R100-R200/day | ~5,000-10,000 impressions/day. Solid for testing. | 3-5 days |
| R200-R500/day | ~10,000-25,000 impressions/day. Fast learning. | 2-3 days |

**Rule of thumb:** Budget enough for at least 50 link clicks before judging. If your CPC is R5, that's R250 minimum before you have enough data.

**Learning phase:** Facebook needs ~50 optimization events to exit learning. During learning, performance fluctuates. Do NOT judge results or make changes during this phase.

---

## Naming Conventions

Consistent naming makes reporting possible.

```
Campaign: [Brand] - [Objective] - [Test Round] - [Date]
Ad Set:   [Audience Type] - [Targeting Description]
Ad:       [Angle Name] - [Hook Type] - [Creative Format]
```

Example:
```
Campaign: Selfmade - Traffic - Test 1 - 2026-02-26
Ad Set:   Cold - Broad M25-44 SA
Ad:       Spinning Wheels - Specific Failure - Text Heavy
```

---

## Campaign Setup Template

Output this for the user:

```
CAMPAIGN SETUP
════════════════════════════════════

Campaign Name: [Brand] - Traffic - Test 1 - [Date]
Objective: Traffic
Budget: [User's daily budget] per day (CBO)
Bid Strategy: Highest Volume

AD SET
──────
Name: Cold - [Targeting description]
Location: [From diagnostic]
Age: [From diagnostic]
Gender: [From diagnostic]
Interests: [2-3 specific interests based on audience]
Audience Size: ~[estimate]
Placements: Facebook Feed + Instagram Feed
Optimization: Link Clicks
Start: [Tomorrow at midnight]

ADS (one per angle)
──────
[For each angle, list:]
Ad Name: [Angle] - [Hook Type] - [Creative Format]
Primary Text: [Reference to the ad copy]
Headline: [Title Case, under 40 chars]
Description: [Under 30 chars]
CTA: Learn More
URL: [Landing page + UTM parameters]
Advantage+ Creative: OFF

TRACKING
──────
Pixel: [Confirm installed]
UTM: utm_source=facebook&utm_medium=paid&utm_campaign=[campaign-name]

CRITICAL RULES
──────
- Do NOT touch the campaign for 48 hours after launch
- Do NOT edit ads during learning phase
- Every change resets learning and wastes budget
- See testing plan for optimization schedule
```
