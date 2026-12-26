"""B1 pooling: merge several passes of ``inject_plans`` output into one file.

For each query and each plan of pass 1, the pooled time is the median over
passes of that plan's value in the pass (``plan_ms``, already capped by the
harness). A plan is pooled as censored when it was censored in more than half
of the passes. The pooled file has the harness's schema, so
``analyze_injection`` and ``learned_vs_native`` read it unchanged.

Planning is deterministic, so a policy should map to the same plan in every
pass. Where it does not, the policy's own time in each pass is used and the
query is listed in the side file.

Usage::

    python pool_passes.py --passes p1.jsonl p2.jsonl p3.jsonl --output pooled.jsonl
"""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path
from typing import Any


def load(path: Path) -> dict[int, dict[str, Any]]:
    """Records of one pass, by query."""
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    return {int(r["query_id"]): r for r in rows}


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--passes", type=Path, nargs="+", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    passes = [load(p) for p in args.passes]
    common = sorted(set.intersection(*(set(p) for p in passes)))
    moved: list[int] = []
    out: list[dict[str, Any]] = []
    for query_id in common:
        first = passes[0][query_id]
        record = dict(first)
        by_digest: dict[str, list[str]] = {}
        for policy, digest in first["policy_plan"].items():
            by_digest.setdefault(digest, []).append(policy)
        if any(p[query_id]["policy_plan"] != first["policy_plan"] for p in passes):
            moved.append(query_id)
        plan_ms: dict[str, float] = {}
        censored: dict[str, bool] = {}
        for digest, policies in by_digest.items():
            policy = sorted(policies)[0]
            times, flags = [], []
            for p in passes:
                rec = p[query_id]
                d = rec["policy_plan"][policy]
                times.append(float(rec["plan_ms"][d]))
                flags.append(bool(rec["plan_censored"][d]))
            plan_ms[digest] = statistics.median(times)
            censored[digest] = sum(flags) * 2 > len(flags)
        record["plan_ms"] = plan_ms
        record["plan_censored"] = censored
        record["high_load"] = any(p[query_id].get("high_load", False) for p in passes)
        record["n_passes"] = len(passes)
        out.append(record)
    args.output.write_text("".join(json.dumps(r) + "\n" for r in out))
    side = {
        "passes": [str(p) for p in args.passes],
        "n_queries_per_pass": [len(p) for p in passes],
        "n_pooled": len(out),
        "policy_plan_differs": moved,
    }
    args.output.with_suffix(".pool.json").write_text(json.dumps(side, indent=1) + "\n")
    print(json.dumps(side))


if __name__ == "__main__":
    main()
