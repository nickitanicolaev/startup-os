---
name: seo-playbook
description: Classic SEO and GEO playbook for the startup's own organic discovery, run market by market. Use when auditing or planning organic search, technical SEO, on-page work, schema, AI-search citability (GEO/AEO/LLMO), hreflang and i18n, buyer query maps or engineering handoffs for the website. Triggers on "SEO", "GEO", "AEO", "AI Overviews", "hreflang", "sitemap", "robots", "schema", "organic", "Search Console". Not for brand positioning (brand-specialist), conversion copy ownership (copy-specialist) or social posting (smm-specialist).
metadata:
  version: 1.0.0
  source: startup-os
---

# SEO Playbook: classic SEO + GEO

Operating playbook for the startup's own organic discovery, sized for a small team before product-market fit. The craft floor is `os/craft/seo-craft.md`.

**Keep two things apart:** SEO as something your buyers do or sell, and SEO as your own function. This playbook is only the second.

## Before any audit or content plan

1. **State.** Read `wiki/overviews/marketing.md` and `wiki/overviews/brand.md`.
   - Website, market ladder and languages come from the marketing overview. The ladder is the ordered list of markets: first, second, later.
   - Category and voice come from the brand overview.
   - A field that says `[unconfirmed]` is a question for the founder. Name it, pick a working default and say so.
2. **Market.** Work on the first market of the ladder. Go to the next one only when the founder asks or demand there is real.
3. **Product truth.** No schema, meta or FAQ claim that invents pricing, capabilities or customer counts.

## Priority order (every audit)

1. Crawl and index (robots, sitemap, canonical, noindex)
2. Technical (HTTPS, mobile, Core Web Vitals, JavaScript rendering)
3. On-page (title, meta, H1, intent)
4. Content quality and E-E-A-T (experience, expertise, authority, trust)
5. GEO citability (extractability, AI bots, third-party presence)
6. Authority (earned mentions, together with `smm-specialist`)

## Google and the other engines

- **Google:** core SEO plus helpful, people-first content. Don't treat `llms.txt`, chunking or AI-only rewrites as Google ranking levers.
- **ChatGPT, Perplexity, Claude and others:** extractable answer blocks, clear entities, cite bots allowed, corroboration by third parties.

## Query clusters

Build them per market, in that market's language, from how buyers talk (sales calls, `wiki/concepts/product/marketing-context.md`). Starter themes:

- the job the buyer wants done
- the data or input they look for
- the person or role they need to reach or serve
- an alternative to a named incumbent, or a tool for this job in this country
- the moment just before they need the product

Check them against Search Console once it has data. Map each priority page to one primary intent, so pages don't compete with each other.

## The next market (when unlocked)

- Real content in the language and terms of its buyers
- A subdirectory, reciprocal hreflang with valid codes (`en-GB`, not `en-UK`), and a self-canonical on each version
- Don't ship a thin translation of the first market's homepage

## Schema rules

- Keep `Organization` and `WebPage` accurate. `sameAs` matches the live social profiles.
- `FAQPage` only for questions that are answered on the page
- `SoftwareApplication` and pricing only with facts the founder confirmed
- Never invent ratings or review counts

## AI bot policy (default recommendation)

- **Allow** search and cite bots (GPTBot, ChatGPT-User, PerplexityBot, ClaudeBot, Google-Extended, Bingbot) when AI citations are a goal
- **Block** training-only crawlers such as CCBot, if the founder wants that
- A CDN's managed rules may block cite bots without telling you. Check, and treat it as a founder decision.
- Record the decision in the marketing overview

## Measurement (a founder can keep it up)

Weekly or monthly:

- Search Console: impressions, clicks, top queries, coverage
- a manual log of 10 to 20 buyer prompts across AI engines: were we cited, and who was?
- Core Web Vitals after a major front-end change

Report a metric only when a decision changes if it moves.

## Seams with the other specialists

| Output | Owner after the draft |
|---|---|
| Title, meta, H1, answer blocks | proposed here, then a voice audit by `copy-specialist` |
| Hero and CTA conversion | `copy-specialist` |
| Topic clusters and research assets | mapped here, distributed by `smm-specialist` |
| Engineering fix list | a handoff in `work/marketing/deliverables/`, sent by the main agent |

## Never

- Invented rankings, traffic or citation claims
- Keyword stuffing
- Writing into the product repository
- Unconfirmed product claims in schema or search snippets
