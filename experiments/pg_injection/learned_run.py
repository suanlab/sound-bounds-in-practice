# ruff: noqa: E501
# (kept close to the registered script in results/pg_injection/learned/registered/ or to the
# script that produced the published result; long lines left as they were.)
"""A1 driver: the unchanged harness (experiments.pg_injection.inject_plans) pointed at the Han-derived
estimate directory. All CLI arguments pass through to inject_plans.main()."""

from __future__ import annotations

from pathlib import Path

import experiments.pg_injection.inject_plans as ip

D = Path("experiments/pg_injection/build/han_estimates")
ip.WORKLOAD_PATHS["stats"] = (D, ip.SUBQUERIES, ip.QUERIES, "stats")
if __name__ == "__main__":
    ip.main()
