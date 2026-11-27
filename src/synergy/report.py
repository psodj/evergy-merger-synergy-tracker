"""Write outputs/findings.md: the auto-generated executive memo.

Every number in it is computed from the outputs, so re-running the pipeline
on a newer PUDL release refreshes the memo with no hand edits.
"""

from __future__ import annotations

import pandas as pd

from .fixed_assets import PLANT_FUNCTIONS

FN_NAMES = {**{v: v.replace("_", " ").capitalize() for v in PLANT_FUNCTIONS.values()}}


def _m(x: float) -> str:
    return f"${x:,.0f}M" if pd.notna(x) else "n/a"


def _verdict(implied_low, implied_high, target):
    if implied_low >= target:
        return "**met or beat** the target under every method"
    if implied_high < target:
        return "**fell short** of the target under every method"
    return "is **within the range** of the target, so the answer depends on the counterfactual method"


def write_findings(out_dir, meta, by_year, by_fn, by_parent, gaps, dq, targets, settings):
    c = meta["cumulative"]
    ty = settings["analysis"]["target_years"]
    fy = c["final_year"]
    lines = []
    if meta["synthetic"]:
        lines += ["> **SYNTHETIC TEST DATA - NOT REAL.** These numbers come from a generated fixture used",
                  "> to test the code. They say nothing about Evergy. Run `make all` for real results.", ""]
    lines += [
        "# Findings: Evergy merger synergy tracker",
        "",
        f"_Generated {meta['generated']} from PUDL release `{meta['pudl_release']}` "
        f"(FERC Form 1, report years {min(meta['years'])}-{max(meta['years'])})._",
        "",
        "## Bottom line",
        "",
    ]
    if not c["complete"]:
        lines.append(f"- Data covers only {c['years_available']} of the {c['target_years']} target window; "
                     "the cumulative comparison below is partial.")
    lines += [
        f"- **Cumulative {c['target_years']}:** FERC filings imply non-fuel O&M savings of "
        f"{_m(c['implied_low_total'])}-{_m(c['implied_high_total'])} (median method {_m(c['implied_mid_total'])}) "
        f"against a public NFOM target of {_m(c['target_nfom_total'])}. The estimate "
        f"{_verdict(c['implied_low_total'], c['implied_high_total'], c['target_nfom_total'])}.",
        f"- **{fy} run-rate:** implied savings of {_m(c['final_year_implied_mid'])} vs. a target of "
        f"{_m(c['final_year_target'])} "
        f"({_m(c['final_year_implied_mid'] - c['final_year_target'])} variance).",
    ]

    fn = by_fn[by_fn["report_year"] == fy].sort_values("implied_savings", ascending=False)
    if not fn.empty:
        top = fn.head(3)
        worst = fn.tail(1).iloc[0]
        lines.append("- **Where it came from (" + str(fy) + "):** " + "; ".join(
            f"{r.label} {_m(r.implied_savings)}" for r in top.itertuples())
            + f". Weakest: {worst.label} ({_m(worst.implied_savings)}).")

    p = by_parent[by_parent["report_year"].isin(ty)]
    if not p.empty:
        cols = [c_ for c_ in p.columns if c_.startswith("implied_")]
        sp = p.assign(mid=p[cols].median(axis=1)).groupby("legacy_parent")["mid"].sum()
        lines.append("- **By legacy company (cumulative, median method):** " +
                     "; ".join(f"{k} side {_m(v)}" for k, v in sp.items()) + ".")

    lines += ["", "## Year by year", "",
              "| Year | Actual NFOM | Counterfactual (CPI) | Implied savings (range) | Target | Variance (median vs target) |",
              "|---|---:|---:|---:|---:|---:|"]
    for r in by_year[by_year["report_year"] >= min(ty) - 2].itertuples():
        tgt = _m(r.target_nfom) if pd.notna(r.target_nfom) else "-"
        var = _m(r.variance_mid_vs_target) if pd.notna(r.variance_mid_vs_target) else "-"
        lines.append(f"| {r.report_year} | {_m(r.actual_nfom)} | {_m(r.cpi_flat)} | "
                     f"{_m(r.implied_low)} to {_m(r.implied_high)} | {tgt} | {var} |")

    lines += ["", "## Fixed-asset harmonization", ""]
    if gaps.empty:
        lines.append("No depreciation data available to compare.")
    else:
        for y, g in gaps.groupby("report_year"):
            flagged = g[g["flag"] & (g["function"] != "total")]
            lines.append(f"- **{y}:** {len(flagged)} plant functions where implied depreciation rates differ "
                         f"by more than {settings['analysis']['depreciation_rate_spread_flag'] * 1e4:.0f} bps "
                         "across the legacy utilities.")
            for r in flagged.head(4).itertuples():
                lines.append(f"  - {FN_NAMES.get(r.function, r.function)}: {r.lowest} {r.lowest_rate:.2%} vs "
                             f"{r.highest} {r.highest_rate:.2%} ({r.spread_bps:,.0f} bps, "
                             f"{_m(r.plant_musd)} of plant)")
        lines.append("- Each state commission sets the depreciation rates, so these gaps stay open until a "
                     "depreciation study is filed in each jurisdiction. That makes them a long-running "
                     "integration item, not a quick fix.")

    counts = dq["severity"].value_counts()
    lines += ["", "## Data quality", "",
              f"{counts.get('error', 0)} errors, {counts.get('warning', 0)} warnings and "
              f"{counts.get('info', 0)} informational flags. See `data_quality_log.csv`.", ""]
    for chk, n in dq.groupby("check").size().sort_values(ascending=False).items():
        lines.append(f"- `{chk}`: {n}")

    lines += ["", "## Read with care", "",
              "- This is a top-down estimate. It can't separate merger savings from plant retirements, "
              "weather, storms or accounting reclassifications. Known confounders are listed in "
              "`config/targets.yaml`.",
              "- The public target is gross savings. The company also reported costs to achieve "
              f"(five-year net target {_m(targets['gross_efficiencies']['net_of_costs_to_achieve_five_year_total'])}"
              f" vs gross {_m(targets['gross_efficiencies']['five_year_total'])}).",
              "- FERC Form 1 covers the regulated electric utilities only, not holding-company costs that "
              "weren't allocated to them.",
              ""]
    (out_dir / "findings.md").write_text("\n".join(lines))
