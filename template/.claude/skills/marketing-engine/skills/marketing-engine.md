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

Question 1 (Awareness Level):
"How aware is your audience of your product?"
Options:
- "They know it and want it" (Most Aware: they just need a deal or reason to buy now)
- "They know it but aren't sold" (Product Aware: they need convincing yours is best)
- "They want the result, not your product" (Solution Aware: they want the outcome but don't know you exist)
- "They know the problem, not the fix" (Problem Aware: they feel the pain but haven't looked for solutions)

If none of these fit, the user can select Other for "Completely Unaware" or a custom answer.

Question 2 (Market Saturation):
"How crowded is your market?"
Options:
- "We're the only ones" (Stage 1: no competitors making this claim)
- "A few competitors, we can outdo them" (Stage 2: direct claims still work but need amplification)
- "Everyone makes this promise, people are skeptical" (Stage 3: need a new mechanism/approach)
- "Market is burned out on all claims" (Stage 5: need pure identification, not promises)

Question 3 (Core Desire):
"What is the ONE raw need this solves?"
Options:
- "Fear or pain they want gone" (LF8 #3: freedom from fear, pain, danger)
- "Status, respect, getting ahead" (LF8 #6: superiority and winning)
- "Money, career, financial security" (Collier: Gain)
- "Approval, belonging, being liked" (LF8 #8: social approval)

Question 4 (Format):
"What format do you need?"
Options:
- "Facebook/Meta ads" (ad copy for feed, stories, reels)
- "UGC video script" (15 to 90 second spoken word video)
- "Email sequence" (multi-email campaign with motive rotation)
- "Landing page" (full persuasion arc page)

multiSelect: true for Format (user may need multiple formats from one brief).

**STEP 3: Facebook Launch Package (conditional)**

If the user selected "Facebook/Meta ads" in Step 2, ask one more question using AskUserQuestion:

"How much of the launch do you want me to build?"
Options:
- "Just the ad copy" (I'll write the ads. You handle the rest.)
- "Full launch package" (Ad copy + creative briefs for images + campaign setup + testing plan. Everything you need to go live.)

If user selects "Full launch package," Phase 4 will output all four deliverables.

Then ask as natural conversation (not a selector):
1. What is your daily ad budget? (If unsure, suggest R100-R150/day as a starting test budget.)
2. What is your landing page URL?
3. What country/region are you targeting?
4. Do you have Meta Pixel installed? (If they don't know what this is, flag it as a prerequisite and explain in 1 sentence.)

---

### PHASE 2: STRATEGIZE

After diagnosis, generate a **Strategic Brief** before writing. Show this to the user.

Read `references/awareness-levels.md` and `references/market-sophistication.md` before generating the brief.
Read `references/desire-mapping.md` to select the primary desire channel.
Read `references/headline-formulas.md` to select headline type.

**Strategic Brief Template:**

```
STRATEGIC BRIEF
═══════════════════════════════════════════════

Awareness Level: [Level]
  [What this means for the copy in plain language]

Market Sophistication: Stage [#]
  [What this means for claims]

Primary Desire Channel: [LF8 drive or Collier motive]
  [Why this one, tied to the user's diagnostic answers]

Proof Strategy: [What proof to deploy and where]

COPY DECISIONS:
  Headline approach: [Formula + category based on awareness level]
  Lead type: [How to open based on awareness + sophistication]
  Copy length: [Short/moderate/long + why]
  Mechanism needed: [Y/N + why]
  Proof placement: [Where proof goes in the structure]
  Close type: [Which closing approach and why]

WHAT THIS COPY MUST DO:
  [One sentence: the single strategic job of this piece]

WHAT THIS COPY MUST NOT DO:
  [Specific traps to avoid for this particular situation]
```

Present the brief to the user. Get confirmation or adjustments before proceeding.

**If user selected multiple formats:** The brief applies to ALL formats. Write it once. Execute per format in Phase 4.

---

### PHASE 3: MINE ANGLES

This phase generates ANGLES before writing full copy. An angle is a different entry point into the conversation. Real media buyers test angles, not just copy variations.

**Process:**
1. Based on the strategic brief, generate 8 to 10 distinct angles
2. Each angle is 1 to 2 sentences describing the approach and the opening hook direction
3. Present them as a numbered list
4. Use AskUserQuestion with multiSelect: true to let the user pick 3 to 5 angles to develop into full copy

**Angle Types to Consider:**
- Problem callout: lead with the specific pain they feel
- Failed alternatives: lead with what they've tried that didn't work
- Peer comparison: lead with others getting ahead
- Mechanism reveal: lead with how the product works differently
- Identity/tribe: lead with who the reader IS
- Contrarian: challenge a common belief in their space
- Curiosity: open a loop that can only be closed by reading
- Testimonial/story: lead with a specific person's result
- Cost of inaction: lead with what happens if they do nothing
- Specificity hook: lead with a hyper-specific detail or number

**Each angle presented as:**
```
1. [ANGLE NAME]: [1-2 sentence description of the approach + example hook direction]
```

After user selects angles, proceed to Phase 4.

---

### PHASE 4: EXECUTE

Based on the strategic brief and selected angles, write the copy.

**Load before writing:**
- Read `references/halbert-voice.md` (voice and style rules)
- Read `references/platform-truncation.md` (character limits for the target platform)
- Load the appropriate execution guide:
  - Ad copy: Read `references/execution/ad-copy.md`
  - UGC video script: Read `references/execution/ugc-script.md`
  - Email sequence: Read `references/execution/email-sequence.md`
  - Landing page: Read `references/execution/landing-page.md`
  - Headlines/hooks: Read `references/execution/headlines.md`
- **If Facebook Full Launch Package selected**, also load:
  - Read `references/execution/static-creative.md` (image creative direction)
  - Read `references/execution/campaign-structure.md` (campaign setup)
  - Read `references/execution/testing-plan.md` (testing and optimization plan)

**Write one complete piece per selected angle.**

**Execution rules (all formats):**
- Gary Halbert voice. Always. Read like a friend wrote it, not a brand.
- First sentence must be short enough to force the second sentence (Sugarman's slide)
- Every paragraph: 1 to 3 sentences max. White space between all paragraphs.
- Write at or below 7th grade reading level. If a word has 3+ syllables, find a simpler one.
- Use "you" more than "we." Minimum 2:1 ratio.
- Sensory language over abstract language (Whitman's PVAs)
- No hedge language: "will" not "can help to", "stops" not "may reduce"
- No em dashes, en dashes, or semicolons. Use periods, commas, or ellipses.
- Seeds of curiosity between sections to maintain the slide
- Every claim backed by specific proof from the user's proof inventory
- Front load the hook within platform character limits (125 chars for Facebook primary text)

**If multiple formats selected:** Write ALL formats using the same angles and brief. The angle stays the same. The structure adapts to the format.

**If Facebook Full Launch Package selected:** After writing the ad copy for each angle, also deliver these three additional sections:

**Deliverable 2: Creative Briefs**
For each angle, output a creative brief following the template in `references/execution/static-creative.md`. Each brief specifies: format type, image description, text overlay (max 8 words), placement, style, dimensions, and strategic rationale. The image text overlay must be a DIFFERENT entry point than the ad copy hook. Do not repeat the same line on the image and in the primary text.

**Deliverable 3: Campaign Setup**
One campaign setup document covering: campaign name and objective, budget and bid strategy, ad set targeting (derived from the diagnostic: location, age, gender, 2-3 specific interests), placements, and ad-level settings for each creative. Follow the template in `references/execution/campaign-structure.md`. CTA button should be "Learn More" for lead gen, not "Sign Up." Include pixel and tracking checklist.

**Deliverable 4: Testing Plan**
A concrete 3-round testing schedule following `references/execution/testing-plan.md`. Round 1 tests angles (days 1-3). Round 2 optimizes hooks on the winning angle (days 4-6). Round 3 scales or pivots (days 7-10). Include the decision matrix for each round, key benchmarks with specific targets, and the 48-hour rule. Fill in budget-specific numbers based on the user's stated budget.

**Output order:** Ad Copy (all angles) → Creative Briefs (all angles) → Campaign Setup (one document) → Testing Plan (one document). This gives the user everything they need to go live.

---

### PHASE 5: VERIFY

Before delivering final output, read `references/verification/master-checks.md` and `references/verification/anti-patterns.md`.

Run ALL FIVE checks against every piece of output:

**1. Schwartz Check**
- Does the headline match the diagnosed awareness level?
- Is copy length appropriate for this awareness level?
- If sophistication is Stage 3+, does the copy introduce a mechanism (not just a claim)?
- Does the opening match the prescribed lead type?

**2. Hopkins Check**
- Is every claim specific (numbers, measurements, concrete facts)?
- Is there a reason-why for every major promise?
- Would a real salesperson say this face-to-face without embarrassment?
- Zero puffery. No "best," "greatest," "most amazing" without proof.

**3. Sugarman Check**
- Does sentence 1 force you to read sentence 2?
- Is the slippery slide intact. No momentum breaks.
- Are there seeds of curiosity between sections?
- Is the buying environment established (resonance, credibility, rapport)?

**4. Collier Check**
- Does the opening enter the conversation already in the reader's mind?
- Or does it start cold with the product? (If yes: fix it)
- Is the copy written from the reader's viewpoint, not the seller's?
- Does the close arouse fear of loss, not just desire for gain?

**5. Anti-Generic Check**
- Any banned words present? Remove them.
- Any em dashes or semicolons? Replace them.
- Any paragraph longer than 3 sentences? Break it.
- Reading level above 7th grade? Simplify.
- Predictable template structure? Restructure.
- Could a default AI have produced this with no skill? If yes, identify what's generic and rewrite.

If ANY check fails: identify which one, explain why, fix it, re-verify. Do not deliver output that fails verification.

---

## AVAILABLE MODES (User-Initiated Only)

These modes are available if the user asks for them. Do NOT offer them automatically after delivery. The skill delivers the package and stops.

### Hook Bank Mode
Generate 15 to 20 hooks using different formulas and categories from `references/headline-formulas.md`. Each hook is the first 1 to 3 lines only. Group by formula type. Flag the top 5 with rationale. The user picks winners. Then build full ads around winning hooks.

---

### Platform Reformat Mode
Take one ad and create versions for:
- Facebook Feed (125 chars before fold, 40 char headline)
- Instagram Reels (55 to 60 chars visible)
- TikTok (100 chars / 4 lines visible)
- Instagram Stories (125 chars + visual safe zones)
- Email (33 char subject line + 37 char preheader)
Same message. Different compression. Respect each platform's truncation rules from `references/platform-truncation.md`.

---

### Awareness Progression (Built-In Funnel Intelligence)

When the user asks for a SECOND format after the first one is delivered, the skill automatically adjusts the awareness level based on where that format sits in the buyer's journey. The user does not need to ask for this or know about it. It just happens.

**The logic:**

The original diagnostic determined the audience's ENTRY awareness level (where they are when they first see the ad). Each subsequent touchpoint in the funnel catches them at a HIGHER awareness level because they already engaged with the previous piece.

**Automatic awareness shifts:**

```
FORMAT REQUESTED          AWARENESS ADJUSTMENT
─────────────────────────────────────────────────────────
Ad (cold traffic)         Use the original diagnosed level
Landing page              One level higher than the ad
                          (they clicked, so they're more aware now)
Email 1-2                 One level higher than landing page
                          (they opted in, so they believe the mechanism)
Email 3-4                 Product Aware
                          (they've seen proof, now convince them yours is best)
Email 5 / final           Most Aware
                          (they just need a reason to act NOW)
Retargeting ads           Same level as original ad BUT
                          use a different angle (they saw the first one
                          and didn't convert, so the angle didn't land)
```

**Example progression for a Problem Aware entry:**
- Ad: Problem Aware (name the pain, dramatize it)
- Landing page: Solution Aware (they clicked because they felt the pain, now show them the mechanism)
- Email 1-2: Solution to Product Aware (they opted in, now prove YOUR product delivers)
- Email 3-4: Product Aware (they know you, now handle objections and stack proof)
- Email 5: Most Aware (summarize, urgency, close)

**What changes per level:**
When awareness shifts, automatically adjust:
- Headline type (per `references/headline-formulas.md` selection matrix)
- Lead type (per `references/awareness-levels.md`)
- Copy length (higher awareness = shorter copy needed)
- Proof emphasis (earlier stages need mechanism proof, later stages need social proof and urgency)
- Close type (early = soft CTA to next step, late = direct purchase CTA)

**How to communicate this to the user:**
When writing the second piece, briefly note the shift:
"Since they clicked your ad, they're now Solution Aware. They felt the problem. Now I'm showing them the mechanism and bridging to your product."

One sentence. Not a lecture. Then write the copy.

**If the user asks for a format OUT of order** (e.g., emails before landing page), ask which stage of the funnel this sits in. Use AskUserQuestion:
"Where does this sit in your funnel?"
Options:
- "First touch (cold traffic)" = use original awareness level
- "After they clicked an ad" = one level up
- "After they opted in / signed up" = two levels up
- "Final push to purchase" = Most Aware

---

## CRITICAL CONSTRAINTS (READ LAST — RECENCY BIAS)

The output must not read like AI wrote it. The test is simple: if you removed the product name and showed this to a marketer, would they say "that's clearly AI-generated"? If yes, it failed.

Specificity is non-negotiable. Every claim needs a number, a name, a mechanism, or a concrete detail. "Our customers love it" is garbage. "12,400 dentists switched in the first 90 days" is proof.

The strategic brief is not optional. If you skip Phase 2, the copy will default to generic because there's no strategic anchor constraining it.

The angle mining is not optional. If you skip Phase 3, you are guessing which angles to write instead of letting the user choose.

When the user asks for a second format, the awareness level shifts automatically. Do not ask if they want "funnel mode." Just adjust. One sentence explaining the shift. Then write.

When in doubt, reread the brief and ask: does this sentence serve the ONE strategic job identified? If not, cut it.
