---
name: linkedin-skills
description: Deep LinkedIn execution toolkit for the smm-specialist, with 16 hook formulas, a 7-day content planner, a 7-step profile optimizer, an employee-advocacy playbook, a viral-post hook extractor and an AI-tell humanizer and auditor. Use it for the tactical craft under a founder-led B2B LinkedIn motion, such as writing a post to a named hook formula, planning a week, optimizing a founder profile or removing AI tells from a draft. Triggers on "hook formula", "write a LinkedIn post", "profile audit", "humanize this draft", "7-day plan", "employee advocacy". Pairs with the strategy-level /smm-playbook. Drafting only, because the upstream pack's scraping and auto-posting layers were deliberately not vendored.
metadata:
  version: 1.0.0
  source: sergebulaev/linkedin-skills @ 4ebc463
  license: MIT (Copyright 2026 Sergey Bulaev, see ./LICENSE)
---

# LinkedIn Skills (vendored): drafting-only toolkit

Tactical LinkedIn craft for the `smm-specialist`, the layer beneath [`/smm-playbook`](../smm-playbook/SKILL.md). Use `/smm-playbook` to decide pillars, cadence and frame, then these sub-skills to write.

## Provenance and license

- **Source:** [github.com/sergebulaev/linkedin-skills](https://github.com/sergebulaev/linkedin-skills), commit `4ebc463`
- **License:** MIT (© 2026 Sergey Bulaev), kept at [`./LICENSE`](./LICENSE). The sub-skills are the original text.

## What was left out, and why

Only the drafting, planning and analysis parts are here. The upstream scraping and auto-posting layer is not:

- **No engager scraping.** `linkedin-engager-analytics` and `linkedin-thread-monitor` collect personal data of people who liked or commented. That conflicts with LinkedIn's terms and needs a lawful basis under privacy law. If the founder wants engager analytics, `legal-specialist` looks first, and pasting by hand is the fallback.
- **No automated posting.** `linkedin-comment-drafter`, `linkedin-reply-handler`, `lib/` and `scripts/` are not here. These skills produce copy that the founder posts by hand.

So the pack has no executable code, no API clients and no tokens. Where a sub-skill mentions a script or an API client, that part does not exist here: use the prose rules.

## The 6 sub-skills

Read the sub-skill's `SKILL.md` under `skills/` and follow it. Write in the voice of `wiki/overviews/brand.md`.

- **`skills/linkedin-post-writer/`**: a post from one of 16 hook formulas, picked by goal (comments, reposts, saves)
- **`skills/linkedin-content-planner/`**: a 7-day plan on a 3-pillar mix, with format, hook type, CTA and comment targets per day
- **`skills/linkedin-profile-optimizer/`**: founder-profile audit and rewrite (headline, About, Featured, banner, Experience, Skills, URL)
- **`skills/linkedin-employee-advocacy/`**: a 14-day advocacy launch playbook with governance and cadence. Adapt it to the size of the team.
- **`skills/linkedin-hook-extractor/`**: the hook formula behind a competitor's or a viral post. Paste the text; there is no auto-fetch.
- **`skills/linkedin-humanizer/`**: remove AI tells from a draft, or audit it against the algorithm checklist

Shared prose is in [`references/`](./references): hook formulas, algorithm heuristics, voice rules, engagement metrics and industry benchmarks. The benchmarks lean on US and UK data and are directional.

## Guardrails

- Write in the startup's own frame and voice, not the pack's generic examples.
- No invented facts, customer claims or product capabilities. The founder confirms each one.
- No reach or engagement figure from `references/` in a public post without a primary source.
- Before anyone re-enables scraping or auto-posting: `legal-specialist`.
