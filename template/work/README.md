# work/: documents we write

One folder per domain, and inside it one folder per kind.

| Kind folder | What goes in |
|---|---|
| `reference/` | Living documents, kept current |
| `deliverables/` | One-time documents that drive an action |
| `deliverables/done/` | Deliverables that did their job |
| `archived/` | Documents that were replaced or dropped |

`product/` also has `scopes/` (what to build and why) and `specs/` (how it works). `research/` has no kind folders.

A new document never goes in the root of a domain: a hook refuses it. After you create one, register it, so the wiki knows it exists:

`python3 .claude/state/scripts/register_pointer.py <path> --title "..." --intent "..."`
