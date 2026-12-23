# How to use this workspace

**Start every working session with `/hello` and close the day with `/goodbye`.** Everything else is on demand. The rules are in [AGENTS.md](AGENTS.md); this page is the short guide for people.

## The session

1. **`/hello`.** The agent refreshes the state pages, runs the digest and the health check, and gives a status of at most 12 lines:
   - first the win condition and the days since the last sales move
   - then what is in progress, blocked and pending, the top task and any flags
   - last `OS: OK` or `OS: DEGRADED (...)`. A red item is never skipped silently.
2. **Work.** Ask for what you need. The agent asks numbered questions and recommends an answer to each.
3. **`/goodbye`**, once a day. The agent folds in your other chats, shows every edit in one batch, applies them after your yes, and opens one pull request.

## Where things live

| Thing | Place |
|---|---|
| Who we are | `COMPANY.md` |
| Company settings | `.claude/os.config.json` |
| Tasks | The tracker, through `/task`. The wiki shows a summary. |
| Decisions, signals | `wiki/decisions/`, `wiki/signals/` |
| Living documents | `work/<domain>/reference/` |
| One-time documents | `work/<domain>/deliverables/`, retired to `done/` or `archived/` |
| What a specialist knows | `wiki/overviews/<domain>.md` |
| What happened when | `wiki/log.md`, newest first |

## Commands

| You want to | Command |
|---|---|
| Start the session, close the day | `/hello`, `/goodbye` |
| Bring a new source from `raw/` into the wiki | `/ingest` |
| Ask the wiki | `/query` |
| Check the wiki's health | `/lint` |
| Add or change a task | `/task` |
| Record a new document | `/register`, after the agent asks "deliverable or reference?" |
| Sign off a draft | `/validate <path>` |
| Retire a document | `/consumed` (done), `/supersede` (replaced), `/kill` (dead) |
| Hand something to the team | `/handoff <slug>` |
| Find your own bottlenecks | `/orchestrate` |
| Audit a decision or a scope | `/pm-gate <path>` |
| Stress-test an idea | `/grill-me` |

## Specialists

The agent delegates bounded work to 9 specialists. Each reads its overview when it starts, so edit that page to change what it knows.

| Ask for | Specialist | It knows |
|---|---|---|
| Positioning, voice, messaging | `brand-specialist` | `wiki/overviews/brand.md` |
| Page copy, emails, microcopy | `copy-specialist` | `wiki/overviews/brand.md`, `wiki/overviews/marketing.md` |
| Contracts, equity, privacy (always reviewed by a lawyer) | `legal-specialist` | `wiki/overviews/legal.md` |
| Screens, flows, accessibility | `product-designer` | `wiki/overviews/design.md` |
| Customer profile, discovery, pricing, outbound | `sales-specialist` | `wiki/overviews/sales.md` |
| Runway, unit economics, dilution | `finance-specialist` | `wiki/overviews/financial.md` |
| Investor updates, calls, pitch | `ir-specialist` | `wiki/overviews/fundraise-ir.md` |
| Social media | `smm-specialist` | `wiki/overviews/marketing.md` |
| Search and AI search | `seo-specialist` | `wiki/overviews/marketing.md` |

Craft skills for smaller questions: [os/craft/skill-loadout.md](os/craft/skill-loadout.md). Connecting Plane, Linear, GitHub or a calendar: [os/environment-guide.md](os/environment-guide.md).

## What runs by itself

Nothing, until you turn it on. [os/scheduled-tasks/](os/scheduled-tasks/README.md) has 7 ready tasks: the morning `/hello`, the nightly close, a weekly health check and others. Ask the agent to set one up.

**Updates.** startup-os improves over time. The `os-sync` task opens a pull request with each release. It never touches your pages, your documents or a file whose name starts with `local-` or `local_`. If you edited an OS file, it stops and asks.

## Writing

Every answer and document follows the prose floor and length budgets in [AGENTS.md](AGENTS.md): the verdict first, chat in 8 lines, a TL;DR in 40 words. A hook warns when a page runs over. Nothing is blocked.

## When something feels wrong

- **The agent acts like a generic assistant**: it skipped `/hello`.
- **A hook denied something**: read the reason. Most denials are deliberate: `raw/` is immutable, the dev repo is read-only, a new document needs a kind folder, a protected person needs your yes.
- **A specialist ignores a recent change**: update its overview, then launch it again.
- **`OS: DEGRADED`**: the health check names the broken part. Ask the agent to fix it.
- **You forgot a decision**: `/query` it.
