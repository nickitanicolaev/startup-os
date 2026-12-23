---
name: supersede
description: Retire a doc that a FRESH doc replaces. Archives the old doc, links old to new, moves every link to the archived path after one batched approval, and asks the founder about the old doc's banked facts. Triggers on /supersede <old> [<new>], "supersede this", "this replaces that", "the new version of X is Y", "X is replaced by Y". Use when a newer doc genuinely replaces an older one. NOT for a succeeded doc with no successor (/consumed) or a dead end (/kill). If <new> doesn't exist yet, the skill asks its kind, scaffolds it and registers it first.
---

# Supersede a doc with a fresh one: /supersede

You are retiring a document because a **fresh one replaces it**. The old one is archived with a link to the new one, so the chain stays traceable. The new one has its own pointer. One of the three retire verbs in `wiki/AGENTS.md` §7.

**The safety rule:** links follow the old file. Nothing is pointed at the NEW document unless the founder names that link. No script can tell a live citation ("see the brief") from a historical one ("we chose this over the first version"), and rewriting shared pages in bulk corrupts facts that came from elsewhere.

Run every command from the repository root.

---

## Step 0: Find OLD, settle NEW

`/supersede <old-path> [<new-path>]`. Find OLD's pointer: `grep -rl "artifact_path: <old>" wiki/pointers/`.

**Check OLD:**
1. No pointer: say so and ask. Already archived, or OLD is NEW: refuse.
2. OLD is `in-progress`: allowed. It has no residue, so skip Step 3.

**Settle NEW. Ask whether the replacement exists:**
- **It exists.** It needs a pointer; if it has none, run `/register <new>` first. Refuse when NEW is archived, or when NEW is itself superseded by OLD.
- **It doesn't.** Ask its **kind** (deliverable or reference, with your lean) and its **slug**. Write a stub at `work/<domain>/<kind>/<slug>.md` and register it, then continue. The stub is a `# <Title>`, a line `> Work in progress. Replaces <old>. Not written yet.` and a heading `## Why this replaces <old>`. A replacement handoff starts from `wiki/templates/handoff.md` instead.

## Step 1: List what points at OLD (read-only)

- links, including those in frontmatter
- section links into OLD's body
- **residue pages** that name OLD as their origin (search `wiki/concepts/`, `wiki/decisions/`, `wiki/sources/`, `wiki/overviews/`)

## Step 2: One question about links

"N links will follow OLD to `archived/`: {list}. Reply go, name any to leave, or name any that should cite NEW instead."

## Step 3: OLD's residue: show it, don't rewrite it

OLD produced those facts, not NEW, and NEW may change them. So:
- **The residue keeps its origin link to OLD** (at the archived path). Add a note: `> Superseded by <new> <date>. Claims under review against the successor.`
- **Show the founder the key claims** and ask, per page: write fresh residue from NEW, retire the old residue, or leave it with the note.

## Step 4: Execute, irreversible steps last

1. `mkdir -p work/<domain>/archived/`, then `git mv` OLD's body there from the pointer's current `artifact_path:`. If OLD was consumed, it sits in `deliverables/done/`: remove `consumed:` too.
2. OLD's pointer: `artifact_status: archived`, `artifact_path:` to the new path, `superseded_by: <successor>-status.md`, a `superseded` tag, the earlier path in `old_path:`. TL;DR: "SUPERSEDED <date> by <new>. Archived."
3. Move the approved links (see Safe link moves).
4. Read `git diff`: each changed link goes from the full old path to the full new path, or to NEW where the founder said so. Stop on anything different.
5. **Task**: `python3 .claude/state/scripts/tracker.py find --key doc:<old-slug>`, then `tracker.py cancel <ID> --reason "replaced by <new>"`. When it exits 1, write `task_retire_pending: <ID> cancelled <date>` to OLD's pointer; the next `/task` or `/goodbye` retries it. Never claim a cancel that was not confirmed. NEW keeps its own task.
6. `wiki/log.md`: `## [<TODAY>] supersede | work/<old> → archived; successor: <new>; residue: <decision>; links: <N moved, M to the successor>`.

## Safe link moves

- Links follow the moved file on every page type, including `sources_wiki:` and `sources_raw:` paths.
- **Never touch**: `wiki/log.md`; anything under `archive/`; `old_path:` and `derived_from:`; link text, unless it is the old path itself; dated or quoted blocks.
- Match the full old path, never the file name alone. Recompute each link relative to its page.
- Finally `grep -rn '<old full path>' wiki work` hits only `wiki/log.md` and `old_path:` lines, and `python3 .claude/state/scripts/lint_wiki.py --strict` passes.

## What NOT to do

- Don't leave links on OLD's former path. Don't point a link at NEW without the founder naming it.
- Don't rewrite the residue's origin link.
- Don't supersede with a document that isn't registered.
- Don't leave a formerly consumed document in `done/`.

## Composition

- `/register` creates NEW's pointer.
- `/goodbye` Step 2 routes a replaced document here.
- `/lint` Check 8 needs `superseded_by:` on the archived pointer and checks that it leads to a real pointer.
