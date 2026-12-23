# Capturing what pilots teach

**Feedback from pilots and evaluations goes `raw/` → `/ingest` → `wiki/signals/`, and only a concrete product gap becomes a task.** No extra tool. A separate findings list would split the signal and drift from both.

## The route

1. **Capture.** The filled questionnaire or call notes land in `raw/customer-calls/`. This is what the customer really said.
2. **Synthesize.** `/ingest` turns each finding into a signal page with `source_type: customer-call` and a severity: something missing for several customers, a reaction to a price, a part nobody opens.
3. **Act.** When a finding means a change, create a task that links to the signal. The signal is the why, the task is the do.

## Reading the result

- **A handful of customers gives a direction, not a verdict.** It can't prove product-market fit. See the 40% test in [stage gates](stage-gates.md).
- **Separate what they did from what they said.** Use without the valuable action (a saved result, a call, a payment) is not success.
- **Watch for friendly samples.** Customers who came through a friend or an advisor are kinder than strangers.
- **Keep your promise on names.** If you told customers their answers stay private, the signal has the pattern and not the name.
