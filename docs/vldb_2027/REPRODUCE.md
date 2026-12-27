# Reproducing the PVLDB Vol. 20 (EA&B) paper

Paper: `docs/vldb_2027/paper.tex` (*Sound Cardinality Bounds in Practice: Guards, Estimates, and Plan
Certificates [Experiment, Analysis & Benchmark]*).

1. **Map from numbers to commands:** `docs/icde_2027/REPRODUCE.md`. The directory keeps the name of an
   earlier, never-submitted target because hash files record its paths. That file lists every result,
   the command that produces it and the output file, including the revision analyses of 2026-11-09.
2. **Claims and their status:** `docs/icde_2027/CLAIMS_EVIDENCE.md`.
3. **Check without a database** (minutes, on the committed results):
   ```bash
   python -m venv .venv && source .venv/bin/activate && pip install -r requirements-lock.txt
   export PYTHONHASHSEED=0
   python -m pytest tests/ -q                                   # unit tests
   python -m experiments.scripts.audit_icde_numbers             # every headline number vs results/
   python -m experiments.scripts.review_checks --output /tmp/review_checks.json   # byte-identical to results/review/
   for f in docs/icde_2027/*.sha256 docs/vldb_2027/*.sha256; do sha256sum -c "$f"; done   # frozen registrations
   (cd results/pg_injection/learned/registered && sha256sum -c --ignore-missing PREREG.sha256)   # learned-estimator registration
   (cd results/pg_injection/b1/registered && sha256sum -c PREREG.sha256)                          # second-host re-run registration
   (cd results/pg_injection/b1/runs && sha256sum -c RAW.sha256)                                  # its raw runs
   ```
   The audit reads each number from the result summaries in `results/` and requires it in the LaTeX source; it rejects sources listed in
   `results/SUPERSEDED.md` and does not re-run any measurement.
4. **Re-measure** (hours to days; needs Docker, the public STATS and IMDb data and the LpBound artifact):
   the PostgreSQL 13.1 harness (`experiments/pg_injection/`, build steps in the command map) and the
   PostgreSQL 16 harness (`experiments/pg_injection/docker16/`, `run_pipeline_pg16_jitoff.sh`).
   Timings depend on the host. Expect the counts, certificates and plan choices to match exactly given
   the same data, statistics and seeds. Expect execution times to match only in direction and rough
   size: the paper's intervals are over queries within one run, not over runs.
   The S3 re-measurement measures that run-to-run variation. It covers 61 STATS-CEB queries in six blocks:
   ```bash
   bash experiments/pg_injection/run_s3_blocks.sh       # PostgreSQL 13.1; about 1 h per block, blocks 3 h apart
   python -m experiments.scripts.s3_analysis            # registered verdicts -> results/pg_injection/s3/s3_summary.json
   python -m experiments.scripts.s3_report              # supplement table -> results/pg_injection/s3/S3_TABLE.md
   ```
   The learned-estimator run (Section 6.4, Table 9) needs the STATS-CEB benchmark's repository at commit
   `670cb8d` under `external/End-to-End-CardEst-Benchmark` for the estimates of Han et al.:
   ```bash
   python -m experiments.pg_injection.learned_callseq           # planner's join-size calls per query (needs the 13.1 server) -> callseq_rows.json
   python -m experiments.pg_injection.learned_posalign          # offline: Han's lines align with the calls by position
   python -m experiments.pg_injection.learned_build_estimates   # offline: one value per sub-plan -> experiments/pg_injection/build/han_estimates/, hashes in MANIFEST.json
   python -m experiments.pg_injection.learned_direction         # offline: direction and q-error (Table 9, "Under")
   python -m experiments.pg_injection.learned_replay_check      # planning only: same plan as Han's per-call replay
   python -m experiments.pg_injection.learned_run --estimators native,bayescard,deepdb,flat,neurocard \
       --native-csv results/pg_injection/v2/native_incontext_estimations.csv --tau 1 --always-reps --max-load 60 \
       --output results/pg_injection/learned/stats_inject_learned.jsonl                      # executes; about 8 h
   python -m experiments.pg_injection.analyze_injection --runs results/pg_injection/learned/stats_inject_learned.jsonl \
       --output results/pg_injection/learned/summary.json --workload stats
   python -m experiments.pg_injection.learned_vs_native         # -> judge.json (against native plans; sensitivities)
   python -m experiments.pg_injection.learned_vs_native_cout    # -> judge_cout.json (true C_out against native plans)
   ```
   All outputs are in `results/pg_injection/learned/`. The scripts as executed for the registered run are kept
   byte-identical in `results/pg_injection/learned/registered/`; they write to our working paths
   (`research/breakthrough/jan/…`), which do not exist in this repository. The modules above are edited
   copies of them: repository paths, reformatting, lint fixes (unused imports, variable names) and, for
   two, an argument parser. They are not byte-equivalent to the registered scripts. What we checked
   (besides `tests/unit/test_learned_run.py`, which recomputes the summaries' point estimates from the raw run file):
   on 2026-12-24 every module except `learned_run` (the 8-hour execution) was re-run from the repository
   paths and its output was byte-identical to the published file.
   `PREREG.sha256` also lists six estimate files that are not in the repository (Han et al.'s estimates are
   not redistributed), so `sha256sum -c` verifies five files here; after `learned_build_estimates` the six
   rebuilt files have the hashes recorded in `MANIFEST.json`, which equal those in `PREREG.sha256`.
   `analyze_injection` and `learned_vs_native_cout` need `external/LpBound` (true cardinalities).
5. **Pre-registrations and frozen predictions:** `results/pg_injection/learned/registered/PREREG.md` (learned estimators), `results/pg_injection/b1/registered/PREREG.md` (second-host re-run; analysed with `experiments.scripts.s3_analysis --dir results/pg_injection/b1/runs --output results/pg_injection/b1/a_summary.json`, `registered/pool_passes.py`, then `analyze_injection` and `learned_vs_native` on `pooled.jsonl`; the `inputs` fields of its summaries name our working paths), `docs/icde_2027/PREREGISTRATION_JOBRANGE*.md`,
   `docs/icde_2027/PREDICTIONS*.md`, `docs/vldb_2027/PREDICTIONS_PG16*.md` and `docs/vldb_2027/PREDICTIONS_S3.md`
   (with `S3_DESIGN.json`), each with its SHA-256 file. The S3 runner checks its hashes before it starts.
   `results/pg_injection/b1/registered/harness_code.sha256` lists the 139 scripts as they stood on the second
   host when that run was registered; checked from the repository root, 134 verify. Four are not part of
   this supplement (`experiments/pg_injection/build/init_pgsql.sh`, a build directory, and
   `audit_paper_numbers.py`, `build_supplement.sh`, `freeze_submission.sh`, which
   `build_vldb_supplement.sh` excludes: the last two build and freeze an earlier manuscript), and `experiments/scripts/audit_r8_numbers.py`, the audit, was extended afterwards with the checks
   on that run's numbers. None of the five took part in the run.
6. **Environment:** CPython 3.10.12, `requirements-lock.txt` (sha256 prefix `9ef8f5ad30c55ded`). PostgreSQL images are
   built by `experiments/pg_injection/docker/Dockerfile` (13.1, benchmark patch, pinned `pg_hint_plan`
   commit) and `docker16/Dockerfile` (16.15, `postgresql-16-pg-hint-plan=1.6.2-1.pgdg12+1`).
7. **Defaults:** scripts run without arguments produce the paper's (current) results. For example,
   `selective_sampling` defaults to the v3 native times (`results/plan_certificate/selective_sampling_v3.json`).
   Superseded files are listed in `results/SUPERSEDED.md`.
