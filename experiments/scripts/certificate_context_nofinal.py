"""Certified shares without the final result, on the paper's choice-matters queries.

The paper's headline certificate shares are on the queries where the choice of
plan matters (worst over best true ``C_out`` of the left-deep orders above 2;
``certificate_context``) and use ``C_out`` with the final result, which every
plan shares. This reports, on the same queries, the share certified within 2x
when the final result is left out of the cost (``cout_minus_final``), from the
stored per-query joint bounds; nothing is re-measured. The with-final share is
recomputed alongside and must reproduce ``certificate_context``, which is
asserted. Post-hoc (asked for in an internal simulated review).

Usage::

    PYTHONHASHSEED=0 python -m experiments.scripts.certificate_context_nofinal
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
from pathlib import Path
from typing import Any

from experiments.scripts.certificate_context import CASES, true_spread

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)

WITH_FINAL = "lpboundxsample|cout"
NO_FINAL = "lpboundxsample|cout_minus_final"


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--context",
        type=Path,
        default=Path("results/plan_certificate/certificate_context.json"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("results/plan_certificate/certificate_context_nofinal.json"),
    )
    args = parser.parse_args()
    context = json.loads(args.context.read_text())

    out: dict[str, Any] = {
        "experiment": "certificate_context_nofinal",
        "preregistered": False,
        "inputs": {},
        "cases": {},
    }
    for case, (sizes, _, joint_file) in CASES.items():
        for path in (sizes, joint_file):
            out["inputs"][path] = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        records = {
            r["query_id"]: r
            for r in (json.loads(x) for x in Path(sizes).read_text().splitlines() if x)
        }
        per_query = json.loads(Path(joint_file).read_text())["per_query"]
        matters = {
            r["query_id"]
            for r in per_query[WITH_FINAL]
            if true_spread(records[r["query_id"]]) > 2.0
        }

        def certified(key: str, ids: set[int] = matters) -> int:
            return sum(
                float(r["joint_bound_best"]) <= 2.0
                for r in per_query[key]  # noqa: B023
                if r["query_id"] in ids
            )

        ref = context[case]
        with_final = certified(WITH_FINAL)
        if (
            len(matters) != ref["n_choice_matters"]
            or with_final != ref["n_certified_where_choice_matters"]
        ):
            msg = f"{case}: with-final share does not reproduce certificate_context"
            raise AssertionError(msg)
        no_final = certified(NO_FINAL)
        out["cases"][case] = {
            "n_choice_matters": len(matters),
            "n_certified_with_final": with_final,
            "n_certified_without_final": no_final,
            "share_with_final": with_final / len(matters),
            "share_without_final": no_final / len(matters),
        }
        logger.info(
            "%-14s choice matters %3d: with final %2d (%.1f%%), without %2d (%.1f%%)",
            case,
            len(matters),
            with_final,
            100 * with_final / len(matters),
            no_final,
            100 * no_final / len(matters),
        )
    args.output.write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()
