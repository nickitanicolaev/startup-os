---
title: Active tasks
type: state
created: {{date}}
state_kind: tasks
last_refresh: {{date}}
regen_trigger: "/hello"
derived_from: [tasks/]
sources_raw: []
tags: [state, tasks]
---

# Active tasks

## TL;DR

A read view of the open tasks in the tracker. Change tasks with `tracker.py`, never here.

## Current state

### Priority (top of the queue)

| Rank | ID | Why now | Forcing |
|---|---|---|---|

### Active (open only, summary)

| ID | Title | Specialty | Status | Opened | Owner | Summary |
|---|---|---|---|---|---|---|

### Stale items (open for 7 days or more)

None.

### Closed

Closed tasks stay in the tracker: `python3 .claude/state/scripts/tracker.py list --all`.

## Source of truth

The task tracker, read through `tracker.py`. `tracker.py view --write` rebuilds the Active table.

## Freshness

- **Snapshot**: {{date}}
- **Refreshed by**: `/hello`

## Connections

- [Current sprint](current-sprint.md)
- [Team coordination](../overviews/team-coordination.md)

## Sources

- None: this page aggregates other wiki pages.
