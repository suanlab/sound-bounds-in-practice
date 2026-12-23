# ruff: noqa: E501
# (kept close to the registered script in results/pg_injection/learned/registered/ or to the
# script that produced the published result; long lines left as they were.)
"""A1 P0 (planning only): for each learned estimator and query, is the plan from per-sub-plan hints
(first-call reduction, pg_hint_plan Rows) the plan from Han's per-call replay (ml_joinest_fname)?"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import experiments.pg_injection.inject_plans as ip
from experiments.pg_injection.inject_plans import (
    hint_text,
    load_estimates,
    plan_of,
    reconnect,
)
from experiments.pg_injection.subset_counts import count_sql

D = Path("experiments/pg_injection/build/han_estimates")
H = Path("external/End-to-End-CardEst-Benchmark/workloads/stats_CEB/sub_plan_queries")
EST = ["bayescard", "deepdb", "flat", "neurocard"]
FILE = "/tmp/a1_replay_est.txt"
han_q = [
    int(ln.rsplit("||", 1)[1]) + 1
    for ln in (H / "stats_CEB_sub_queries.sql").read_text().splitlines()
]
pos = defaultdict(list)
for i, q in enumerate(han_q):
    pos[q].append(i)
vals = {
    e: [
        float(x)
        for x in (H / f"estimates/stats_CEB_sub_queries_{e}.txt").read_text().split()
    ]
    for e in EST
}
lines = [ln for ln in ip.QUERIES.read_text().splitlines() if ln.strip()]
queries = {
    i + 1: count_sql(ln.split("||", 1)[-1].strip().rstrip(";")) + ";"
    for i, ln in enumerate(lines)
}
keys = defaultdict(list)
for line in ip.SUBQUERIES.read_text().splitlines()[1:]:
    q, t, _ = line.split("|", 2)
    keys[int(q)].append(ip._key(q, t))
cur = reconnect(
    "host=127.0.0.1 port=55432 dbname=stats user=postgres password=postgres"
)
res = {e: {"same": 0, "differ": 0, "differ_q": []} for e in EST}
for e in EST:
    est = load_estimates(e, directory=D)
    for q in sorted(queries):
        cur.execute("SET ml_joinest_enabled = off")
        h_digest, _ = plan_of(cur, hint_text({k: est[k] for k in keys[q]}) + queries[q])
        feed = [vals[e][i] for i in pos[q]] + [1.0] * 64
        arr = ", ".join(f"{v:.17g}" for v in feed)
        cur.execute(f"COPY (SELECT unnest(ARRAY[{arr}]::float8[])) TO '{FILE}'")
        cur.execute(f"SET ml_joinest_fname = '{FILE}'")
        cur.execute("SET ml_joinest_enabled = on")
        cur.execute("SET join_est_no = 0")
        r_digest, _ = plan_of(cur, queries[q])
        cur.execute("SET ml_joinest_enabled = off")
        k = "same" if h_digest == r_digest else "differ"
        res[e][k] += 1
        if k == "differ":
            res[e]["differ_q"].append(q)
print(
    json.dumps(
        {
            e: {k: (v if k != "differ_q" else v[:20]) for k, v in r.items()}
            for e, r in res.items()
        }
    )
)
Path("results/pg_injection/learned/replay_check.json").write_text(
    json.dumps(res, indent=1) + "\n"
)
