# Certificates under an observable non-emptiness rule (post-hoc)

The issue came from a simulated internal review (see the paper's AI-use statement).

Run on 2026-12-14. Offline, post-hoc recompute; no database access.

## Rule
- The paper floors every sampled count at 1, and sets a timed-out sample to 1, because the true sizes are positive.
- Here a sub-join's floor is max(L, 1) only if the query's own sampled final count is ≥ 1. For conjunctive equi-joins with per-relation filters (STATS-CEB, JOB-light), a non-empty result implies that every sub-join is non-empty.
- Otherwise the floor is the raw sampled count L, and 0 for a timed-out sample.
- Everything else is `experiments.scripts.plan_certificate_joint`, unchanged.
- Script: `experiments.scripts.plan_certificate_observable`. Comparison: `experiments.scripts.plan_certificate_observable_compare`, `compare.json`.

## Result: no certificate changes

| Benchmark, rate | Queries with a witness | LpBound × sample, ≤2× (C_out) | without the final result | SafeBound | max-degree |
|---|---|---|---|---|---|
| STATS-CEB, r = 0.25 | 137 of 140 | 77 → 77 (55.0%) | 39 → 39 | 78 → 78 | 50 → 50 |
| STATS-CEB, r = 0.10 | 137 of 140 | 57 → 57 (40.7%) | 22 → 22 | 59 → 59 | 41 → 41 |
| JOB-light, r = 0.10 | 67 of 67 | 35 → 35 (52.2%) | 7 → 7 | 25 → 25 | n/a |

The queries without a witness were not certified under the paper's rule either. So the ground-truth premise changes no reported certificate.

SafeBound's rows stay restricted to 138 queries. Its violations can only be found with the truth, so LpBound, which is sound by construction, stays the primary row. That much is already in the paper.
