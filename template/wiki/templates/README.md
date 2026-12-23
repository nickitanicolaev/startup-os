# Page templates

One template per wiki page type, plus two for `work/` documents. Each file is the full reference for its type: folder, frontmatter, writing discipline and the page to copy.

| Type | Folder | Discipline |
|---|---|---|
| [entity-person](entity-person.md) | `wiki/entities/people/` | Quote judgment and voice word for word |
| [entity-company](entity-company.md) | `wiki/entities/companies/` | As person, sections renamed |
| [entity-vendor](entity-vendor.md) | `wiki/entities/vendors/` | As person, plus adoption history |
| [concept](concept.md) | `wiki/concepts/<subdomain>/` | Mark synthesis, show tensions |
| [decision](decision.md) | `wiki/decisions/` | Keep the founder's reasoning and the option letters |
| [signal](signal.md) | `wiki/signals/` | Quote the user, never paraphrase |
| [meeting](meeting.md) | `wiki/meetings/` | Separate quote from synthesis |
| [phase](phase.md) | `wiki/phases/` | Retro added when the phase closes |
| [overview](overview.md) | `wiki/overviews/` | Mirror, do not extend |
| [state](state.md) | `wiki/states/` | Refreshed by `/hello`, not by hand |
| [source](source.md) | `wiki/sources/` | One page per raw source that deserves it |
| [synthesis](synthesis.md) | `wiki/synthesis/` | Filed from `/query` when the founder agrees |
| [pointer](pointer.md) | `wiki/pointers/` | No claims before validation |
| [handoff](handoff.md) | `work/<domain>/deliverables/` | Not a wiki page. The reader has no wiki access |
| [roadmap](roadmap.md) | `work/product/reference/` | Not a wiki page. Gates, not dates |

## Path depth

- **3 levels** (`wiki/entities/people/<slug>.md`, `wiki/concepts/product/<slug>.md`): raw refs use `../../../raw/`, other types `../../<type>/`.
- **2 levels** (every other type): raw refs use `../../raw/`, other types `../<type>/`.

## Use

1. Pick the type from the source material.
2. Copy the block under "## Template" to the new page and fill it in.
3. Follow the writing discipline of the type.

Templates are synced from startup-os. To change one for good, propose the change there. An edit here is reported as drift and replaced by the next update.
