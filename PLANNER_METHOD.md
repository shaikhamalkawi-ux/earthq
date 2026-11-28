# earthQ Planner — multi-target, multi-measurement design (1.1.0)

This extension retains the vertical 1D model and independent bounded errors in METHOD.md; no physical-transfer or novelty claim is made.

## Exact nonadaptive diameter reduction
Let D be the feasible difference-constraint graph, including the fixed datum, with finite shortest path distances d(a,b). Make two copies A and B. Instead of identifying their datum vertices, connect the two datum vertices by zero-weight edges in both directions. For each chosen future measurement c with absolute error bound e_c add both cross edges of weight 2e_c between its copies. The joint future reading vector exists if and only if both models satisfy the old readings and their candidate times differ by at most 2e_c at each chosen depth (intersection of independent reading intervals). There is no probability model or shared bias in this statement.

For a scalar target t, its largest conditional diameter over all compatible future observations is the shortest distance from t_B to t_A in the two-copy graph. Feasibility and attainability follow from the distance potential, shifted to the common datum; piecewise admissible slownesses realize the finite node differences as in METHOD.md.

Every path from t_B to t_A crosses at least once. Pick any crossing c (including the datum). Project the prefix and suffix to the original graph, dropping the remaining crossings, whose weights are nonnegative. Their projected lengths are at least d(t,c) and d(c,t). Hence every path costs at least the minimum, over available crossings, of d(t,c)+2e_c+d(c,t). Conversely one crossing combined with base shortest paths realizes every such value. Therefore

W_t(S) = min(W_t(empty), min_{c in S} [d(t,c)+2e_c+d(c,t)]).

Half of this diameter is the uniform worst-case midpoint absolute error for that scalar target. Multiple targets can all meet their coordinatewise requirements under every compatible future observation iff each individual worst-case half-width meets its own goal; the worst cases need not occur for the same reading vector. No claim about vector Euclidean error is made. For one scalar target, adding several independent readings cannot improve this worst-case diameter beyond the best individual reading; this does not say that actual post-observation widths cannot improve.

## Decision logic
Additive nonnegative integer cost units; optional integer budget. Enumerate all subsets of at most 16 available candidates; targets max 12, readings max 100, layers max 20. Select the least cost strict numerical success, ties by number of options and deterministic subset mask. If none under budget, compare to the least cost strict success without budget. If even all available sites fail a target beyond tolerance, no available design exists in this fixed model. If tolerance prevents a definite decision, HOLD. Fallback minimizes maximum positive absolute excess over per-target goals (ms), ties numerically by cost, count and mask. Not a relative-error or probabilistic criterion.

Numbers use IEEE-754, not interval arithmetic. Success requires h < goal - tolerance, and failure h > goal + tolerance; boundary is HOLD. Tolerance as in METHOD.md, including candidate errors in the time scale. Report whether the minimum cost under relaxed threshold equals the strict one; otherwise cheaper boundary cases remain unresolved. Negative cycles or unclear numerical consistency fail closed. Costs must be integers in a common unit (e.g. cents); no costs inferred. Current and prospective pointwise bounds are conditional, not field guarantees.

## Verification
A separate full doubled-graph Bellman–Ford oracle retained all crossings and independently inserted layer interfaces. It was compared against the reduction for every subset and target in 161 fixed-seed synthetic cases, including the educational example. All comparisons and cost minima matched within 2e-7 ms. See planner-verification.json and tests/verify_planner.cjs. No new field evidence or comparison to 2D nonlinear solvers is claimed. This is an application of difference constraints and exhaustive finite selection; global novelty is not asserted.
