# Design

## Policy model
Five check families run over two extracts (query history, grants) plus
the warehouse inventory in config: sizing, auto-suspend/resume,
resource-monitor coverage, cost share, and RBAC breadth. Each check
emits findings with severity `high`, `medium`, or `low`.

## Sizing heuristic
A warehouse is undersized when queued share exceeds the policy cap or
remote spill is present in more than the allowed share of queries.
It is oversized when utilisation is below the floor and there is no
queueing. One step on the size ladder per recommendation: sizing jumps
of several steps are how budgets get wasted.

## Severity
High: no resource monitor, broad RBAC grant, no auto-suspend.
Medium: oversized / undersized warehouse, spend share over budget.
Low: suspend delay above target but below the hard cap.
