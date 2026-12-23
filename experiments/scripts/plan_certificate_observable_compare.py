# ruff: noqa: E501
# (kept close to the registered script in results/pg_injection/learned/registered/ or to the
# script that produced the published result; long lines left as they were.)
"""A5: compare observable-rule certificates with the paper's (all queries and where the choice matters)."""

from __future__ import annotations

import json
from pathlib import Path

pairs = [
    (
        "results/plan_certificate/plan_certificate_joint_pg_r025.json",
        "results/plan_certificate/observable/cert_observable_stats_r025.json",
    ),
    (
        "results/plan_certificate/plan_certificate_joint_pg_r010.json",
        "results/plan_certificate/observable/cert_observable_stats_r010.json",
    ),
    (
        "results/plan_certificate/plan_certificate_joint_joblight_pg_r010.json",
        "results/plan_certificate/observable/cert_observable_joblight_r010.json",
    ),
]
out = {}
for orig, obs in pairs:
    if not Path(obs).exists():
        continue
    a, b = json.loads(Path(orig).read_text()), json.loads(Path(obs).read_text())
    res = {}
    for key in a["summary"]:
        if "xone" in key:
            continue
        qa = (
            {r["query_id"]: r for r in a["per_query"][key]}
            if isinstance(a["per_query"], dict)
            else None
        )
        qb = (
            {r["query_id"]: r for r in b["per_query"][key]}
            if isinstance(b["per_query"], dict)
            else None
        )
        n = len(qa)
        ca = sum(r["joint_bound_best"] <= 2 for r in qa.values())
        cb = sum(r["joint_bound_best"] <= 2 for r in qb.values())
        matters = (
            [
                q
                for q, r in qa.items()
                if r.get("true_regret_worst", r.get("max_true_regret", 99)) > 2
            ]
            if False
            else None
        )
        lost = sorted(
            q
            for q in qa
            if qa[q]["joint_bound_best"] <= 2 and qb[q]["joint_bound_best"] > 2
        )
        res[key] = dict(n=n, paper=ca, observable=cb, lost_queries=lost)
    out[Path(obs).stem] = res
print(json.dumps(out, indent=1))
Path("results/plan_certificate/observable/compare.json").write_text(
    json.dumps(out, indent=1) + "\n"
)
