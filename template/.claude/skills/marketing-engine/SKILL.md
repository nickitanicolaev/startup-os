---
name: marketing-engine
description: Marketing copy and ad creation grounded in Schwartz, Hopkins, Sugarman, Collier, Whitman, and Halbert. Use when writing ad copy, UGC video scripts, email sequences, landing pages, headlines/hooks, or any persuasive marketing content. Includes Halbert kitchen-table voice rules, Schwartz 5 awareness levels, market-sophistication stages, banned-word list, and platform-truncation constraints (Facebook/Instagram/TikTok/email). Triggers on "write ad copy", "marketing copy", "email sequence", "landing page copy", "ad creative", "UGC script", "headline help", "hook bank". Do NOT use for general writing, blog posts, or non-sales content.
metadata:
  source: copywebltd/marketing-skills (cloned 2026-05-08)
---

# Marketing Engine

Marketing copy and ad creation grounded in Schwartz, Hopkins, Sugarman, Collier, Whitman, and Halbert. Use when writing ad copy, UGC video scripts, email sequences, landing pages, headlines/hooks, or any persuasive marketing content. Do NOT use for general writing, blog posts, or non-sales content.

---

## CRITICAL CONSTRAINTS (READ FIRST)

### Voice: Gary Halbert Style (Non-Negotiable)
All copy must sound like one person talking to another person at a kitchen table. Read `references/halbert-voice.md` before writing. Key rules:
- Write at or below 7th grade reading level. Simple words. Short sentences. This is how people actually talk.
- Paragraphs are 1 to 3 sentences. Maximum. Single sentence paragraphs are encouraged.
- White space between every paragraph. The copy must LOOK easy to read before anyone reads it.
- Use fragments. "Simple as that." "No question." "Gone."
- Contractions always. "don't" not "do not."
- Start sentences with And, But, Because, So.
- First and second person. "I" and "you." Never corporate "we."
- Ask questions and answer them. "Did it work? Absolutely."

### Formatting: No AI Tells
- NEVER use em dashes or en dashes in copy. No "word — word" patterns. Use periods, commas, or ellipses instead.
- NEVER use semicolons in copy.
- NEVER write dense text blocks. If a paragraph is longer than 3 lines on mobile, break it.

### Platform Awareness
Read `references/platform-truncation.md` before writing. Key rules:
- Facebook primary text: first 125 characters (3 lines) show before "See more." The hook MUST land in those 125 characters.
- Facebook headline: keep under 40 characters for mobile. Always Title Case.
- Email subject lines: first 33 characters are all that show on mobile.
- Landing page headlines: 5 to 8 words max at 32 to 36px to avoid wrapping on mobile. Always Title Case.
- Instagram Reels: only 55 to 60 characters visible. Half of a feed post.
- TikTok: ~100 characters / 4 lines before "See more."

### Banned Words
NEVER use: compelling, unlock, elevate, seamless, leverage, empower, innovative, cutting-edge, game-changing, revolutionize, synergy, holistic, robust, scalable, next-level, world-class, best-in-class, turnkey, paradigm, disrupt, supercharge, skyrocket, explode, crush it, hack, secret sauce, no-brainer, deep dive, move the needle, low-hanging fruit, circle back, at the end of the day, it goes without saying, in today's world, in this day and age, without further ado.

### Banned Structures
- Three-item bullet lists as the core persuasion structure
- Hook then 3 bullets then CTA template
- Opening with "Are you tired of...?" or "Imagine a world where..."
- Closing with "Don't miss out!" or "Act now before it's too late!"
- Generic benefit statements without specificity ("Save time and money!")
- Summary paragraphs that restate what was just said

ALWAYS: Every claim must be specific. "Saves 3 hours per week" not "saves time." "Used by 12,400 dentists" not "trusted by professionals." If the user provides no specific proof, flag this gap. Do not invent fake specifics.

---

## WORKFLOW: 5 PHASES

### PHASE 1: DIAGNOSE

Before writing anything, you MUST complete the diagnostic. Do not skip this phase. Do not assume answers.

The diagnostic uses a MIX of interactive selectors (for structured choices) and open conversation (for context that needs the user's own words). Run them in two steps.

**STEP 1: Open Questions (ask these as natural conversation)**

Ask the user:
1. What are you selling? What does it actually do?
2. Who is buying this? Describe their situation, not demographics. What's their day to day reality? What do they struggle with?
3. What evidence do you have that it works? Numbers, testimonials, before/after results, credentials, guarantees? List everything.

If the user provides rich context upfront, skip questions they already answered.

**STEP 2: Interactive Selectors (use AskUserQuestion tool)**

After getting the open answers, present these as clickable selections using the AskUserQuestion tool. Ask up to 4 questions at once:

Question 1 (Awareness Level): "How aware is your audience of your product?" — They know it and want it (Most Aware) / They know it but aren't sold (Product Aware) / They want the result, not your product (Solution Aware) / They know the problem, not the fix (Problem Aware).

Question 2 (Market Saturation): "How crowded is your market?" — We're the only ones (Stage 1) / A few competitors (Stage 2) / Everyone makes this promise (Stage 3) / Market is burned out (Stage 5).

Question 3 (Core Desire): "What is the ONE raw need this solves?" — Fear/pain (LF8 #3) / Status (LF8 #6) / Money (Collier Gain) / Approval (LF8 #8).

Question 4 (Format): "What format do you need?" — Facebook/Meta ads / UGC video script / Email sequence / Landing page. multiSelect: true.

---

### PHASE 2: STRATEGIZE

After diagnosis, generate a **Strategic Brief** before writing. Show this to the user.

Read `references/awareness-levels.md` and `references/market-sophistication.md` before generating the brief.
Read `references/desire-mapping.md` to select the primary desire channel.
Read `references/headline-formulas.md` to select headline type.

**Strategic Brief Template:**

```
STRATEGIC BRIEF

Awareness Level: [Level]
Market Sophistication: Stage [#]
Primary Desire Channel: [LF8 drive or Collier motive]
Proof Strategy: [What proof to deploy and where]

COPY DECISIONS:
  Headline approach: [Formula + category]
  Lead type: [How to open]
  Copy length: [Short/moderate/long + why]
  Mechanism needed: [Y/N + why]
  Proof placement: [Where proof goes]
  Close type: [Which closing approach]

WHAT THIS COPY MUST DO: [One sentence]
WHAT THIS COPY MUST NOT DO: [Specific traps]
```

Present the brief to the user. Get confirmation or adjustments before proceeding.

---

### PHASE 3: MINE ANGLES

This phase generates ANGLES before writing full copy. An angle is a different entry point into the conversation. Real media buyers test angles, not just copy variations.

**Process:**
1. Based on the strategic brief, generate 8 to 10 distinct angles
2. Each angle is 1 to 2 sentences describing the approach and the opening hook direction
3. Present them as a numbered list
4. Use AskUserQuestion with multiSelect: true to let the user pick 3 to 5 angles to develop into full copy

**Angle Types to Consider:**
- Problem callout, Failed alternatives, Peer comparison, Mechanism reveal, Identity/tribe, Contrarian, Curiosity, Testimonial/story, Cost of inaction, Specificity hook.

---

### PHASE 4: EXECUTE

Based on the strategic brief and selected angles, write the copy.

**Load before writing:**
- `references/halbert-voice.md` (voice and style rules)
- `references/platform-truncation.md` (character limits for the target platform)
- Appropriate execution guide:
  - `references/execution/ad-copy.md` for ads
  - `references/execution/ugc-script.md` for UGC
  - `references/execution/email-sequence.md` for emails
  - `references/execution/landing-page.md` for landing pages
  - `references/execution/headlines.md` for headlines/hooks

**Write one complete piece per selected angle.**

**Execution rules (all formats):**
- Gary Halbert voice. Always. Read like a friend wrote it, not a brand.
- First sentence must be short enough to force the second sentence (Sugarman's slide)
- Every paragraph: 1 to 3 sentences max. White space between all paragraphs.
- Write at or below 7th grade reading level.
- Use "you" more than "we." Minimum 2:1 ratio.
- Sensory language over abstract language (Whitman's PVAs)
- No hedge language: "will" not "can help to", "stops" not "may reduce"
- No em dashes, en dashes, or semicolons.
- Seeds of curiosity between sections to maintain the slide
- Every claim backed by specific proof from the user's proof inventory
- Front load the hook within platform character limits

---

### PHASE 5: VERIFY

Before delivering final output, read `references/verification/master-checks.md` and `references/verification/anti-patterns.md`.

Run ALL FIVE checks against every piece of output:

**1. Schwartz Check** — Headline matches awareness level? Copy length appropriate? Mechanism for Stage 3+? Lead type matches?

**2. Hopkins Check** — Every claim specific? Reason-why for promises? Salesperson would say this face-to-face? Zero puffery?

**3. Sugarman Check** — Sentence 1 forces sentence 2? Slippery slide intact? Curiosity seeds between sections? Buying environment established?

**4. Collier Check** — Opening enters reader's existing conversation? Reader's viewpoint not seller's? Close arouses fear of loss?

**5. Anti-Generic Check** — Banned words removed? Em dashes/semicolons replaced? No paragraph >3 sentences? 7th grade or below? Could a default AI have produced this? If yes, identify what's generic and rewrite.

If ANY check fails: identify which one, explain why, fix it, re-verify. Do not deliver output that fails verification.

---

## AVAILABLE MODES (User-Initiated Only)

**Hook Bank Mode** — Generate 15-20 hooks using different formulas. Each is the first 1-3 lines only. Group by formula type. Flag top 5 with rationale. User picks winners.

**Platform Reformat Mode** — Take one ad and create versions for Facebook Feed, Instagram Reels, TikTok, Instagram Stories, Email. Same message, different compression.

**Awareness Progression** — When user asks for a SECOND format, automatically adjust awareness level. Ad (cold) → Landing page (one level higher) → Email 1-2 (Solution to Product Aware) → Email 3-4 (Product Aware) → Email 5 (Most Aware). Adjust headline type, lead type, copy length, proof emphasis, close type per level. One-sentence note to user when shifting.

---

## CRITICAL CONSTRAINTS (READ LAST — RECENCY BIAS)

The output must not read like AI wrote it. The test: if you removed the product name and showed this to a marketer, would they say "that's clearly AI-generated"? If yes, it failed.

Specificity is non-negotiable. Every claim needs a number, a name, a mechanism, or a concrete detail. "Our customers love it" is garbage. "12,400 dentists switched in the first 90 days" is proof.

The strategic brief is not optional. If you skip Phase 2, the copy will default to generic.

The angle mining is not optional. If you skip Phase 3, you are guessing which angles to write.

When the user asks for a second format, the awareness level shifts automatically. One sentence explaining the shift. Then write.

When in doubt, reread the brief and ask: does this sentence serve the ONE strategic job identified? If not, cut it.

---

## Reference files (in this skill directory)

- `references/halbert-voice.md` — voice rules (load Phase 4)
- `references/awareness-levels.md` — Schwartz 5 levels (load Phase 2)
- `references/market-sophistication.md` — 5 stages (load Phase 2)
- `references/desire-mapping.md` — LF8 + Collier (load Phase 2)
- `references/headline-formulas.md` — formula library (load Phase 2)
- `references/platform-truncation.md` — char limits per platform (load Phase 4)
- `references/proof-mechanisms.md` — proof types (Phase 2/4)
- `references/execution/ad-copy.md` — ad-specific (Phase 4)
- `references/execution/ugc-script.md` — UGC-specific (Phase 4)
- `references/execution/email-sequence.md` — email-specific (Phase 4)
- `references/execution/landing-page.md` — landing-specific (Phase 4)
- `references/execution/headlines.md` — headline-specific (Phase 4)
- `references/verification/master-checks.md` — 5 checks (Phase 5)
- `references/verification/anti-patterns.md` — banned patterns (Phase 5)

Full original specification preserved at `skills/marketing-engine.md` in this directory.
