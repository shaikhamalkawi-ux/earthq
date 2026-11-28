# earthQ Checkshot: model and computation

This browser tool evaluates a **one-dimensional, fixed vertical-path model**.
It is a practical implementation of bounded-error recovery by difference
constraints. It does not claim a new shortest-path algorithm, a new general
recovery theorem, or independent field validation.

## Units, datum, and admissible physical models

Depth `z` is in metres; velocity is in metres per second; time is in
**one-way milliseconds**. The datum is fixed: `T(0) = 0`. Input readings must
already use that datum. Raw two-way travel times, an unknown trigger delay,
deviated-well measured depth, or finite source offset are not interchangeable
with these inputs.

Every layer supplies positive velocity bounds `vmin <= vmax`. Layers cover
the full depth range, start at zero, and meet without gaps or overlaps. The
actual velocity may vary arbitrarily with depth within those bounds; it need
not be constant within a layer. Define slowness in milliseconds per metre:

\[
  \ell(z)=1000/v_{\max}(z),\qquad u(z)=1000/v_{\min}(z),
  \qquad T(z)=\int_0^z s(q)\,dq,\quad \ell\le s\le u.
\]

Reading `i` imposes `|T(z_i) - y_i| <= e_i`, where `e_i` is a nonnegative
**hard error bound**, not a standard deviation. Errors may independently
take any value inside their intervals. Specific shared-bias, covariance, or
probability models are not represented. Providing bounds that contain all
correlated errors is still conservative, but does not exploit correlation.

The vertical path is an assumption. The app does not solve a two- or
three-dimensional first-arrival, refraction, multipath, or wave-equation
problem. Geological velocity bounds and measurement bounds require an
independent justification for a real site. A feasible mathematical interval
does not itself validate those assumptions.

## Current target interval

Build an ordered node set containing the surface, all reading depths, the
target depth, and candidate depths. For neighbouring depths `a < b`, let

\[
 L_{ab}=\int_a^b \ell(z)\,dz,\qquad
 U_{ab}=\int_a^b u(z)\,dz.
\]

Piecewise constant velocity **bounds** make these integrals elementary,
including when an interval crosses layer boundaries. Add constraints

\[
 L_{ab}\le T_b-T_a\le U_{ab}.
\]

These finite constraints are equivalent to the continuous model at the
selected depths. To see sufficiency, choose on each neighbouring interval
`s = ell + alpha (u - ell)`, with a suitable `alpha` in `[0,1]`. This realizes
any allowed integral. Intervals can be joined because the model does not
impose additional velocity smoothness or coupled geological parameters.

A directed edge `a -> b` with weight `w` means `T_b - T_a <= w`.
Use edges `a -> b` of weight `U_ab`, `b -> a` of weight `-L_ab`, and for
each reading use `0 -> i` of weight `y_i + e_i` and `i -> 0` of weight
`-y_i + e_i`. Here node `0` is the fixed surface datum.

Let `d(a,b)` be shortest-path distance. In exact arithmetic a negative cycle
means the assumptions and readings cannot all hold. Otherwise the exact
target extrema are

\[
 T_t^{\min}=-d(t,0),\qquad T_t^{\max}=d(0,t).
\]

Every graph path gives an upper bound by summing constraints. Sharpness
follows by using a shortest-distance potential as a feasible assignment:
`T_i = d(a,i) - d(a,0)` attains the maximum allowed difference from node
`a` to any chosen node. All nodes here are mutually reachable through the
geological chain.

The midpoint is a minimax scalar estimate under absolute loss. Its worst
allowed absolute error is half the interval width. This is neither a
confidence level nor a probability of error. The UI's requested `goal` is
this **half-width**, so a goal of `5 ms` means a desired `±5 ms` bound and
a full interval no wider than `10 ms`.

## One additional measurement before its value is known

For each candidate, the app reports the **largest remaining target width
over all possible compatible future readings**. It does not guess the
future value or claim a future midpoint.

Take two admissible copies `A` and `B` of the current model. Both satisfy
the same existing observations. A proposed reading at depth `c` with error
bound `e` can be compatible with both copies exactly when

\[
 |T_c^A-T_c^B|\le 2e.
\]

This equivalence follows because the two possible-reading intervals
`[T_c^A-e,T_c^A+e]` and `[T_c^B-e,T_c^B+e]` intersect exactly under that
condition. Thus the worst remaining target diameter is the maximum of
`T_t^A-T_t^B` in the two-copy graph with a common fixed datum and two
cross-copy edges of weight `2e` at `c`.

For a single added measurement this simplifies exactly to

\[
 \boxed{W_{\rm new}(c,e)=\min\{W_{\rm current},
                   d(t,c)+2e+d(c,t)\}.}
\]

The shortest path from `t_B` to `t_A` either passes through the common
datum (cost `W_current`), or crosses from `c_B` to `c_A` (cost
`d(t,c)+2e+d(c,t)`). A shortest path can be chosen without cycles. A path
using the other cross edge and visiting both copies of `c` adds a
nonnegative cycle; a visit through the datum can be replaced by the
corresponding base shortest path. Therefore these two alternatives exhaust
the optimum. The shortest-path potential proves attainability in the
two-copy feasible set. Their candidate-time intervals then have a common
reading, so the bound is attained for some compatible future reading.

This exact one-candidate calculation is **not** a guarantee of globally
optimal placement of multiple devices. It does not model shared deployment
costs, accessibility, drilling risk, or costs outside the supplied table.

## Recommendation and costs

All candidate rows are evaluated, including rows exceeding the entered
budget. A candidate is affordable only when `cost <= budget`; omitted or
`null` budget means no limit. Cost units are arbitrary but must be consistent.
The app does not infer market prices.

`best` is the affordable candidate with the smallest prospective width;
numerical ties are broken by lower cost and then identifier.
`cheapestMeetingGoal` is the cheapest affordable **single** candidate whose
prospective half-width strictly clears the requested goal by the numerical
tolerance. When the current measurements already meet the goal,
`noAdditionalMeasurementNeeded` is true. The best candidate table may still
be inspected for further precision.

Candidate feasibility is represented by the list itself: remove depths
that are inaccessible or prohibited. The app does not infer geological or
operational access restrictions from a depth value.

## Curves

The plotted envelope is evaluated at regular depths, layer interfaces,
reading depths, candidate depths, and the target. At any added depth `z`,
each graph node gives upper and lower bounds by propagating its tight
interval through the integrated geological bounds. Taking their minimum
and maximum, respectively, gives the exact interval at `z` in real
arithmetic. The drawing connects these samples; a rendered line is not a
claim of additional geological resolution.

## Numerical and input policy

The implementation uses dependency-free JavaScript and IEEE-754 double
precision, with Floyd–Warshall for all-pairs shortest paths. The core graph
has at most `118` distinct depths (surface, target, 100 readings, 16
candidates). It is not a directed-rounding interval-arithmetic proof.

The reported tolerance in milliseconds is

```
max(1e-9, 64 * Number.EPSILON * (nodeCount + 1) * timeScale)
```

where `timeScale` is at least the maximum prior total travel time and all
reading upper bounds. This is a numerical comparison policy, not a rigorous
roundoff certificate. Negative cycles below minus that tolerance produce
`INCONSISTENT_MODEL`. Reversed extrema within tolerance are collapsed to
their midpoint and recorded as `roundoffAdjusted`. Any negative diagonal
within tolerance, or any such adjusted extrema, sets
`feasibilityStatus = numerical-boundary`: all PASS flags are suppressed and
no goal-meeting recommendation is issued. Thus the calculator does not
certify feasibility by silently absorbing a small contradiction. The
numbers in that state are diagnostic only. A half-width within the
tolerance of the requested goal also has status `borderline` and is not
marked as meeting the goal.

Input limits are 100 readings, 20 profile layers, and 16 candidate rows.
Excess inputs are rejected, never sampled or silently discarded. Inputs
must be finite numbers; layers must cover the selected depths; negative
depths, times, errors, costs, or goals are rejected. Reading rows at the
same depth are allowed and impose their joint interval intersection.

The numerical engine does not store or transmit readings. Storage and
export behavior belongs to the interface. This method file concerns the
browser calculator only; the project's separate two-dimensional research
benchmarks and unresolved physical-transfer questions remain separate.


## Multi-target extension
See [PLANNER_METHOD.md](PLANNER_METHOD.md) for a separate nonadaptive multi-measurement planner. The one-measurement interface and its engine are unchanged.
