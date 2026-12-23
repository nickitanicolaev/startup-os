# Design notes: why the rules are what they are

Read this before you change a rule. Each note gives the reason and what breaks without it.

## `raw/` is immutable

A source is evidence. If the agent can edit a transcript, no page that cites it can be checked. Corrections go into the wiki page, next to the citation. A founder's note is the one thing written into `raw/` from here, because the founder is its source.

## `work/` and `wiki/` are separate

`work/` holds what we write for someone to use. `wiki/` holds what we know. A draft is full of claims nobody has accepted. Kept apart, a draft can be wrong without making the wiki wrong.

## Reference or deliverable, and three verbs to retire

The two kinds age differently. A reference is wrong when it is out of date. A deliverable is finished when its action is done. Mixed in one folder, nobody can tell a stale document from a finished one. The question is asked at birth because it is cheap then.

There are three verbs because a document ends in three ways: it did its job (`/consumed`), something replaced it (`/supersede`), or it died (`/kill`). A reader who lands on an old document needs to know which.

## The pointer is the lifecycle state

State kept in two places disagrees sooner or later. So the document has no status field and no `-final` in its name, and the pointer has the only status. The pointer makes no claims before validation, so nobody cites a draft as a fact.

## Tracker first, and only a summary in the wiki

Tasks change many times a day and need owners, dates and history. A tracker does that; a wiki page does not. A second list in the wiki would drift, so the wiki shows a view that a script rebuilds. Every skill goes through `tracker.py`, which means the tracker can change without rewriting the skills. In-house tasks get temporary IDs because two chats can create tasks at the same time without seeing each other.

## Specialists are for bounded depth

A specialist starts cold: it sees its prompt and one overview page, not the conversation. That suits a task with clear edges, and it keeps the main thread short. It does not suit advice to the founder, which depends on everything said so far. So there is no PM, founder or strategy specialist.

## The main agent owns the decision gates

A specialist's answer often sounds like a decision, because it is written with domain confidence. It has not seen the runway, the roadmap or last week's call. The main agent has, so it runs the cue cards: §10.1 for product decisions, §10.3 for company bets. They are cards of 7 and 4 checks because a longer one would be skipped.

## One `/goodbye` a day

Several chats run in parallel, each on its own branch. If each closed itself, they would edit the same log, index and state pages and conflict. One close reads all branches, merges them in order, numbers the tasks and opens one pull request.

## The prose floor

Everything here is read by a busy person or by a model with a limited window. Both lose the point in padding. The verdict comes first so the reader can stop early. Gaps are named because an invented number costs more than a missing one. Length limits warn and don't block, because a missing fact is worse than a long page.

## Absolute dates

"Next Thursday" is wrong a week later, and the reader cannot tell. Notes here are read months after they are written, by an agent that doesn't know when that was.

## State pages are a derived cache

`/hello` needs a small, current picture. Reading every page each morning would be slow, so scripts and one subagent derive the state pages from the sources. An edit to a cache is lost at the next refresh, so the fix always goes into the source.

## Updates never overwrite an edit

An update that silently replaced your change would teach you never to update. One that silently kept it would leave the system half old. So it stops and lists the files, and you choose once: take the update, or own the file for good through `exclude`. Files named `local-` exist so that you rarely have to choose.

## Work on the system itself is batched

Improving the system feels productive and brings in no customers. So changes to skills, hooks and rules wait for a batch, unless something is broken. The health check says when it is.
