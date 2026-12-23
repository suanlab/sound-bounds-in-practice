# ruff: noqa: E501
# (kept close to the registered script in results/pg_injection/learned/registered/ or to the
# script that produced the published result; long lines left as they were.)
"""Step 0f (planning only): per query, the number of join-size calls our build makes natively vs. Han's lines."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import psycopg2

from experiments.pg_injection.inject_plans import WORKLOAD_PATHS
from experiments.pg_injection.native_estimates_incontext import one_pass
from experiments.pg_injection.subset_counts import count_sql, with_dbname

HAN = Path(
    "external/End-to-End-CardEst-Benchmark/workloads/stats_CEB/sub_plan_queries/stats_CEB_sub_queries.sql"
)
han = Counter(int(ln.rsplit("||", 1)[1]) + 1 for ln in HAN.read_text().splitlines())
_e, _s, qfile, db = WORKLOAD_PATHS["stats"]
lines = [ln for ln in qfile.read_text().splitlines() if ln.strip()]
queries = {
    i + 1: count_sql(ln.split("||", 1)[-1].strip().rstrip(";"))
    for i, ln in enumerate(lines)
}
conn = psycopg2.connect(
    with_dbname(
        "host=127.0.0.1 port=55432 dbname=stats user=postgres password=postgres", db
    )
)
conn.autocommit = True
cur = conn.cursor()
for s in (
    "print_sub_queries = on",
    "debug_card_est = on",
    "ml_joinest_enabled = on",
    "ml_joinest_fname = '/tmp/incontext_join_est.txt'",
):
    cur.execute(f"SET {s}")
rows = []
for q in sorted(queries):
    known: list[float] = []
    while True:
        natives, sets = one_pass(cur, queries[q], known)
        if len(known) == len(natives):
            break
        known.append(natives[len(known)])
    rows.append(
        dict(
            q=q,
            our_calls=len(known),
            han_lines=han[q],
            our_relsets=[sorted(s) for s in sets],
        )
    )
eq = sum(r["our_calls"] == r["han_lines"] for r in rows)
print(
    json.dumps(
        dict(
            queries=len(rows),
            equal_call_count=eq,
            our_total=sum(r["our_calls"] for r in rows),
            han_total=sum(han.values()),
            mismatches=[
                (r["q"], r["our_calls"], r["han_lines"])
                for r in rows
                if r["our_calls"] != r["han_lines"]
            ][:30],
        )
    )
)
Path("results/pg_injection/learned/callseq_rows.json").write_text(json.dumps(rows))
