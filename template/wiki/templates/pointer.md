# Template: type: pointer

**Folder**: `wiki/pointers/<slug>-status.md`
**Path depth**: 2 levels (raw refs use `../../raw/...`)

A pointer is the wiki's record of a `work/` document: that it exists, where it is, and, once validated, what it concluded. The document itself never enters the wiki. `register_pointer.py` writes the first version.

## The rule that matters

**Before validation, no claims.** A pointer says "a draft brand brief exists, its intent is to lock the direction". It does not say what the direction is. Conclusions enter at `/validate`, so nobody cites a draft as settled fact.

## Lifecycle

`artifact_status:` on the pointer is the only place the state lives. The work file is born under its final name, carries no status field, and gets no `-draft` or `-final` suffix.

- `in-progress`: registered. The pointer describes, nothing more.
- `validated`: the founder signed off. Key conclusions and links to the pages that hold them are present.
- `archived`: retired. The pointer links its successor, or says why there is none.

## Frontmatter

Required:
- `artifact_path: work/<domain>/<kind>/<file>.md`
- `artifact_status: in-progress | validated | archived`
- `registered: <YYYY-MM-DD>`

Added when it applies:
- `task_id: <ID>`: the tracker task of this document. Its idempotency key is `doc:<slug>`.
- `validated: <YYYY-MM-DD>`: set by `/validate`
- `last_reviewed: <YYYY-MM-DD>`: when a validated pointer was last compared with its document
- `consumed: <YYYY-MM-DD>`: set by `/consumed`. The deliverable succeeded, nothing replaces it, and its body moved to `deliverables/done/`. The status stays `validated`.
- `superseded_by: <successor>-status.md`: set by `/supersede`
- `dead: true`: set by `/kill`. No successor is needed.
- `retained: <reason>`: an archived document kept on purpose as a reference
- `old_path: [<earlier paths>]`: where the file used to be. Links always point to the new path.
- `task_retire_pending: <ID> cancelled <YYYY-MM-DD>`: the task could not be cancelled. The next close retries it and removes this line.

Only for `work/product/specs/`:
- `spec_domain: backend | design | fullstack`: required
- `source_of_truth: dev-repo | workspace`: required. `dev-repo` marks a read-only copy of a spec the developers own.
- `mirror_of: <dev repo path>` and `mirrored_commit: <sha>`: required with `source_of_truth: dev-repo`. `/lint` flags the copy as stale when the original has newer commits.

## Template: registered

```markdown
---
title: <Artifact title> — status
type: pointer
created: <YYYY-MM-DD>
artifact_path: work/<domain>/<kind>/<file>.md
artifact_status: in-progress
registered: <YYYY-MM-DD>
task_id: <ID, omitted when the doc has no task>
sources_raw: []
sources_wiki: []
tags: [pointer, <domain>, <topic>]
---

# <Artifact title> — status

## TL;DR
A <artifact type> is in progress at the path below. Intent: <one sentence>. Not yet validated: treat its claims as work in progress.

## Artifact
- **Location**: [`work/<domain>/<kind>/<file>.md`](../../work/<domain>/<kind>/<file>.md)
- **Status**: in-progress (registered <YYYY-MM-DD>)
- **Intent**: <what it is for, no conclusions>

## Connections
- Pages this document will inform (links only)
```

## Template: validated

```markdown
---
title: <Artifact title> — status
type: pointer
created: <YYYY-MM-DD>
artifact_path: work/<domain>/<kind>/<file>.md
artifact_status: validated
registered: <YYYY-MM-DD>
validated: <YYYY-MM-DD>
task_id: <ID, omitted when the doc has no task>
sources_raw: []
sources_wiki: []
tags: [pointer, <domain>, <topic>]
---

# <Artifact title> — status

## TL;DR
<The conclusion that matters, 1-2 sentences, now citable.>

## Artifact
- **Location**: [`work/<domain>/<kind>/<file>.md`](../../work/<domain>/<kind>/<file>.md)
- **Status**: validated <YYYY-MM-DD>

## Key conclusions
- <conclusion>: [<page that holds it>](../decisions/<slug>.md)

## Connections
- Pages the conclusions went to
```

## Template: archived

```markdown
---
title: <Artifact title> — status
type: pointer
created: <YYYY-MM-DD>
artifact_path: work/<domain>/<kind>/<file>.md
artifact_status: archived
registered: <YYYY-MM-DD>
superseded_by: <successor>-status.md
task_id: <ID, omitted when the doc has no task>
sources_raw: []
sources_wiki: []
tags: [pointer, <domain>, <topic>, archived]
---

# <Artifact title> — status

## TL;DR
ARCHIVED <YYYY-MM-DD>, replaced by [<successor>](<successor>-status.md). <Why, one line.>

## Artifact
- **Location**: [`work/<domain>/<kind>/<file>.md`](../../work/<domain>/<kind>/<file>.md)
- **Status**: archived <YYYY-MM-DD>
- **Successor:** [<successor>](<successor>-status.md)

## Connections
- The successor, and pages that kept conclusions of this document
```
