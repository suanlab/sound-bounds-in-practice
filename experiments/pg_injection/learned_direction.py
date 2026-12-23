# ruff: noqa: E501
# (kept close to the registered script in results/pg_injection/learned/registered/ or to the
# script that produced the published result; long lines left as they were.)
"""A1 input (offline): direction and q-error of the Han learned estimates, as in Table 2 (tau = 1, floor = sound r=0.10)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from experiments.pg_injection.inject_plans import load_estimates, load_lower

D = Path("experiments/pg_injection/build/han_estimates")
truth = load_estimates("truecardinality", directory=D)
lp = load_estimates("lpbound", directory=D)
lower = load_lower(Path("results/pg_injection/subset_counts.jsonl"))
full = {}
for q, k in truth:
    if q not in full or len(k) > len(full[q]):
        full[q] = k


def qe(e, t):
    e = max(e, 1.0)
    t = max(t, 1.0)
    return max(e / t, t / e)


out = {}
for name in ["bayescard", "deepdb", "flat", "neurocard"]:
    est = load_estimates(name, directory=D)

    def guard(k, v, up, lo):
        if up:
            v = min(v, max(lp[k], 1.0))
        if lo:
            s = lower.get(k, (None, None))[0]
            if s is not None:
                v = max(v, s)
        return v

    res = {}
    for scope, keys in (
        ("query", [(q, full[q]) for q in full]),
        ("subplan", list(truth)),
    ):
        under = np.mean([est[k] < truth[k] for k in keys])
        p = {
            lab: float(
                np.percentile(
                    [qe(guard(k, est[k], u, lo_), truth[k]) for k in keys], 95
                )
            )
            for lab, u, lo_ in (("none", 0, 0), ("upper", 1, 0), ("both", 1, 1))
        }
        fired_up = np.mean([est[k] > max(lp[k], 1.0) for k in keys])
        fired_lo = np.mean(
            [
                lower.get(k, (None, None))[0] is not None and est[k] < lower[k][0]
                for k in keys
            ]
        )
        res[scope] = dict(
            n=len(keys),
            under=round(float(under), 3),
            p95=p,
            upper_fires=round(float(fired_up), 3),
            floor_fires=round(float(fired_lo), 3),
        )
    out[name] = res
print(json.dumps(out, indent=1))
Path("results/pg_injection/learned/direction.json").write_text(
    json.dumps(out, indent=1) + "\n"
)
