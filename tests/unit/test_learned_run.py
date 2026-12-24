"""The learned-estimator summaries agree with the raw run file (no database needed)."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import pytest

LEARNED = Path("results/pg_injection/learned")
RUNS = LEARNED / "stats_inject_learned.jsonl"


def _records() -> list[dict]:
    return [json.loads(line) for line in RUNS.read_text().splitlines() if line.strip()]


def _geo(records: list[dict], base: str, policy: str) -> float:
    logs = [
        math.log(
            max(r["plan_ms"][r["policy_plan"][base]], 1e-9)
            / max(r["plan_ms"][r["policy_plan"][policy]], 1e-9)
        )
        for r in records
    ]
    return math.exp(sum(logs) / len(logs))


def test_summary_describes_the_run_file() -> None:
    summary = json.loads((LEARNED / "summary.json").read_text())
    digest = hashlib.sha256(RUNS.read_bytes()).hexdigest()
    assert summary["inputs"] == {str(RUNS): digest}
    assert summary["n_queries"] == 146


@pytest.mark.parametrize(
    "source", ["native", "bayescard", "deepdb", "flat", "neurocard"]
)
@pytest.mark.parametrize("target", ["upper", "lower", "bi", "truth"])
def test_summary_point_estimates_recompute_from_raw(source: str, target: str) -> None:
    records = _records()
    pairs = json.loads((LEARNED / "summary.json").read_text())["pairs"]
    policy = "truth" if target == "truth" else f"{source}_{target}"
    expected = pairs[f"{source}_raw->{policy}"]["geo_speedup"]["point"]
    assert _geo(records, f"{source}_raw", policy) == pytest.approx(expected, rel=1e-9)


@pytest.mark.parametrize("source", ["bayescard", "deepdb", "flat", "neurocard"])
def test_native_relative_points_recompute_from_raw(source: str) -> None:
    records = _records()
    judge = json.loads((LEARNED / "judge.json").read_text())["all"]
    for guard in ("raw", "bi"):
        expected = judge[f"native->{source}_{guard}"]["point"]
        got = _geo(records, "native", f"{source}_{guard}")
        assert got == pytest.approx(expected, rel=1e-6)


def test_no_final_shares_match_the_context_file() -> None:
    nofinal = json.loads(
        Path("results/plan_certificate/certificate_context_nofinal.json").read_text()
    )["cases"]
    context = json.loads(
        Path("results/plan_certificate/certificate_context.json").read_text()
    )
    for case, entry in nofinal.items():
        assert entry["n_choice_matters"] == context[case]["n_choice_matters"]
        assert (
            entry["n_certified_with_final"]
            == context[case]["n_certified_where_choice_matters"]
        )
        assert entry["n_certified_without_final"] <= entry["n_certified_with_final"]
