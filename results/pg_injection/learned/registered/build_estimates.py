"""A1 input (offline): per-sub-plan learned estimates for STATS-CEB from Han et al.'s per-call files.

Han's line k for query q is the estimate the patch feeds to our planner's k-th join-size call
(alignment verified in step0/posalign: 1,520 of 1,520 checkable positions agree with LpBound's
BayesCard file to its 3 significant digits). A sub-plan's value is the one fed at the first call
that sizes its relation set (the call that sets the join relation's size), as for the in-context
native estimates. Writes artifact-format CSVs into research/breakthrough/jan/a1/estimates/.
"""
from __future__ import annotations
import json, shutil, hashlib
from collections import defaultdict
from pathlib import Path

ROOT = Path("research/breakthrough/jan")
H = Path("external/End-to-End-CardEst-Benchmark/workloads/stats_CEB/sub_plan_queries")
LP = Path("external/LpBound/results/evaluation_time/subquery_estimations/stats")
SUB = Path("external/LpBound/benchmarks/workloads/stats/stats_subqueries.csv")
EST = ["bayescard", "deepdb", "flat", "neurocard"]
rows = json.loads((ROOT / "step0/callseq_rows.json").read_text())
han_q = [int(l.rsplit("||", 1)[1]) + 1 for l in (H / "stats_CEB_sub_queries.sql").read_text().splitlines()]
pos = defaultdict(list)
for i, q in enumerate(han_q): pos[q].append(i)
vals = {e: [float(x) for x in (H / f"estimates/stats_CEB_sub_queries_{e}.txt").read_text().split()] for e in EST}
first: dict[tuple[int, tuple[str, ...]], int] = {}
for r in rows:
    for k, rel in enumerate(r["our_relsets"]):
        first.setdefault((r["q"], tuple(sorted(rel))), pos[r["q"]][k])
order = []
for line in SUB.read_text().splitlines()[1:]:
    q, t, _ = line.split("|", 2)
    order.append((int(q), t, (int(q), tuple(sorted(x.lower() for x in t.split())))))
out = ROOT / "a1/estimates"
manifest = {}
for e in EST:
    lines = [f"QueryID,Tables,{e}_Estimate"]
    for q, t, key in order:
        lines.append(f"{q},{t},{vals[e][first[key]]!r}")
    p = out / f"{e}_subquery_estimations.csv"
    p.write_text("\n".join(lines) + "\n")
    manifest[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
for name in ("lpbound", "truecardinality"):
    src = LP / f"{name}_subquery_estimations.csv"; dst = out / src.name
    shutil.copyfile(src, dst); manifest[dst.name] = hashlib.sha256(dst.read_bytes()).hexdigest()
manifest["source_han_commit"] = "670cb8d"
(out / "MANIFEST.json").write_text(json.dumps(manifest, indent=1) + "\n")
print(json.dumps({k: v[:12] if isinstance(v, str) else v for k, v in manifest.items()}, indent=1), len(order))
