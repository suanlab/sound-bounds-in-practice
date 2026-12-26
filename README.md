# Supplemental material — "Sound Cardinality Bounds in Practice: Guards, Estimates, and Plan Certificates [Experiment, Analysis & Benchmark]" (PVLDB Vol. 20 / VLDB 2027)

The directory `docs/icde_2027/` keeps its name from an earlier, never-submitted target: the hash files of the
frozen predictions and the pre-registration record those paths.

## Start here
| File | What it is |
|---|---|
| `docs/icde_2027/REPRODUCE.md` | every number → command → output file |
| `docs/icde_2027/CLAIMS_EVIDENCE.md` | every claim → value, interval, status (post-hoc items marked) |
| `docs/vldb_2027/paper.tex` | the submission's source (PVLDB template). The supplement archive also holds `paper.pdf`; the public repository carries the source only. |
| `docs/AUDIT_REPAIR_LOG.md`, `results/SUPERSEDED.md` | defects in our own pipeline and the results they invalidated |
| `docs/c4_preregistration.md` | the pre-registered plan-certificate study whose two rules failed (one unattainable by construction, one at the sample rate used) |
| `docs/icde_2027/PREDICTIONS.md`, `PREDICTIONS_RESULTS.md` | predictions frozen before the post-hoc mechanism analyses, and how each fared |
| `docs/icde_2027/PREREGISTRATION_JOBRANGE*.md` | the held-out JOB-range pre-registration and its two addenda (each with a `.sha256` file); results in `results/heldout_jobrange/confirmatory_results.json` |
| `docs/vldb_2027/PREDICTIONS_PG16*.md` | predictions frozen for the PostgreSQL 16 replication and how each fared; results in `results/pg_injection/pg16*/` |
| `docs/vldb_2027/PREDICTIONS_S3.md`, `S3_DESIGN.json` | the registered six-block re-measurement of the small runtime effects and the sampling cost (hashes in `PREDICTIONS_S3.sha256`); results and table in `results/pg_injection/s3/` (`s3_summary.json`, `S3_TABLE.md`) |
| `results/pg_injection/learned/registered/PREREG.md`, `../RESULTS.md` | the registered run of four learned estimators on STATS-CEB (Section 6.4, Table 9): predictions, the scripts as executed (hashes in `PREREG.sha256`), and how each prediction fared |
| `results/pg_injection/b1/registered/PREREG.md`, `../RESULTS.md` | the registered re-run on a second host (abstract, Sections 6.4 and 8.3): six blocks and five passes of the learned-estimator run, thresholds, driver and pooling script as executed, raw runs in `runs/` (the pass files carry planner row estimates derived from Han et al.'s estimates, as the learned run file does) |
| `results/plan_certificate/observable/RESULTS.md` | certificates under a non-emptiness premise that needs no ground truth (Section 5.3) |
| `docs/vldb_2027/REPRODUCE.md`, `REVISION_EXPERIMENTS.md` | landing page for reproducing this version; analyses added in revision |
| `experiments/pg_injection/joinrel_log/`, `docker16/` | the extension that reads PostgreSQL's in-context sub-plan estimates on a stock server, and the PostgreSQL 16 image |

## Checks without any data download
```bash
pip install -r requirements.txt
PYTHONHASHSEED=0 python -m experiments.scripts.audit_icde_numbers   # every headline number read from the result summaries and found in docs/vldb_2027/paper.tex
pytest tests/
```
What the audit is and is not: it formats each number from the committed summary files in `results/`
(for some, after re-hashing the summary's inputs) and requires that exact string in the LaTeX source. It
catches typing errors and stale or superseded sources. It does not re-run an analysis. Most analysis
scripts regenerate their summaries offline from the per-query files (commands in
`docs/icde_2027/REPRODUCE.md`); the execution summaries (`analyze_injection`, `learned_vs_native_cout`)
additionally need the LpBound artifact's true-cardinality file under `external/LpBound`, because they
compute the true C_out of each executed plan.

## Which results the paper uses
- Execution (both execution tables, the replication table, the per-query figure): `results/pg_injection/v3/` — one run per benchmark covering every
  source and policy; `results/pg_injection/s3/` re-measures 61 STATS-CEB queries in six independent blocks (Limitations). `results/pg_injection/v2/` is superseded (see `results/SUPERSEDED.md`), except `native_incontext_estimations*.csv`, PostgreSQL's in-context estimates, which every later run injects. The older `results/pg_injection/inject_plans*.jsonl` and `injection_summary*.json`
  are superseded (different load, τ = 2) and kept only for provenance.
- Learned estimators on STATS-CEB (Table 9): `results/pg_injection/learned/`, a separate run with its own
  native and true-size baselines (`stats_inject_learned.jsonl`, `summary.json`, `judge.json`, `judge_cout.json`).
- Plan certificates: `results/plan_certificate/plan_certificate_joint_pg_r025.json` (PostgreSQL's
  in-engine samples); the registered study used our own sampler (`plan_certificate.json`).
- Tables with many cells are generated, not typed: `python -m experiments.scripts.render_icde_tables`
  prints every row and the audit requires each row verbatim in `paper.tex`.
- The r = 0.25 sample run shared the host with heavy jobs: its counts are used everywhere, its timings
  only where the recorded load was ≤ 60 (`results/pg_injection/v2/sampling_rate.json`).

## Re-running
PostgreSQL 13.1 with the STATS-CEB benchmark's patch, prepared by
`experiments/pg_injection/prepare_build.sh` and built from `experiments/pg_injection/docker/Dockerfile`; STATS and IMDb
data are public; estimates and truth come from the LpBound artifact (commit pinned in `docs/icde_2027/REPRODUCE.md`).
Wall-clock figures were measured on a shared host with a load gate; the per-query JSON records the load.

Provenance logs and the frozen pre-registration refer to earlier internal drafts of this work; none of
them was submitted to any venue.

## Code this paper does not use
The repository grew out of an earlier project (a learned CEG configuration selector). The paper's
results come only from `experiments/pg_injection/`, the scripts named in `docs/icde_2027/REPRODUCE.md`,
and the `src/` modules they import (`src/core/ceg.py` for the max-degree bound, `src/utils/`). The GNN and
training code (`src/models/`, `src/training/`), the CEG configuration estimators
(`src/estimators/{safe_estimator,alpha_ceg,baseline_ceg}.py`) and most other scripts in
`experiments/scripts/` belong to that earlier work; they are kept, with their tests, for provenance.

## Third-party components and licences
None of the following is redistributed, except (a) the held-out JOB-range sub-plan list
(`results/heldout_jobrange/jobrange_heldout_subqueries.csv`), a 200-query subset of the LpBound
artifact's, and the per-query estimates, bounds and true sizes taken from that artifact inside our
result files, under its MIT licence (`LICENSES/LpBound-MIT.txt`); and (b) row counts derived from the
learned-estimator estimates that Han et al. publish with the STATS-CEB benchmark, which appear as
planner row estimates inside the executed plans of `results/pg_injection/learned/stats_inject_learned.jsonl`,
and two of which appear as examples in `results/pg_injection/learned/posalign_out.json`
(attributed to that benchmark, commit `670cb8d`; we did not ask its authors for permission). The estimate files themselves are not included:
`experiments.pg_injection.learned_build_estimates` rebuilds them from the benchmark's repository, and
`results/pg_injection/learned/MANIFEST.json` holds their hashes. Each component is
referenced by version or commit and keeps its own licence. Our own code is under the MIT licence
(`LICENSE`).
- **LpBound artifact** (`github.com/fdbresearch/LpBound`, commit `ee01ad5`):
  MIT licence. We use its published estimates, bounds and true cardinalities.
- **STATS-CEB benchmark** (`github.com/Nathaniel-Han/End-to-End-CardEst-Benchmark`, commit `670cb8d`): the repository has no licence
  file. We reference its PostgreSQL patch, workloads, data and per-call learned estimates rather than redistributing them;
  `experiments/pg_injection/docker/Dockerfile` is adapted from its Dockerfile (changes: `-O2`, archived
  Debian sources, pinned `pg_hint_plan` commit).
- **PostgreSQL 13.1**: PostgreSQL Licence; downloaded and checksum-verified by
  `experiments/pg_injection/prepare_build.sh`.
- **pg_hint_plan** (fork `Nathaniel-Han/pg_hint_plan`, commit `a6052904`): upstream copyright NTT,
  BSD-style licence; cloned at build time.
- **Data**: STATS (Stack Exchange data, via relational.fit.cvut.cz and the benchmark's simplified
  version) and IMDb (JOB-light) are obtained from their public sources under their own terms.

## Not included
Model checkpoints, third-party data, the PostgreSQL source tree, and internal planning notes.
