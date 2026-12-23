# A1 pre-registration: learned estimators executed on STATS-CEB, with sound guards

Registered 2026-12-14 (KST), before any A1 query is executed. The hash of this file goes in `PREREG.sha256`.

This responds to review issue I2: no learned estimator was executed on STATS-CEB, and the paper's §6.3 says the LpBound files allow 5 of 146 queries only.

## What has already been seen (input data, not outcomes)

**Han et al.'s per-call learned estimates.** The repo is `End-to-End-CardEst-Benchmark` at commit 670cb8d: BayesCard, DeepDB, FLAT and NeuroCard, 2,603 lines each.
- The lines are positional: line k of query q is fed to the planner's k-th join-size call.
- Our build makes exactly 2,603 calls, with the same count for every one of the 146 queries (`step0/callseq_out.json`).
- At all 1,520 positions where LpBound's BayesCard file has the relation set, Han's value equals it to the 3 significant digits of that file (`step0/posalign_tol_out.txt`).
- Every one of the 2,577 LpBound sub-plans is sized by exactly one call.

**Per-sub-plan value.** Each sub-plan takes the value fed at the first call that sizes its relation set (`a1/build_estimates.py`; `a1/estimates/MANIFEST.json` holds the sha256 of every input). This is the same reduction the paper uses for PostgreSQL's in-context estimates.

**Direction and q-error, offline** (`a1/direction.json`, query level, τ = 1, floor = sound r = 0.10 sample):

| Estimator | Under | p95 none / upper / both | Upper fires | Floor fires |
|---|---|---|---|---|
| NeuroCard | 4.8% | 2.6e8 / 1,132 / 1,132 | 68.5% | 0.7% |
| FLAT | 45.9% | 202 / 93.7 / 42.8 | 19.2% | 8.2% |
| DeepDB | 47.3% | 315 / 172 / 56.4 | 13.0% | 7.5% |
| BayesCard | 58.9% | 113 / 110 / 17.2 | 4.8% | 17.1% |

The NeuroCard and FLAT rows reproduce Table 2 of the paper (5%, 2.6e8, 1,135; 46%, 204 / 94.4 / 43.0). This is the check that the mapping is right.

**v3 in-run values for PostgreSQL** (`results/pg_injection/v3/stats_summary.json`):
- native → truth: 1.346× [1.229, 1.510]
- native_raw → bi: 1.072×

## Protocol

**Harness.** `experiments.pg_injection.inject_plans`, unchanged, run through `a1/run_a1.py`, which points the STATS workload at `a1/estimates/`. Arguments:

```
--estimators native,bayescard,deepdb,flat,neurocard
--native-csv results/pg_injection/v2/native_incontext_estimations.csv
--tau 1 --always-reps --max-load 60
--output research/breakthrough/jan/a1/stats_inject_learned.jsonl
```

These match v3: 3 interleaved reps, a 300 s cap, and lower = `results/pg_injection/subset_counts.jsonl` (r = 0.10).

**Policies per query.**
- native (no hints), truth, lpbound_est, lhat_est;
- for each source: raw, upper, lower, bi, bi_hat.
- native and truth run in the same run, as within-run baselines.

**Machine.** `taskset -c 0-35`, `PYTHONHASHSEED=0`. Other users load the host; the harness logs the load average per query.

**Analysis.** `experiments.pg_injection.analyze_injection` (geometric-mean speed-up of capped times, query-clustered bootstrap, 10,000 replicates, seed 0) and `guarded_vs_native`, both pointed at the A1 output. Every speed-up is of capped times, as in the paper.

## Precondition P0 (planning only, run before execution)

`a1/replay_check.py`: for each learned estimator, the plan under per-sub-plan hints equals the plan under Han's own per-call replay (`ml_joinest_fname`).

- **Threshold:** at least 90% of queries per estimator.
- **If any estimator falls below:** that estimator's execution results are reported as "per-sub-plan reduction of Han's estimates", not as Han's protocol. The run proceeds either way.

## Predictions

Each prediction is judged on point estimates, with intervals reported.

**P1, NeuroCard (overestimator).**
- The upper guard speeds up NeuroCard's plans by at least 1.5× (geo, raw → upper), with the CI lower end above 1.
- The floor alone (raw → lower) changes the plan on at most 5% of queries.

**P2, the guard that fires more does more.** For each learned estimator, the guard with the higher query-level fire rate in the table above gives the larger raw → guard geo speed-up:
- upper for NeuroCard, FLAT and DeepDB;
- lower for BayesCard.

Judged per estimator, and reported as k of 4.

**P3, the thesis on learned sources.** For each learned estimator, raw → bi recovers less than the full raw → truth headroom: the bi speed-up is below the truth speed-up, by point estimate. Reported as k of 4.

**P4, guarded learned plans do not beat PostgreSQL's own plans by much.** For each learned estimator, native → bi has a point estimate of at most 1.10×. This mirrors the paper's 0.95–1.06× for the published PostgreSQL estimates. Reported as k of 4.

**P5, in-run replication of the headroom.** native → truth lies within ±10% of v3's 1.346×, that is in [1.21, 1.48]. This also bears on review issue I5.

**Not predicted, reported descriptively:**
- headroom per learned source (raw → truth);
- the bi_hat policies;
- timeouts and crashes per policy;
- the high-load share.

## Exclusions and stop rules

- Queries flagged `high_load` are kept, as in v3, and reported. A sensitivity analysis without them is reported too.
- If the run cannot finish by 2026-12-20 23:59 KST, the queries done by then are analysed and the shortfall reported. No query is dropped for any other reason.
- No result of this run is used to change the policies, τ, the floor or the analysis.
