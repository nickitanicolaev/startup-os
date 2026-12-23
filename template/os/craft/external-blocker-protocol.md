# External blockers

**When someone outside owes us something and three days pass without movement, the commitment becomes `🟠 escalate`, and the agent offers to draft the message.** Offering the draft is the action. Reporting the stall is not.

## What counts

An open commitment whose owner is neither the founder nor the agent: a developer, an advisor, a customer, a supplier. We can only chase it. It has a `Made` date and no due date, and its status is `chase`. The ledger is `wiki/states/commitments.md`.

## The steps

1. **Capture.** `/goodbye` writes a new outside commitment into the ledger with its owner and `Made` date.
2. **Age.** `/hello` counts the days. More than 3 without movement: `🟠 escalate (<N>d in chase)`.
3. **Offer.** "<Person> owes us <what>, 🟠 <N> days. Want me to draft the escalation?"
4. **Discharge.** When it arrives, the row moves to the discharged list with one line on the outcome.

## Why three days

A stalled question doesn't announce itself. Left alone, it surfaces when a date arrives and the work already depends on it. Day four leaves room to act.

Three days is a default. A commitment with a known date runs on that date. With an advisor or a new contact a nudge after three days can read as pushy, so use judgment. A draft to someone in `protected_people` needs the founder's request first.
