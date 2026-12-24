# ruff: noqa: E501
# (kept close to the registered script in results/pg_injection/learned/registered/ or to the
# script that produced the published result; long lines left as they were.)
"""A1: quantities the registered predictions need beyond analyze_injection's pairs.

native -> X_{raw,upper,lower,bi,bi_hat} and native -> truth (geo speed-up of capped times,
query-clustered bootstrap, 10,000 replicates, seed 0), plan-change shares, timeouts, and a
three sensitivities. No query was flagged high_load, so the registered sensitivity is empty; the
ones here follow experiments.pg_injection.timing_sensitivity: (a) queries that started at a 1-min
load of at most 30 (its QUIET_LOAD), (b) every plan time re-capped at 60 s, and additionally
(c) without any query on which some plan hit the 300 s cap.

This script replaces the registered guarded_vs_native, which hardcodes the postgres_* policies and
the v3 file name; the statistic (geo-mean of native / policy, query-clustered bootstrap) is the same.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

from experiments.pg_injection.inject_plans import _read_jsonl
from experiments.scripts.bootstrap_ci import cluster_bootstrap

A1 = Path("results/pg_injection/learned")
SOURCES = ("native", "bayescard", "deepdb", "flat", "neurocard")
GUARDS = ("raw", "upper", "lower", "bi", "bi_hat")


def geo(rows: list[dict[str, Any]]) -> float:
    return math.exp(sum(math.log(r["b"] / r["p"]) for r in rows) / len(rows))


def pair(
    records: list[dict[str, Any]], base: str, policy: str, cap: float = 300_000.0
) -> dict[str, Any]:
    rows = [
        {
            "query_id": r["query_id"],
            "b": min(max(r["plan_ms"][r["policy_plan"][base]], 1e-3), cap),
            "p": min(max(r["plan_ms"][r["policy_plan"][policy]], 1e-3), cap),
        }
        for r in records
        if base in r["policy_plan"] and policy in r["policy_plan"]
    ]
    out = cluster_bootstrap(rows, geo, replicates=10_000, seed=0)
    out["n"] = len(rows)
    out["plans_differ"] = sum(
        r["policy_plan"][base] != r["policy_plan"][policy]
        for r in records
        if base in r["policy_plan"] and policy in r["policy_plan"]
    )
    return out


def block(records: list[dict[str, Any]], cap: float = 300_000.0) -> dict[str, Any]:
    out: dict[str, Any] = {
        "n": len(records),
        "native->truth": pair(records, "native", "truth", cap),
    }
    for s in SOURCES:
        for g in GUARDS:
            out[f"native->{s}_{g}"] = pair(records, "native", f"{s}_{g}", cap)
        for g in ("upper", "lower", "bi", "truth"):
            tgt = "truth" if g == "truth" else f"{s}_{g}"
            out[f"{s}_raw->{tgt}"] = pair(records, f"{s}_raw", tgt, cap)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, default=A1 / "stats_inject_learned.jsonl")
    parser.add_argument("--output", type=Path, default=A1 / "judge.json")
    args = parser.parse_args()
    records = _read_jsonl(args.runs)
    calm = [r for r in records if r["loadavg_1m_start"] <= 30]
    uncensored = [r for r in records if not any(r["plan_censored"].values())]
    policies = sorted(records[0]["policy_plan"])
    out = {
        "all": block(records),
        "start_load_le_30": block(calm),
        "cap_60s": block(records, 60_000.0),
        "no_censored_query": block(uncensored),
        "n_start_load_gt_30": len(records) - len(calm),
        "n_censored_queries": len(records) - len(uncensored),
        "n_load_end_gt_60": sum(r["loadavg_1m_end"] > 60 for r in records),
        "censored_per_policy": {
            p: sum(
                bool(r["plan_censored"][r["policy_plan"][p]])
                for r in records
                if p in r["policy_plan"]
            )
            for p in policies
        },
        "crashed_queries": [r["query_id"] for r in records if r.get("crashed_plans")],
    }
    args.output.write_text(json.dumps(out, indent=2) + "\n")
    for label in ("all", "start_load_le_30", "cap_60s", "no_censored_query"):
        b = out[label]
        print(label, "n", b["n"])
        for k, v in b.items():
            if isinstance(v, dict) and (
                label == "all"
                or (k.startswith("native->") and k.endswith(("_raw", "_bi", "truth")))
                or (k.endswith(("_upper", "_lower")) and "raw->" in k)
            ):
                print(
                    f"  {k:32s} {v['point']:.3f} [{v['ci_low']:.3f}, {v['ci_high']:.3f}] differ {v['plans_differ']}/{v['n']}"
                )
    print(
        {
            k: out[k]
            for k in (
                "n_start_load_gt_30",
                "n_censored_queries",
                "n_load_end_gt_60",
                "censored_per_policy",
                "crashed_queries",
            )
        }
    )


if __name__ == "__main__":
    main()
