---
name: statement-window
description: Compare signed batch totals against independently supplied bank statement totals.
---
# Statement scope

For an independent bank window, compare signed cents by exact account and currency over a defined start-inclusive, end-exclusive posting window. A bank tie does not establish allocation. Missing scope, out-of-window rows, or unresolved imported rows prevent a match claim. Collapse identical copies of the same accounting event only after validating every copy. Hold conflicting copies and preserve signed reversals.
