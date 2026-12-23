# Skill loadout

**Over 70 skills are installed, and most of them should stay quiet.** A skill's description costs context in every session, so skills load in three ways, set by `skillOverrides` in `.claude/settings.json`.

| Mode | What the agent sees | Use for |
|---|---|---|
| on | name and description | rituals, wiki, tasks, and skills it should pick by itself |
| `name-only` | the name | skills that a specialist's brief or this page names |
| `user-invocable-only` | nothing, until you type `/<name>` | frameworks for rare occasions |

Change a mode in `.claude/settings.json`. Keep the everyday set small: a long list makes the agent choose worse.

A specialist can't start a skill that is `user-invocable-only`. When its brief names one, it works from the method in the brief.

## Which skill for which PM question

Some of these are `user-invocable-only`: type them yourself.

| Question | Skill |
|---|---|
| What is the real problem? | `/problem-framing-canvas` |
| Which outcome, which opportunities? | `/opportunity-solution-tree` |
| What must be true for this to work? | `/identify-assumptions-new`, then `/prioritize-assumptions` |
| How do we test it cheaply? | `/brainstorm-experiments-new` |
| Whom do we ask, and what? | `/interview-script`, then `/summarize-interview` |
| Which one first? | `/prioritization-advisor`, `/prioritize-features` |
| What number tells us it works? | `/north-star-metric` |
| Is this decision sound? | `/pm-gate`, `/grill-me` |

## Rules

1. **One skill per question.** Stacked frameworks fill templates and hide the missing evidence.
2. **A skill's output is input.** A lock or a pick still goes through [INSTRUCTIONS.md §10.1](../../INSTRUCTIONS.md).
3. **Fit it to the team.** Many of these skills assume a product team, a sprint and a backlog. Drop the steps that nobody is there to do.
4. **Before revenue, skip** scoring models, dashboards and market matrices, unless a decision waits for the answer.
5. **A missing skill never blocks.** Use the method directly.

Sources and licences: [vendored skills](../vendored-skills.md).
