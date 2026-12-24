# ruff: noqa: E501
# (kept close to the registered script in results/pg_injection/learned/registered/ or to the
# script that produced the published result; long lines left as they were.)
"""A1: true C_out of the guarded plans against PostgreSQL's native plans (load-free check of P4).

Same statistic as analyze_injection's geo_cout_ratio (geo-mean over queries of the true C_out of
the baseline's executed plan over the policy's; queries whose native plan has a join outside the
sub-plan list are left out), for the pairs native -> X_raw and native -> X_bi.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

from experiments.pg_injection.analyze_injection import true_cout
from experiments.pg_injection.inject_plans import (
    WORKLOAD_PATHS,
    _read_jsonl,
    load_estimates,
)
from experiments.scripts.bootstrap_ci import cluster_bootstrap

A1 = Path("results/pg_injection/learned")


def geo(rows: list[dict[str, Any]]) -> float:
    return math.exp(sum(math.log(r["b"] / r["p"]) for r in rows) / len(rows))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, default=A1 / "stats_inject_learned.jsonl")
    parser.add_argument("--output", type=Path, default=A1 / "judge_cout.json")
    args = parser.parse_args()
    truth = load_estimates("truecardinality", directory=WORKLOAD_PATHS["stats"][0])
    records = _read_jsonl(args.runs)
    out: dict[str, Any] = {}
    for src in ("native", "bayescard", "deepdb", "flat", "neurocard"):
        for g in ("raw", "bi"):
            rows = []
            for r in records:
                b = true_cout(
                    r["plans"][r["policy_plan"]["native"]], r["query_id"], truth
                )
                p = true_cout(
                    r["plans"][r["policy_plan"][f"{src}_{g}"]], r["query_id"], truth
                )
                if not (math.isnan(b) or math.isnan(p)):
                    rows.append(
                        {
                            "query_id": r["query_id"],
                            "b": max(b, 1e-9),
                            "p": max(p, 1e-9),
                        }
                    )
            e = cluster_bootstrap(rows, geo, replicates=10_000, seed=0)
            e["n"] = len(rows)
            out[f"native->{src}_{g}"] = e
            print(
                f"native->{src}_{g:3s} cout {e['point']:.3f} [{e['ci_low']:.3f}, {e['ci_high']:.3f}] n={e['n']}"
            )
    args.output.write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()
