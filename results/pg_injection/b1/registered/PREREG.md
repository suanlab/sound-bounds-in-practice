# B1 pre-registration: quiet-host replication of the STATS-CEB timings

Registered 2026-12-25 (KST), before any registered query was timed on the new host.
`PREREG.sha256` holds the hashes of this file, the driver `run_b1.sh`, the pooling script
`pool_passes.py` and `harness_code.sha256` (the 139 harness scripts, equal on both hosts).
The hashes fix the content; that they predate the run rests on our word.

**Smoke test before freezing.** The block runner ran once on queries 1, 11 and 99 (none
registered, as in S3) to check the server, the pinning and the runner. Nothing else was timed.

## Why

The simulated review of r8 (`review_sim/vldb_20261224/`) kept one objection from R1 and R4: every
timing comes from one loaded, shared host, and the learned-estimator run (§6.4) is a single run.
B1 repeats both timed experiments on a second, idle host.

## What has already been seen

- All results of the paper's host (v3, the six S3 blocks, the learned run and its analyses).
- On the new host, planning only: `check_native_reproduction`, `learned_callseq` and
  `learned_replay_check` give files byte-identical to the recorded ones (run with the port
  edited in the scripts; the scripts were then restored and their hashes checked).

## Host and server

- Host "Bigdata": 2 x Xeon Gold 6258R (56 cores, 112 threads), 502 GB, Ubuntu 22.04; one-minute
  load about 2 before the run. Other accounts exist; the load is logged per query.
- Server: the PostgreSQL 13.1 install tree copied from the paper's container (1,541 files, hashes
  checked) and a physical copy of its cluster (`pg_basebackup`). The `pg_stats` and
  `pg_class` digests of both databases equal the source's. Configuration unchanged
  (`shared_buffers = 4GB`, no parallel workers), port 55440, localhost only.
- Pinning: server on CPUs 2-27 (NUMA node 0), client on CPUs 30-55 (node 1). `PYTHONHASHSEED=0`.
- Code: the repository's scripts unchanged; the port is passed with `--dsn`.

## Part A: block run (as S3)

`experiments.pg_injection.run_blocks_s3`, design `docs/vldb_2027/S3_DESIGN.json` (61 queries), six
blocks, 3 timed rounds, 300 s cap, as registered for S3. Differences from S3, all forced by the host:
no 3 h gap between blocks; the load gate is 8 instead of 60; the server is restarted with `pg_ctl`.
Analysis: `experiments/scripts/s3_analysis.py`, unchanged. A block is valid if all 61 queries finish;
fewer than 4 valid blocks is *inconclusive*.

Predictions (pooled point estimates on this host):

- **A1** upper guard, floor and both guards against `native_raw` each lie in [0.95, 1.10].
- **A2** true sizes against `native_raw`: at least 1.15, two-way interval above 1.
- **A3** true sizes > bracket k = 2 > bracket k = 8 > 1.
- **A4** certified order against native (set A): above 1.10.
- **A5** certified order with same-block sampling against native: below 1.

## Part B: learned estimators (as A1)

`experiments.pg_injection.learned_run` with the registered A1 arguments
(`--estimators native,bayescard,deepdb,flat,neurocard --native-csv
results/pg_injection/v2/native_incontext_estimations.csv --tau 1 --always-reps`), `--max-load 8`,
146 queries, five passes, the server restarted before each.
Analysis per pass: `analyze_injection` and `learned_vs_native`, unchanged. Pooled: for each query and
plan, the median over passes of the pass's value; then the same geometric mean and query-clustered
bootstrap (10,000 replicates, seed 0). A plan is pooled as censored when censored in more than half of the passes
(`pool_passes.py`).
Fewer than 3 complete passes is *inconclusive*.

Predictions (pooled point estimates on this host):

- **B1** NeuroCard, raw -> upper: at least 1.20, interval above 1.
- **B2** FLAT, DeepDB, BayesCard, raw -> upper: each in [0.97, 1.05].
- **B3** FLAT, DeepDB, BayesCard, raw -> lower: each above 1.00; interval above 1 for at least two.
- **B4** native -> truth: in [1.20, 1.50].
- **B5** BayesCard, native -> both guards: above 1.10, interval above 1.
- **B6** the signs of B1 and B3 hold in at least 4 of 5 single passes.

## Schedule and stop rules

Order: pass 1, blocks 1-2, pass 2, blocks 3-4, pass 3, blocks 5-6, pass 4, pass 5.
Nothing starts after 2026-12-29 12:00 KST; what is complete by then is analysed and the shortfall
reported. No query, pass or block is dropped for any other reason. Queries flagged `high_load`
are kept and counted; a sensitivity analysis without them is reported.

## Reporting

Every row above is reported, whatever its outcome. Times from the two hosts are never pooled and
absolute times are not compared; the new host is reported as a replication of the ratios.
