# ruff: noqa: E501
# (kept close to the registered script in results/pg_injection/learned/registered/ or to the
# script that produced the published result; long lines left as they were.)
"""Step 0g (offline): positional alignment of Han's lines with our planner's calls, and LpBound-key coverage of first calls."""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

rows = json.loads(Path("results/pg_injection/learned/callseq_rows.json").read_text())
H = Path("external/End-to-End-CardEst-Benchmark/workloads/stats_CEB/sub_plan_queries")
han_q = [
    int(ln.rsplit("||", 1)[1]) + 1
    for ln in (H / "stats_CEB_sub_queries.sql").read_text().splitlines()
]
TOL = float(__import__("os").environ.get("TOL", "1e-6"))
EST = ["bayescard", "deepdb", "flat", "neurocard"]
E = {
    e: [
        float(x)
        for x in (H / f"estimates/stats_CEB_sub_queries_{e}.txt").read_text().split()
    ]
    for e in EST
}
# Han lines per query in file order
han_pos = defaultdict(list)
for i, q in enumerate(han_q):
    han_pos[q].append(i)
assert all(han_q[i] <= han_q[i + 1] for i in range(len(han_q) - 1)), (
    "Han file not sorted by query"
)
L = Path("external/LpBound/results/evaluation_time/subquery_estimations/stats")


def load(name):
    out = defaultdict(list)
    with (L / f"{name}_subquery_estimations.csv").open() as f:
        r = csv.reader(f)
        next(r)
        for q, t, v in r:
            out[(int(q), tuple(sorted(t.lower().split())))].append(float(v))
    return out


lp_bc = load("bayescard")
lp_truth = load("truecardinality")
lp_keys = defaultdict(set)
for q, k in lp_truth:
    lp_keys[q].add(k)
agree = disagree = nokey = 0
dis_examples = []
first_call = defaultdict(dict)
for r in rows:
    q = r["q"]
    idxs = han_pos[q]
    assert len(idxs) == len(r["our_relsets"]) == r["our_calls"]
    for k, (rel, i) in enumerate(zip(r["our_relsets"], idxs, strict=False)):
        key = (q, tuple(sorted(rel)))
        first_call[q].setdefault(key[1], k)
        if key in lp_bc:
            if any(
                abs(v - E["bayescard"][i]) <= TOL * max(1.0, abs(v)) for v in lp_bc[key]
            ):
                agree += 1
            else:
                disagree += 1
                if len(dis_examples) < 8:
                    dis_examples.append((q, k, rel, E["bayescard"][i], lp_bc[key][:3]))
        else:
            nokey += 1
covered = sum(len(lp_keys[q] & set(first_call[q])) for q in lp_keys)
total_keys = sum(len(v) for v in lp_keys.values())
calls_in_lp = sum(
    1 for r in rows for rel in r["our_relsets"] if tuple(sorted(rel)) in lp_keys[r["q"]]
)
missing_examples = [
    (q, k) for q in lp_keys for k in sorted(lp_keys[q] - set(first_call[q]))
][:8]
out = dict(
    positions=sum(len(r["our_relsets"]) for r in rows),
    bayescard_agree=agree,
    bayescard_disagree=disagree,
    positions_without_lpbound_bayescard=nokey,
    disagree_examples=dis_examples,
    lpbound_keys=total_keys,
    lpbound_keys_sized_by_planner=covered,
    calls_whose_relset_is_lpbound_key=calls_in_lp,
    missing_examples=missing_examples,
)
print(json.dumps(out, indent=1, default=str))
