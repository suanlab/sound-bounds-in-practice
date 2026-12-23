# ruff: noqa: E501
# (kept close to the registered script in results/pg_injection/learned/registered/ or to the
# script that produced the published result; long lines left as they were.)
"""Joint certificates under an observable non-emptiness rule (offline, post-hoc).

The paper floors every sampled sub-join count at 1 (and sets timed-out samples to 1), justified by the
true sizes. Here a sub-join's floor is max(L, 1) only if the query's own sampled final count is >= 1
(for conjunctive equi-joins with per-relation filters, a non-empty result implies that every sub-join
is non-empty); otherwise the floor is the raw sampled count L, and 0 for a timed-out sample.
Everything else is experiments.scripts.plan_certificate_joint, unchanged. Same CLI.
"""

from __future__ import annotations

import numpy as np

import experiments.scripts.plan_certificate_joint as pcj

_orig = pcj.query_brackets
STATS = {"queries": 0, "witnessed": 0}


def observable_brackets(record, pg_samples=None):
    out = _orig(record, pg_samples)
    if out is None or pg_samples is None:
        return out
    subjoins = record["subjoins"]
    keys = [(record["query_id"], tuple(sorted(s["aliases"]))) for s in subjoins]
    final = max(range(len(subjoins)), key=lambda i: len(subjoins[i]["aliases"]))
    fs = pg_samples[keys[final]]
    witness = (not fs["sample_censored"]) and float(fs["lower_sound"]) >= 1.0
    STATS["queries"] += 1
    STATS["witnessed"] += int(witness)
    if not witness:
        raw = np.array(
            [
                0.0
                if pg_samples[k]["sample_censored"]
                else float(pg_samples[k]["lower_sound"])
                for k in keys
            ]
        )
        out["lowers"] = {"one": np.zeros_like(raw), "sample": raw}
    return out


pcj.query_brackets = observable_brackets
if __name__ == "__main__":
    import atexit
    import json
    import logging

    atexit.register(
        lambda: logging.getLogger(__name__).warning(
            "observable rule: %s", json.dumps(STATS)
        )
    )
    np.seterr(divide="ignore", invalid="ignore")
    pcj.main()
