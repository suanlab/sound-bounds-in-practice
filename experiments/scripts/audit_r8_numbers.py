# ruff: noqa: E501
# (needles follow the paper's sentences; a few f-string pieces exceed the line limit.)
"""Audit of the numbers that revision r8 added to the PVLDB paper.

The learned-estimator run on STATS-CEB (Section 6.4 and Table 9, the abstract, the
limitations), the observable non-emptiness premise of the certificates (Section 5.3)
and the build cost of the upper bounds as the LpBound artifact reports it
(Section 3.2). Each check recomputes a value from a result file and requires the
exact, formatted string to appear in the LaTeX source inside its anchoring phrase;
data conditions that the text relies on are checked as well.

``experiments.scripts.audit_icde_numbers`` calls :func:`r8_checks` after its own
checks, so one command audits the whole paper. Stand-alone usage::

    PYTHONHASHSEED=0 python -m experiments.scripts.audit_r8_numbers
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import math
import re
import sys
from pathlib import Path
from typing import Any

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)

A1 = Path("results/pg_injection/learned")
A5 = Path("results/plan_certificate/observable")


def norm(text: str) -> str:
    """Collapse whitespace so that line breaks in the source do not matter."""
    return re.sub(r"\s+", " ", text)


def ci(entry: dict[str, Any]) -> str:
    """Format a bootstrap entry as the paper does: point [low, high]."""
    return f"{entry['point']:.2f} [{entry['ci_low']:.2f}, {entry['ci_high']:.2f}]"


def tex_ci(entry: dict[str, Any]) -> str:
    """As ``ci`` but with the point as a LaTeX speed-up."""
    return (
        f"${entry['point']:.2f}\\times$ [{entry['ci_low']:.2f}, {entry['ci_high']:.2f}]"
    )


B1 = Path("results/pg_injection/b1")
S3 = Path("results/pg_injection/s3")
V3 = Path("results/pg_injection/v3")


def _points(node: Any, prefix: str = "") -> dict[str, float]:
    """Every bootstrap point estimate in a nested summary, by path."""
    out: dict[str, float] = {}
    if isinstance(node, dict):
        for key, value in node.items():
            if isinstance(value, dict) and "point" in value:
                out[prefix + key] = float(value["point"])
            else:
                out.update(_points(value, f"{prefix}{key}/"))
    return out


def _pct_up(dev: float) -> str:
    """A relative deviation as a percentage, rounded up to one decimal."""
    return f"{math.ceil(dev * 1000 - 1e-9) / 10:.1f}"


def b1_checks(
    paper: str,
    first_run: list[dict[str, Any]],
    first_summary: dict[str, Any],
    first_judge: dict[str, Any],
) -> tuple[int, list[str]]:
    """The second-host re-run (B1): recompute what the text says about it."""
    failures: list[str] = []
    n_checks = 0

    def check(name: str, needle: str) -> None:
        nonlocal n_checks
        n_checks += 1
        if norm(needle) in paper:
            logger.info("ok   %-34s %r", name, needle)
        else:
            logger.info("MISS %-34s %r", name, needle)
            failures.append(name)

    def require(name: str, condition: bool) -> None:
        nonlocal n_checks
        n_checks += 1
        if condition:
            logger.info("ok   %s (data condition)", name)
        else:
            logger.info("FAIL %s (data condition)", name)
            failures.append(name)

    def geo(e: dict[str, Any]) -> float:
        return float(e["geo_speedup"]["point"])

    blocks = json.loads((B1 / "a_summary.json").read_text())
    blocks_first = json.loads((S3 / "s3_summary.json").read_text())
    pooled = json.loads((B1 / "b_summary_pooled.json").read_text())["pairs"]
    passes = [
        json.loads((B1 / f"b_summary_pass_{i}.json").read_text())["pairs"]
        for i in range(1, 6)
    ]
    judge = _points(json.loads((B1 / "b_judge_pooled.json").read_text())["all"])
    judge_first = _points(first_judge["all"])
    first = first_summary["pairs"]
    comp, comp_first = blocks["comparisons"], blocks_first["comparisons"]

    # every ratio against the first host's: blocks, summary pairs, native-relative pairs
    devs = [abs(comp[k]["pooled"] / comp_first[k]["pooled"] - 1) for k in comp]
    devs += [abs(geo(pooled[k]) / geo(first[k]) - 1) for k in first]
    devs += [abs(judge[k] / judge_first[k] - 1) for k in judge_first]
    require("b1 same comparisons on both hosts", set(comp) == set(comp_first))
    require("b1 same pairs on both hosts", set(pooled) == set(first))
    check(
        "b1 abstract agreement",
        f"lightly loaded host gave every ratio within {_pct_up(max(devs))}\\%",
    )
    check(
        "b1 limitations agreement",
        f"every ratio lies within {_pct_up(max(devs))}\\% of the first host's",
    )
    table = [
        f"{s}_raw->{t}"
        for s in ("neurocard", "flat", "deepdb", "bayescard", "native")
        for t in (f"{s}_upper", f"{s}_lower", "truth")
    ]
    table_dev = max(abs(geo(pooled[k]) / geo(first[k]) - 1) for k in table)
    check(
        "b1 table agreement",
        f"give every ratio of Table~\\ref{{tab:learned}} within {_pct_up(table_dev)}\\%",
    )
    spread = max(
        max(geo(p[k]) for p in passes) / min(geo(p[k]) for p in passes) - 1
        for k in first
    )
    check(
        "b1 pass spread",
        f"the five passes within {_pct_up(spread)}\\% of one another",
    )

    # load at query start on the second host
    pass_rows = [
        [
            json.loads(line)
            for line in (B1 / "runs" / f"pass_{i}.jsonl").read_text().splitlines()
            if line.strip()
        ]
        for i in range(1, 6)
    ]
    block_rows = [
        json.loads(line)
        for i in range(1, 7)
        for line in (B1 / "runs" / f"block_{i}.jsonl").read_text().splitlines()
        if line.strip()
    ]
    loads = [r["loadavg_1m_start"] for rows in pass_rows for r in rows]
    loads += [r["loadavg_1m_start"] for r in block_rows if "loadavg_1m_start" in r]
    check("b1 load", f"load at query start at most {max(loads):.1f};")
    require("b1 no start load above 8", max(loads) <= 8.0)
    require("b1 five complete passes", [len(r) for r in pass_rows] == [146] * 5)
    require("b1 six valid blocks", blocks["valid_blocks"] == [1, 2, 3, 4, 5, 6])
    require(
        "b1 same plans on both hosts",
        all(
            a["policy_plan"] == b["policy_plan"]
            for rows in pass_rows
            for a, b in zip(first_run, rows, strict=True)
        ),
    )
    check(
        "b1 drift",
        f"varied by ${blocks['native_raw_median_max_over_min']:.2f}\\times$ over "
        f"blocks in the median, against "
        f"${blocks_first['native_raw_median_max_over_min']:.2f}\\times$",
    )

    # the eleven registered thresholds
    def low(pair: str) -> float:
        return float(pooled[pair]["geo_speedup"]["ci_low"])

    others = ("flat", "deepdb", "bayescard")
    lead = json.loads((B1 / "b_judge_pooled.json").read_text())["all"]
    lead_b = next(v for k, v in _walk(lead) if k.endswith("native->bayescard_bi"))
    held = [
        all(
            0.95 <= comp[k]["pooled"] <= 1.10
            for k in ("native_upper", "native_lower", "native_bi")
        ),
        comp["truth"]["pooled"] >= 1.15 and comp["truth"]["two_way_95"][0] > 1,
        comp["truth"]["pooled"] > comp["bi_k2"]["pooled"] > comp["bi_k8"]["pooled"] > 1,
        comp["certified"]["pooled"] > 1.10,
        comp["certified_with_sampling"]["pooled"] < 1,
        geo(pooled["neurocard_raw->neurocard_upper"]) >= 1.20
        and low("neurocard_raw->neurocard_upper") > 1,
        all(0.97 <= geo(pooled[f"{s}_raw->{s}_upper"]) <= 1.05 for s in others),
        all(geo(pooled[f"{s}_raw->{s}_lower"]) > 1 for s in others)
        and sum(low(f"{s}_raw->{s}_lower") > 1 for s in others) >= 2,
        1.20 <= geo(pooled["native->truth"]) <= 1.50,
        lead_b["point"] > 1.10 and lead_b["ci_low"] > 1,
        all(
            sum(geo(p[k]) > 1 for p in passes) >= 4
            for k in ["neurocard_raw->neurocard_upper"]
            + [f"{s}_raw->{s}_lower" for s in others]
        ),
    ]
    require("b1 eleven thresholds hold", len(held) == 11 and all(held))
    check(
        "b1 thresholds text",
        "eleven thresholds registered from the first host's values. All held",
    )

    # the quiet-start split of Section 6.4 on the second host (pooled passes)
    pooled_rows = {
        int(r["query_id"]): r
        for r in map(json.loads, (B1 / "pooled.jsonl").read_text().splitlines())
    }
    quiet = [int(r["query_id"]) for r in first_run if r["loadavg_1m_start"] <= 30]
    rest = [q for q in pooled_rows if q not in set(quiet)]

    def split(ids: list[int], base: str, policy: str) -> float:
        logs = [
            math.log(
                pooled_rows[q]["plan_ms"][pooled_rows[q]["policy_plan"][base]]
                / pooled_rows[q]["plan_ms"][pooled_rows[q]["policy_plan"][policy]]
            )
            for q in ids
        ]
        return math.exp(sum(logs) / len(logs))

    check(
        "b1 split",
        f"the same split (${split(quiet, 'flat_raw', 'flat_lower'):.2f}\\times$, "
        f"${split(quiet, 'native', 'deepdb_bi'):.2f}\\times$ on those {len(quiet)} queries; "
        f"${split(rest, 'flat_raw', 'flat_lower'):.2f}\\times$, "
        f"${split(rest, 'native', 'deepdb_bi'):.2f}\\times$ on the other {len(rest)})",
    )
    return n_checks, failures


def _walk(node: Any, prefix: str = "") -> list[tuple[str, dict[str, Any]]]:
    """Every bootstrap entry in a nested summary, with its path."""
    out: list[tuple[str, dict[str, Any]]] = []
    if isinstance(node, dict):
        for key, value in node.items():
            if isinstance(value, dict) and "point" in value:
                out.append((prefix + key, value))
            else:
                out.extend(_walk(value, f"{prefix}{key}/"))
    return out


def r8_checks(tex: str) -> tuple[int, list[str]]:
    """Run every r8 check on a LaTeX source; return (number of checks, failures)."""
    paper = norm(tex)

    runs = A1 / "stats_inject_learned.jsonl"
    summary = json.loads((A1 / "summary.json").read_text())
    judge = json.loads((A1 / "judge.json").read_text())
    cout = json.loads((A1 / "judge_cout.json").read_text())
    records = [
        json.loads(line) for line in runs.read_text().splitlines() if line.strip()
    ]
    direction = json.loads((A1 / "direction.json").read_text())
    replay = json.loads((A1 / "replay_check.json").read_text())
    calls = json.loads((A1 / "callseq_out.json").read_text())
    a5 = json.loads((A5 / "compare.json").read_text())
    pairs = summary["pairs"]
    allq = judge["all"]

    failures: list[str] = []
    n_checks = 0

    def check(name: str, needle: str) -> None:
        nonlocal n_checks
        n_checks += 1
        if norm(needle) in paper:
            logger.info("ok   %-34s %r", name, needle)
        else:
            logger.info("MISS %-34s %r", name, needle)
            failures.append(name)

    def require(name: str, condition: bool) -> None:
        nonlocal n_checks
        n_checks += 1
        if condition:
            logger.info("ok   %-34s (data condition)", name)
        else:
            logger.info("FAIL %-34s (data condition)", name)
            failures.append(name)

    # --- provenance: the summary must describe the run file as it is now
    digest = hashlib.sha256(runs.read_bytes()).hexdigest()
    require("a1 summary input hash", summary["inputs"].get(str(runs)) == digest)
    require("a1 n queries", summary["n_queries"] == 146 and allq["n"] == 146)
    require("a1 truth injection", summary["truth_injection_failures"] == [])
    require("a1 no high-load flag", summary["n_high_load"] == 0)

    # --- mapping of Han et al.'s estimates
    require("a1 call totals equal", calls["our_total"] == calls["han_total"] == 2603)
    check("a1 calls", "the same 2{,}603 join-size calls")
    same = sorted(v["same"] for v in replay.values())
    check("a1 replay", f"on {same[0]} to {same[-1]} of 146 queries")

    # --- table rows
    under = {
        k: f"{100 * direction[k]['query']['under']:.0f}\\%"
        for k in ("neurocard", "flat", "deepdb", "bayescard")
    }
    labels = {
        "neurocard": "NeuroCard",
        "flat": "FLAT",
        "deepdb": "DeepDB",
        "bayescard": "BayesCard",
        "native": "PG (ours)",
    }
    for src, label in labels.items():
        row = (
            f"{label} & {under.get(src, '--')} & "
            f"{ci(pairs[f'{src}_raw->{src}_upper']['geo_speedup'])} & "
            f"{ci(pairs[f'{src}_raw->{src}_lower']['geo_speedup'])} & "
            f"{ci(pairs[f'{src}_raw->truth']['geo_speedup'])} \\\\"
        )
        check(f"a1 table {src}", row)

    # --- text
    nt = pairs["native->truth"]["geo_speedup"]
    check(
        "a1 native to truth", f"gains ${nt['point']:.2f}\\times$ over the native plans"
    )
    require("a1 P5 window", 1.21 <= nt["point"] <= 1.48)
    check(
        "a1 neurocard raw vs native",
        f"run at {tex_ci(allq['native->neurocard_raw'])} the speed of the native ones",
    )
    nu = pairs["neurocard_raw->neurocard_upper"]
    check(
        "a1 neurocard upper",
        f"the upper guard changes {nu['plans_differ']} of 146 and gains "
        f"${nu['geo_speedup']['point']:.2f}\\times$ (true $C_{{out}}$ "
        f"${nu['geo_cout_ratio']['point']:.2f}\\times$), below the $1.5\\times$ we predicted",
    )
    require("a1 P1 magnitude failed", nu["geo_speedup"]["point"] < 1.5)
    require(
        "a1 neurocard floor inert",
        pairs["neurocard_raw->neurocard_lower"]["plans_differ"] == 0,
    )
    three = ("bayescard", "deepdb", "flat")
    lower = [pairs[f"{s}_raw->{s}_lower"]["geo_speedup"]["point"] for s in three]
    upper = [pairs[f"{s}_raw->{s}_upper"]["geo_speedup"]["point"] for s in three]
    lower_cout = [
        pairs[f"{s}_raw->{s}_lower"]["geo_cout_ratio"]["point"] for s in three
    ]
    check(
        "a1 floor range",
        f"the floor gains ${min(lower):.2f}$--${max(lower):.2f}\\times$, the upper guard "
        f"at most ${max(upper):.2f}\\times$",
    )
    check(
        "a1 floor cout range",
        f"(true $C_{{out}}$ ${min(lower_cout):.2f}$--${max(lower_cout):.2f}\\times$; post-hoc)",
    )
    # P2: which guard fires more (offline) against which gains more (executed)
    held = 0
    for src in ("neurocard", "flat", "deepdb", "bayescard"):
        q = direction[src]["query"]
        fires_upper = q["upper_fires"] > q["floor_fires"]
        gains_upper = (
            pairs[f"{src}_raw->{src}_upper"]["geo_speedup"]["point"]
            > pairs[f"{src}_raw->{src}_lower"]["geo_speedup"]["point"]
        )
        held += fires_upper == gains_upper
        if src in ("deepdb", "flat"):
            require(
                f"a1 P2 {src} fires upper, gains floor", fires_upper and not gains_upper
            )
    require("a1 P2 two of four", held == 2)
    check("a1 P2 text", "held for two sources of four")
    shares = []
    for src in ("bayescard", "deepdb", "flat", "neurocard"):
        bi = pairs[f"{src}_raw->{src}_bi"]["geo_speedup"]["point"]
        truth = pairs[f"{src}_raw->truth"]["geo_speedup"]["point"]
        require(f"a1 P3 {src}", bi < truth)
        shares.append(100 * math.log(bi) / math.log(truth))
    check(
        "a1 headroom share",
        f"({min(shares):.0f}--{max(shares):.0f}\\% on the log scale, post-hoc)",
    )
    bi_native = {
        s: allq[f"native->{s}_bi"] for s in ("bayescard", "flat", "deepdb", "neurocard")
    }
    check(
        "a1 guarded vs native",
        f"guarded BayesCard, FLAT and DeepDB plans are {tex_ci(bi_native['bayescard'])}, "
        f"{tex_ci(bi_native['flat'])} and {tex_ci(bi_native['deepdb'])} faster than native "
        f"(NeuroCard {tex_ci(bi_native['neurocard'])})",
    )
    require(
        "a1 P4 one of four",
        sum(v["point"] <= 1.10 for v in bi_native.values()) == 1
        and bi_native["neurocard"]["point"] <= 1.10,
    )
    check(
        "a1 bayescard raw vs native",
        f"through its raw estimates ({tex_ci(allq['native->bayescard_raw'])})",
    )
    check(
        "a1 guarded vs native cout",
        f"the three leads are {tex_ci(cout['native->bayescard_bi'])}, "
        f"{tex_ci(cout['native->flat_bi'])} and {tex_ci(cout['native->deepdb_bi'])}",
    )
    require(
        "a1 only bayescard lead clear in cout",
        cout["native->bayescard_bi"]["ci_low"] > 1.005
        and cout["native->deepdb_bi"]["ci_low"] < 1,
    )
    # sensitivities
    keys = [k for k, v in allq.items() if isinstance(v, dict)]
    worst = max(
        abs(round(judge[block][k]["point"], 2) - round(allq[k]["point"], 2))
        for block in ("cap_60s", "no_censored_query")
        for k in keys
    )
    require("a1 timeout sensitivity <= 0.05", worst <= 0.05 + 1e-9)
    check("a1 timeout text", "moves no figure by more than 0.05")
    require("a1 six censored queries", judge["n_censored_queries"] == 6)
    check("a1 six text", "dropping the six queries with a timeout")
    quiet = judge["start_load_le_30"]
    check("a1 quiet n", f"on the {quiet['n']} queries started at a load of at most 30")
    check(
        "a1 quiet flat floor",
        f"FLAT's floor (${quiet['flat_raw->flat_lower']['point']:.2f}\\times$)",
    )
    check(
        "a1 quiet deepdb vs native",
        f"DeepDB's lead (${quiet['native->deepdb_bi']['point']:.2f}\\times$) are within noise",
    )
    require(
        "a1 quiet both include one",
        quiet["flat_raw->flat_lower"]["ci_low"]
        <= 1
        <= quiet["flat_raw->flat_lower"]["ci_high"]
        and quiet["native->deepdb_bi"]["ci_low"]
        <= 1
        <= quiet["native->deepdb_bi"]["ci_high"],
    )

    # --- abstract
    check(
        "abstract a1 neurocard",
        f"NeuroCard's plans (${nu['geo_speedup']['point']:.2f}\\times$)",
    )
    check(
        "abstract a1 floor",
        f"the floor the other three's (${min(lower):.2f}$--${max(lower):.2f}\\times$)",
    )
    three_native = [bi_native[s]["point"] for s in ("bayescard", "flat", "deepdb")]
    require("a1 three exceed the predicted 1.10", min(three_native) > 1.10)
    # r9: the abstract no longer quotes BayesCard's lead; the conclusion states it.
    check(
        "conclusion a1 vs native",
        "guarded BayesCard plans beat PostgreSQL's own, against our prediction",
    )
    require(
        "conclusion a1 bayescard robust",
        bi_native["bayescard"]["ci_low"] > 1
        and judge["start_load_le_30"]["native->bayescard_bi"]["ci_low"] > 1
        and cout["native->bayescard_bi"]["ci_low"] > 1,
    )
    # load at the end of a query (limitations)
    ends = [r["loadavg_1m_end"] for r in records]
    check(
        "limitations a1 end load",
        f"({['zero', 'one', 'two', 'three', 'four', 'five'][sum(e > 60 for e in ends)]} queries ended above 60, "
        f"at most {max(ends):.1f})",
    )
    require(
        "a1 start load below main run's 59.8",
        max(r["loadavg_1m_start"] for r in records) <= 59.8,
    )

    # --- limitations tally: P1 and P4 failed, P2 held for two of four
    check(
        "limitations a1 tally",
        "of its five predictions two failed and one held for two sources of four",
    )

    # --- A5: the observable premise changes no certificate
    cells = [c for block in a5.values() for c in block.values()]
    require(
        "a5 no certificate changes", all(c["paper"] == c["observable"] for c in cells)
    )
    check("a5 text", "changes no certificate here or on JOB-light")

    # --- A7: build cost as reported by the LpBound artifact
    cost = json.loads((A1 / "bound_build_cost.json").read_text())["stats"]
    check(
        "a7 build cost",
        f"in {cost['lpbound_seconds']:.1f}\\,s and {cost['safebound_seconds']:.1f}\\,s "
        f"on STATS ({cost['lpbound_mb']:.2f} and {cost['safebound_mb']:.2f}\\,MB)",
    )
    require(
        "a5 covers both benchmarks",
        {"cert_observable_stats_r010", "cert_observable_joblight_r010"} <= set(a5),
    )

    # --- B1 (r10): the registered re-run on a second host
    b1_n, b1_failures = b1_checks(paper, records, summary, judge)
    n_checks += b1_n
    failures.extend(b1_failures)

    # --- r11: how few queries carry the floor's gain on our own estimates
    main_run = [
        json.loads(line)
        for line in (V3 / "stats_inject.jsonl").read_text().splitlines()
        if line.strip()
    ]
    floor_pairs = [
        (r["policy_plan"]["native_raw"], r["policy_plan"]["native_lower"], r["plan_ms"])
        for r in main_run
    ]
    floor_logs = sorted(
        math.log(max(ms[b], 1e-9) / max(ms[p], 1e-9)) for b, p, ms in floor_pairs
    )
    floor_median = (floor_logs[72] + floor_logs[73]) / 2
    check(
        "r11 floor concentration",
        f"floor ${math.exp(sum(floor_logs) / len(floor_logs)):.2f}\\times$, "
        f"median ${math.exp(floor_median):.2f}\\times$, "
        f"${math.exp(sum(floor_logs[:-5]) / (len(floor_logs) - 5)):.2f}\\times$ "
        "without its five largest ratios",
    )
    require(
        "r11 floor ratios cover the 146 queries",
        len(floor_logs) == 146 and sum(b != p for b, p, _ in floor_pairs) == 16,
    )
    pinning = re.search(
        r"taskset -c (\d+)-(\d+) \S*pg_ctl",
        (B1 / "registered" / "run_b1.sh").read_text(),
    )
    threads = re.search(
        r"\((\d+) cores, (\d+) threads\)",
        (B1 / "registered" / "PREREG.md").read_text(),
    )
    check(
        "r12 second host's pinning",
        f"server on {int(pinning.group(2)) - int(pinning.group(1)) + 1 if pinning else 0}"
        f" of {threads.group(2) if threads else 0} threads",
    )
    check(
        "r12 lower side of the bracket named",
        "with a sample as its lower side",
    )
    check("r11 Bergmann et al. cited", "Bergmann et al.~\\cite{bergmann2025elephant}")

    # --- the tag named in the text
    require(
        "tag r12 named twice, earlier tags nowhere",
        paper.count("pvldb2027-submission-r12") == 2
        and all(
            f"pvldb2027-submission-r{k}}}" not in tex
            and f"pvldb2027-submission-r{k}," not in tex
            for k in (7, 8, 9, 10, 11)
        ),
    )

    return n_checks, failures


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paper", type=Path, default=Path("docs/vldb_2027/paper.tex"))
    args = parser.parse_args()
    n_checks, failures = r8_checks(args.paper.read_text())
    if failures:
        logger.error("%d of %d FAILED: %s", len(failures), n_checks, failures)
        sys.exit(1)
    logger.info("all %d r8 checks pass on %s", n_checks, args.paper)


if __name__ == "__main__":
    main()
