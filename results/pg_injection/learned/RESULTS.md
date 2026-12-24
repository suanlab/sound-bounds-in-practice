# Learned estimators executed on STATS-CEB with sound guards: results of the registered run (internal name: A1)

Judged 2026-12-23 against `registered/PREREG.md` (frozen 2026-12-14 21:44 KST, hash in `registered/PREREG.sha256`).

**Run.** 146 of 146 queries, finished 2026-12-15 05:48 KST, before the stop rule. No crash. Truth injection verified on all 146. No query was flagged `high_load` (the flag is set at query start, threshold 60).

**Files.** `stats_inject_learned.jsonl` (raw), `summary.json` (`analyze_injection`, unchanged), `judge.json` (`experiments.pg_injection.learned_vs_native`: native-relative pairs, timeouts, load sensitivity), `judge_cout.json` (`experiments.pg_injection.learned_vs_native_cout`: true C_out of raw and guarded plans against native).

All speed-ups are geometric means of capped times over 146 queries, with query-clustered 95% intervals (10,000 replicates, seed 0).

## Precondition P0 (from 12-14)

Plan under per-sub-plan hints equals the plan under Han et al.'s per-call replay on 143 (BayesCard), 142 (DeepDB), 142 (FLAT) and 144 (NeuroCard) of 146 queries. All are above the 90% threshold.

## Main table

| Source | native → raw | raw → upper | raw → lower | raw → bi | raw → truth | native → bi |
|---|---|---|---|---|---|---|
| PostgreSQL (in-context) | 1.00 [0.98, 1.03] | 1.01 [0.99, 1.04] | 1.05 [1.00, 1.13] | 1.06 [1.01, 1.15] | 1.32 [1.20, 1.48] | 1.07 [1.01, 1.15] |
| BayesCard | 1.17 [1.06, 1.31] | 1.00 [1.00, 1.01] | 1.08 [1.04, 1.14] | 1.08 [1.04, 1.14] | 1.14 [1.08, 1.21] | 1.26 [1.16, 1.41] |
| DeepDB | 1.01 [0.90, 1.14] | 1.02 [1.00, 1.05] | 1.08 [1.02, 1.15] | 1.10 [1.04, 1.18] | 1.31 [1.21, 1.43] | 1.11 [1.03, 1.23] |
| FLAT | 1.08 [0.99, 1.18] | 1.03 [0.99, 1.08] | 1.05 [1.01, 1.11] | 1.07 [1.01, 1.14] | 1.22 [1.13, 1.34] | 1.16 [1.07, 1.27] |
| NeuroCard | 0.78 [0.67, 0.89] | 1.38 [1.23, 1.58] | 1.00 [1.00, 1.00] | 1.38 [1.23, 1.58] | 1.71 [1.51, 1.98] | 1.07 [0.99, 1.18] |

True C_out of the executed plans (load-free; same pairs, from `summary.json`):

| Source | native → raw | raw → upper | raw → lower | raw → bi | raw → truth |
|---|---|---|---|---|---|
| PostgreSQL (in-context) | 1.00 | 1.00 [0.97, 1.02] | 1.05 [1.00, 1.13] | 1.04 [0.99, 1.14] | 1.20 [1.08, 1.40] |
| BayesCard | 1.13 [1.03, 1.31] | 1.01 [1.00, 1.02] | 1.01 [1.00, 1.02] | 1.02 [1.00, 1.03] | 1.06 [1.01, 1.14] |
| DeepDB | 1.02 [0.92, 1.16] | 1.03 [0.99, 1.07] | 1.03 [1.01, 1.07] | 1.06 [1.01, 1.12] | 1.17 [1.08, 1.29] |
| FLAT | 1.01 [0.91, 1.11] | 1.05 [0.99, 1.14] | 1.03 [1.00, 1.06] | 1.08 [1.01, 1.17] | 1.19 [1.08, 1.34] |
| NeuroCard | 0.78 [0.62, 0.95] | 1.36 [1.13, 1.69] | 1.00 [1.00, 1.00] | 1.36 [1.13, 1.69] | 1.53 [1.27, 1.92] |

(native → raw leaves out 3 queries whose native plan has a join outside the sub-plan list.)

Plans changed by the guard (raw → guard, of 146): upper 23 / 5 / 24 / 16 / 138; lower 16 / 16 / 16 / 9 / 0 (PostgreSQL, BayesCard, DeepDB, FLAT, NeuroCard).

Share of the raw → truth headroom that the two-sided guard recovers, on the log scale: PostgreSQL 22%, BayesCard 63%, DeepDB 36%, FLAT 32%, NeuroCard 61%. (Descriptive; not registered.)

## Predictions

| # | Prediction | Outcome | Verdict |
|---|---|---|---|
| P1 | NeuroCard raw → upper at least 1.5×, CI low above 1; floor changes at most 5% of plans | 1.38× [1.23, 1.58]; floor changes 0 of 146 | **Not confirmed.** The interval excludes 1 and the floor is inert, but the point estimate is below the registered 1.5×. |
| P2 | The guard that fires more gives the larger speed-up | NeuroCard yes (1.38 vs 1.00); BayesCard yes (1.08 vs 1.00); FLAT no (upper 1.03 vs lower 1.05); DeepDB no (upper 1.02 vs lower 1.08) | **2 of 4.** For FLAT and DeepDB the upper guard fires more often but the floor does more. |
| P3 | raw → bi is below raw → truth | 1.08 < 1.14; 1.10 < 1.31; 1.07 < 1.22; 1.38 < 1.71 | **4 of 4.** |
| P4 | native → bi at most 1.10× | BayesCard 1.26; FLAT 1.16; DeepDB 1.11; NeuroCard 1.07 | **1 of 4. Falsified.** Guarded BayesCard, FLAT and DeepDB plans are faster than PostgreSQL's own. |
| P5 | native → truth within [1.21, 1.48] | 1.32× [1.21, 1.49] | **Confirmed.** |

Score: P3 and P5 confirmed, P2 half, P1 and P4 not.

## What it says

1. **For the three estimators that err in both directions, the floor gives a small speed-up in time and almost none in join work.** For BayesCard, DeepDB and FLAT the floor alone gives 1.05–1.08× in time, each interval above 1; the upper guard gives 1.00–1.03×. In true C_out the floor gives only 1.01–1.03×. So the floor's gain is a timing effect (operator and access-path choice), as the paper already found for PostgreSQL's own estimates; it is not less join work.
2. **The upper bound helps the one overestimator.** NeuroCard's plans run at 0.78× the speed of PostgreSQL's own (about 29% more time); the upper guard changes 138 of 146 plans and brings them to parity with native (1.07 [0.99, 1.18]). This holds in C_out too (1.36).
3. **Guards leave most of the headroom.** The two-sided guard recovers 32–63% of each learned source's headroom on the log scale, and 22% of PostgreSQL's.
4. **P4 was wrong by its registered criterion, but only BayesCard's lead over native is robust.** The paper says guarded published PostgreSQL estimates are 0.95–1.06× of native plans. For three learned sources the guarded plans exceed the predicted 1.10× in time (1.11–1.26×). In true C_out (`judge_cout.json`, 143 queries) native → bi is 1.15 [1.04, 1.33] for BayesCard, 1.09 [1.00, 1.22] for FLAT, 1.08 [0.99, 1.22] for DeepDB and 1.07 [0.97, 1.20] for NeuroCard. On the quiet-start queries DeepDB's lead in time is 1.04 [0.98, 1.11]. So the abstract and conclusion name BayesCard only. Most of BayesCard's lead comes from the raw estimates (1.17× in time, 1.13× in C_out), not from the guard (1.08×).
5. **P1's magnitude was too high.** 1.38×, not 1.5×.

## Sensitivity

The registered sensitivity (drop `high_load` queries) is empty: none was flagged. The three below follow `experiments.pg_injection.timing_sensitivity` (quiet start: 1-minute load at most 30; times re-capped at 60 s) plus one without the 6 queries on which some plan hit the 300 s cap. They are not registered.

| Quantity | all (146) | quiet start (103) | cap 60 s (146) | no capped query (140) |
|---|---|---|---|---|
| native → truth | 1.32 | 1.17 | 1.32 | 1.32 |
| BayesCard raw → lower | 1.08 [1.04, 1.14] | 1.08 [1.03, 1.15] | 1.08 [1.03, 1.13] | 1.08 [1.04, 1.14] |
| DeepDB raw → lower | 1.08 [1.02, 1.15] | 1.05 [1.00, 1.13] | 1.07 [1.02, 1.15] | 1.08 [1.02, 1.16] |
| FLAT raw → lower | 1.05 [1.01, 1.11] | 1.02 [0.98, 1.06] | 1.05 [1.01, 1.11] | 1.06 [1.01, 1.12] |
| NeuroCard raw → upper | 1.38 [1.23, 1.58] | 1.25 [1.16, 1.35] | 1.36 [1.23, 1.53] | 1.34 [1.22, 1.49] |
| native → BayesCard raw | 1.17 [1.06, 1.31] | 1.05 [0.98, 1.12] | 1.17 [1.07, 1.32] | 1.16 [1.05, 1.32] |
| native → BayesCard bi | 1.26 [1.16, 1.41] | 1.14 [1.08, 1.21] | 1.26 [1.16, 1.41] | 1.27 [1.16, 1.42] |
| native → DeepDB bi | 1.11 [1.03, 1.23] | 1.04 [0.98, 1.11] | 1.12 [1.03, 1.23] | 1.11 [1.02, 1.23] |
| native → FLAT bi | 1.16 [1.07, 1.27] | 1.09 [1.03, 1.16] | 1.15 [1.07, 1.27] | 1.15 [1.07, 1.27] |
| native → NeuroCard bi | 1.07 [0.99, 1.18] | 1.04 [0.98, 1.11] | 1.08 [0.99, 1.19] | 1.07 [0.98, 1.18] |

- **Timeouts do not drive anything.** Re-capping at 60 s or dropping the 6 capped queries moves no figure by more than 0.04.
- **The quiet-start set is a different set of queries, not a cleaner measurement.** The 43 queries that started above load 30 are consecutive ids (the host was busy for stretches), and they carry most of the headroom. v3, run at another time, shows the same split on the same ids: native → truth 1.17 (103 quiet-in-A1 queries) and 1.86 (the other 43), against A1's 1.17 and 1.80. Native and truth plans equal v3's on all 146 queries. A1's native times are 1.17× v3's on average, which cancels in ratios.
- **What weakens on the quiet-start set:** FLAT's floor (1.02, interval includes 1) and DeepDB's guarded plans against native (1.04, includes 1). BayesCard's floor, NeuroCard's upper guard, and guarded BayesCard and FLAT plans beating native all hold.

## Deviations from the registration

- `guarded_vs_native` hardcodes the `postgres_*` policies and the v3 file name, so it cannot read this run. `learned_vs_native` computes the same statistic (geo-mean of native / policy, query-clustered bootstrap, 10,000 replicates, seed 0) for the A1 policies.
- `PREREG.sha256` re-verified on 2026-12-23 in our working tree: all 11 files OK. In this repository only 5 of the 11 are present; the 6 estimate files are not redistributed and must be rebuilt (`experiments.pg_injection.learned_build_estimates`; hashes in `MANIFEST.json`).
- `registered/PREREG.md` and the registered scripts name our working paths (`research/breakthrough/jan/a1/…`); the same files are here under `results/pg_injection/learned/`.
- The freeze time in `PREREG.sha256` is our own statement. The registration was not deposited with a public registry.

## Timeouts (300 s cap), per policy

native 5; truth 4; every PostgreSQL-source policy 5; BayesCard 4 each; DeepDB 5 (bi_hat 4); FLAT 4 each; NeuroCard raw and lower 6, others 5; lpbound_est 5; lhat_est 2 (of 128).

## Limits

- One run, three interleaved repetitions, shared host.
- The estimates are Han et al.'s published per-call values reduced to one value per sub-plan (first call). P0 shows this gives Han's plan on 97–99% of queries.
- STATS-CEB only; JOB-light was not run for these sources.
- `registered/PREREG.md` cites "review issues": these are from a simulated internal review (see the paper's AI-use statement), not from peer review.
- The floor is the r = 0.10 sound sample floor, counted offline; its cost is not in these times (as in the paper's §6).
