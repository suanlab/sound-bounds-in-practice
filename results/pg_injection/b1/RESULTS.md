# B1 results: quiet-host replication of the STATS-CEB timings

Registered in `PREREG.md` (2026-12-25, hashes in `PREREG.sha256`). Run on "Bigdata"
2026-12-25 15:02 to 2026-12-27 04:29 KST: five passes of the learned-estimator run (146 queries
each) and six blocks (61 queries each), all complete, none resumed, no query flagged high-load.
Raw files in `runs/` (`RAW.sha256`, equal on both hosts); the registration, driver and pooling
script as executed are in `registered/`. The `inputs` fields of the summaries name our working paths
(`research/breakthrough/jan/b1/`), where `out/` is this folder's `runs/`. All 11 predictions are confirmed.

Both hosts run the same plans (146 of 146 queries, every policy); the new host's native plans
take 0.63x the old host's time (geometric mean; 0.32-0.86 per query), so the two are separate
measurements. Times are never pooled across hosts.

## Part A: blocks (`a_summary.json`, `experiments/scripts/s3_analysis.py` unchanged)

| Comparison | Old host (S3) | New host, pooled [two-way 95%] | Prediction | Verdict |
|---|---|---|---|---|
| Upper guard | 1.011 | 1.010 [0.966, 1.050] | A1: in [0.95, 1.10] | confirmed |
| Floor | 1.032 | 1.032 [0.995, 1.086] | A1 | confirmed |
| Both guards | 1.044 | 1.043 [0.983, 1.108] | A1 | confirmed |
| True sizes | 1.310 | 1.306 [1.180, 1.459] | A2: >= 1.15, interval above 1 | confirmed |
| Bracket k = 2 | 1.203 | 1.204 [1.104, 1.329] | A3: truth > k2 > k8 > 1 | confirmed |
| Bracket k = 8 | 1.070 | 1.071 [1.014, 1.141] | A3 | confirmed |
| Certified order (set A) | 1.373 | 1.381 [1.139, 1.708] | A4: > 1.10 | confirmed |
| Certified with sampling | 0.354 | 0.346 [0.177, 0.596] | A5: < 1 | confirmed |

Median per-query max/min of the `native_raw` time over blocks: 1.04 (old host 1.36).

## Part B: learned estimators (`b_summary_*.json`, `b_judge_*.json`; pooled = `pooled.jsonl`)

| | Prediction | Old host (A1) | New host, pooled [95%] | Five passes | Verdict |
|---|---|---|---|---|---|
| B1 | NeuroCard raw -> upper >= 1.20, interval above 1 | 1.384 | 1.387 [1.230, 1.603] | 1.387-1.392 | confirmed |
| B2 | raw -> upper in [0.97, 1.05] | 1.025 / 1.021 / 1.004 | FLAT 1.029, DeepDB 1.018, BayesCard 1.002 | | confirmed |
| B3 | raw -> lower > 1; interval above 1 for >= 2 | 1.053 / 1.078 / 1.080 | FLAT 1.054 [1.008, 1.112], DeepDB 1.076 [1.021, 1.152], BayesCard 1.081 [1.036, 1.137] | | confirmed (3 of 3) |
| B4 | native -> truth in [1.20, 1.50] | 1.324 | 1.337 [1.222, 1.501] | 1.335-1.339 | confirmed |
| B5 | BayesCard native -> both > 1.10, interval above 1 | 1.264 | 1.269 [1.167, 1.421] | 1.266-1.271 | confirmed |
| B6 | signs of B1, B3 in >= 4 of 5 passes | | 5 of 5 | | confirmed |

Not predicted: native -> both guards for FLAT 1.161 [1.078, 1.277], DeepDB 1.114 [1.031, 1.229],
NeuroCard 1.086 [0.999, 1.201]; our instance's estimates, raw -> both 1.070 [1.012, 1.158].
No policy->plan mapping differs between passes (`pooled.pool.json`).

## What this does and does not show

- The ratios do not depend on the loaded host or on a single run: a second, idle host with a
  different CPU gives the same values to about 0.01, and five passes differ in the third decimal.
- The intervals are as wide as before. They come from the spread over queries, which repetition
  does not reduce; the small guard effects on our instance's estimates still include 1 (part A).
- Same binaries, same cluster copy, same plans: this is a replication of the timing, not of the
  planning or of the workload.
