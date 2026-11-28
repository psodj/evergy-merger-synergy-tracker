"""Write outputs/findings.md: the auto-generated executive memo.

Every number in it is computed from the outputs, so re-running the pipeline
on a newer PUDL release refreshes the memo with no hand edits.
"""

from __future__ import annotations

import re

import pandas as pd

from .om import FUEL_AND_PURCHASED_POWER, FUNCTION_LINES



def _m(x: float) -> str:
    if pd.isna(x):
        return "n/a"
    return f"-${abs(x):,.0f}M" if x < 0 else f"${x:,.0f}M"


def _verdict(implied_low, implied_high, target):
    if implied_low >= target:
        return "exceeds the target under every method"
    if implied_high < target:
        return "falls short of the target under every method"
    return "is above the target under some methods and below it under others"


SUBTOTAL = re.compile(r"(?:operations?_expenses?|maintenance_expenses?|_expenses?_electric|"
                      r"^power_production_expenses.*|administrative_and_general_operation_expense|"
                      r"other_power_supply_expense|regional_market_expenses)$")


def leaf_lines(items) -> list[str]:
    """Non-fuel leaf accounts (no subtotals, no fuel or purchased power)."""
    names = pd.Series(items["expense_type"].unique())
    keep = (~names.isin(list(FUNCTION_LINES.values()) + FUEL_AND_PURCHASED_POWER)
            & ~names.str.contains(SUBTOTAL)
            & (names != "operations_and_maintenance_expenses_electric"))
    return names[keep].tolist()


def swing_drivers(items, company, year, n=3):
    """Largest year-over-year moves among non-fuel leaf accounts for one utility."""
    if items is None:
        return []
    it = items[(items["company"] == company) & items["report_year"].isin([year - 1, year])]
    it = it[it["expense_type"].isin(leaf_lines(items))]
    w = it.pivot_table(index="expense_type", columns="report_year", values="musd", aggfunc="sum").fillna(0)
    if year - 1 not in w or year not in w:
        return []
    chg = (w[year] - w[year - 1])
    top = chg.reindex(chg.abs().sort_values(ascending=False).index).head(n)
    return [(k, v) for k, v in top.items() if abs(v) >= 1]


def write_findings(out_dir, meta, by_year, by_fn, by_parent, dq, targets, settings, items=None,
                   sens=None, late_dq=None, peer_out=None, cap=None, bt=None):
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
    cr = meta.get("cumulative_reported")
    excl = meta.get("adjusted_exclusions") or {}
    lines += [
        f"- **Cumulative {c['target_years']} (adjusted view):** non-fuel O&M came in "
        f"{_m(c['implied_low_total'])}-{_m(c['implied_high_total'])} below the estimated no-merger path "
        f"(median method {_m(c['implied_mid_total'])}), against a public NFOM savings target of "
        f"{_m(c['target_nfom_total'])}. The estimate "
        f"{_verdict(c['implied_low_total'], c['implied_high_total'], c['target_nfom_total'])}. "
        "These are cost reductions consistent with the merger savings plan; a top-down estimate can't "
        "prove the merger caused all of them.",
        f"- **{fy} run-rate:** implied savings of {_m(c['final_year_implied_mid'])} vs. a target of "
        f"{_m(c['final_year_target'])} "
        f"({_m(c['final_year_implied_mid'] - c['final_year_target'])} variance).",
    ]
    if c.get("implied_cpi_flat_ex_production_total") is not None:
        lines.append(
            f"- **Without production:** {_m(c['implied_cpi_flat_ex_production_total'])} of the cumulative "
            "implied savings (CPI method) comes from transmission, distribution, customer and A&G functions. "
            "Production savings overlap with plant retirements that were outside the merger plan, so this "
            "is the more conservative read.")
    for cl in targets.get("company_claims", []):
        if cl.get("cumulative_musd"):
            lines.append(
                f"- **Cross-check:** Evergy itself said ({cl['as_of']}) it saved more than "
                f"{_m(cl['cumulative_musd'])} in operating costs in the first five years, well above the "
                f"original target. This estimate's median of {_m(c['implied_mid_total'])} is "
                f"{c['implied_mid_total'] / cl['cumulative_musd']:.1f}x that figure. Note the company's "
                "number covers all operating costs, not just non-fuel O&M.")
    if cr and excl:
        lines.append(
            f"- **Adjusted vs. reported:** the adjusted view removes {len(excl)} accounts that are passed "
            f"through or swing for accounting reasons ({', '.join(f'`{k}`' for k in excl)}). On reported "
            f"NFOM the cumulative median would be {_m(cr['implied_mid_total'])}.")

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

    if peer_out:
        pm = meta.get("peers") or {}
        tc = pm.get("trend_check") or {}
        pl = peer_out["placebo"].dropna(subset=["implied_pct_of_baseline"])
        ev = pl[pl["is_evergy"]]
        others = pl[~pl["is_evergy"]]
        w = by_year[by_year["report_year"].isin(ty)]
        lines += ["", "## Peer comparison (utilities that didn't merge)", "",
                  f"- **Peer counterfactual:** if Evergy's cost per customer had moved like the median of "
                  f"{pm.get('count', '?')} nearby utilities that didn't merge, cumulative {c['target_years']} "
                  f"savings would be {_m(w['implied_peer_index'].sum())}. This is now one of the four "
                  "methods in the range above.",
                  f"- **Pre-merger fit ({tc.get('years', '')}):** Evergy's cost-per-customer index stayed within "
                  f"{tc.get('mean_abs_gap_pct', float('nan')):.1f}% of the peer median on average "
                  f"(largest gap {tc.get('max_abs_gap_pct', float('nan')):.1f}%; drift "
                  f"{tc.get('gap_slope_pct_per_year', float('nan')):+.1f} points a year). "
                  + ("The fit is reasonably close, so the peers are a credible stand-in."
                     if tc.get("mean_abs_gap_pct", 99) <= 5 and abs(tc.get("gap_slope_pct_per_year", 99)) <= 1.5
                     else "The fit is loose, so read the peer method with caution.")
                  + (" Evergy was already drifting below the peers before the merger, so part of the "
                     "post-merger gap may be a continuation of that trend; the peer estimate may be "
                     "somewhat high." if tc.get("gap_slope_pct_per_year", 0) < -0.5 else ""),
                  ]
        if not ev.empty and not others.empty:
            e = ev.iloc[0]
            beat = int((others["implied_pct_of_baseline"] < e["implied_pct_of_baseline"]).sum())
            lines.append(
                f"- **Placebo test:** treating each peer as if it had merged, Evergy's result "
                f"({e['implied_pct_of_baseline']:+.0f}% of its 2016-17 annual cost) ranks "
                f"{int(e['rank'])} of {len(pl)}; it is larger than {beat} of {len(others)} peers' placebo results "
                f"(peer range {others['implied_pct_of_baseline'].min():+.0f}% to "
                f"{others['implied_pct_of_baseline'].max():+.0f}%). "
                + ("Evergy stands outside the range of ordinary utility-to-utility variation."
                   if beat == len(others) else
                   "Some peers cut costs as much without merging, so part of Evergy's reduction may reflect "
                   "industry-wide or company-specific programs rather than the merger."))
        lines.append("- Peers are listed in `config/settings.yaml` with their selection rules; results in "
                     "`peer_index.csv`, `peer_panel.csv` and `peer_placebo.csv`.")

    if sens is not None and not sens.empty:
        lines += ["", "## How much do the excluded accounts matter?", "",
                  f"Cumulative {c['target_years']} implied savings under alternative exclusion sets "
                  f"(target {_m(c['target_nfom_total'])}). See `exclusion_sensitivity.csv`.", "",
                  "| Scenario | Low | Median | High | Median beats target? |",
                  "|---|---:|---:|---:|:---:|"]
        for r in sens.itertuples():
            lines.append(f"| {r.scenario} | {_m(r.implied_low)} | {_m(r.implied_mid)} | {_m(r.implied_high)} | "
                         f"{'yes' if r.mid_beats_target else 'no'} |")
        lo, hi = sens["implied_mid"].min(), sens["implied_mid"].max()
        head = sens.iloc[0]["implied_mid"]
        puts = sens[sens["scenario"].str.startswith("Put back") & ~sens["scenario"].str.contains(r"\+")]
        favorable = puts[puts["implied_mid"] < head - 25]   # excluding these raises the headline
        txt = (f"The median ranges {_m(lo)}-{_m(hi)} across these scenarios. "
               + ("It beats the target in every one. " if sens["mid_beats_target"].all() else ""))
        if favorable.empty:
            txt += "Putting accounts back raises the estimate, so the exclusions are a conservative choice."
        else:
            names = "; ".join(f"{r.scenario.replace('Put back ', '')} ({_m(head - r.implied_mid)})"
                              for r in favorable.itertuples())
            txt += ("Most exclusions lower the estimate, but these raise it by more than $25M: " + names
                    + ". Those are the judgment calls to scrutinize.")
        lines += ["", txt]

    lines += ["", "## Year by year", "",
              "| Year | Actual NFOM | Counterfactual (CPI) | Implied savings (range) | Target | Variance (median vs target) |",
              "|---|---:|---:|---:|---:|---:|"]
    for r in by_year[by_year["report_year"] >= min(ty) - 2].itertuples():
        tgt = _m(r.target_nfom) if pd.notna(r.target_nfom) else "-"
        var = _m(r.variance_mid_vs_target) if pd.notna(r.variance_mid_vs_target) else "-"
        lines.append(f"| {r.report_year} | {_m(r.actual_nfom)} | {_m(r.cpi_flat)} | "
                     f"{_m(r.implied_low)} to {_m(r.implied_high)} | {tgt} | {var} |")

    cs = meta.get("capital") or {}
    if cs.get("delivery_support"):
        g = cs["delivery_support"]
        o_sav = c["implied_mid_total"]
        lines += ["", "## Did the savings move to capital?", ""]
        if cs.get("has_peers") and pd.notna(g.get("cumulative_excess_musd")):
            ex = g["cumulative_excess_musd"]
            lines.append(
                f"- **Distribution, general and intangible plant additions, {c['target_years']}:** "
                f"{_m(g['cumulative_actual_musd'])} actual vs. {_m(g['cumulative_peer_path_musd'])} if Evergy's "
                f"additions per customer had grown like the peers' ({_m(abs(ex))} "
                + ("above" if ex >= 0 else "below") + " the peer path).")
            if ex <= 0:
                lines.append("- Evergy did **not** add capital faster than its peers in the areas where capitalized "
                             "overhead shows up, so there's no sign the O&M savings were relabeled as capital.")
            else:
                share = ex / o_sav if o_sav else float("nan")
                lines.append(
                    f"- That excess is {share:.0%} of the {_m(o_sav)} median O&M saving. It's an **upper bound** on "
                    "cost that could have shifted: capital growth also reflects grid investment unrelated to the "
                    "merger. "
                    + ("Even if all of it were shifted cost, savings would still exceed the target."
                       if o_sav - ex > c["target_nfom_total"] else
                       "If most of it were shifted cost, the remaining savings would fall below the target, so "
                       "this needs a closer look (capitalization policies, overhead rates)."))
        else:
            lines.append("- Peer plant data not extracted yet (`python -m synergy peers`), so only Evergy's own "
                         "trend is available.")
        tr = cs.get("transmission") or {}
        tex = tr.get("cumulative_excess_musd", float("nan"))
        if pd.notna(tex) and tex > 0 and cs.get("has_peers"):
            cushion = o_sav - c["target_nfom_total"]
            lines.append(
                f"- **Open question, transmission:** Evergy's transmission additions ran {_m(tex)} above the peer "
                "path. Transmission spending is usually driven by large regional (SPP) projects rather than overhead, but "
                "transmission capital earns a return through formula rates, so a skeptic could ask. "
                + (f"Savings stay above the target unless more than {cushion / tex:.0%} of that extra transmission "
                   "spending were relabeled O&M." if cushion > 0 else ""))

    bsum = meta.get("bills") or {}
    if bsum:
        lines += ["", "## Did customers see the benefit?", ""]
        if bsum.get("has_peers") and pd.notna(bsum.get("nonfuel_per_customer_peer_index_final_target_year")):
            e22 = bsum["nonfuel_per_customer_evergy_index_final_target_year"] * 100
            p22 = bsum["nonfuel_per_customer_peer_index_final_target_year"] * 100
            eL = bsum["nonfuel_per_customer_evergy_index_latest"] * 100
            pL = bsum["nonfuel_per_customer_peer_index_latest"] * 100
            lines.append(
                f"- **Non-fuel revenue per customer** (revenue minus fuel and purchased power, the part of the "
                f"bill that covers everything else): indexed to 2016-17, Evergy {e22:.0f} vs. peer median "
                f"{p22:.0f} in {max(ty)}, and {eL:.0f} vs. {pL:.0f} in {bsum['latest_year']}.")
            lines.append(
                f"- **Pre-merger fit ({bsum['pre_fit_years']}):** Evergy tracked the peer median within "
                f"{bsum['pre_fit_mean_abs_gap_pts']:.1f} points on average (largest gap "
                f"{bsum['pre_fit_max_abs_gap_pts']:.1f}). The divergence starts at the merger.")
            g = bsum["nonfuel_gap_target_years_musd"]
            lines.append(
                f"- **Dollar difference:** on the peers' path, Evergy's customers would have paid {_m(abs(g))} "
                + ("more" if g > 0 else "less") + f" in non-fuel revenue over {c['target_years']} "
                f"({_m(abs(bsum['nonfuel_gap_through_latest_musd']))} through {bsum['latest_year']}).")
            if g > 0 and c["implied_mid_total"]:
                lines.append(
                    f"- **That's {g / c['implied_mid_total']:.1f}x the {_m(c['implied_mid_total'])} O&M saving,** so "
                    "it can't all be merger savings reaching customers. The rest likely reflects the base-rate freeze and "
                    "peers raising rates for their own investment programs; this data can't split the two.")
            if bsum.get("placebo_rank"):
                evp = [r["cum_gap_pts"] for r in bsum["placebo"] if r["is_evergy"]][0]
                nxt = bsum["placebo_next_best_pts"]
                close = evp > 0 and nxt >= 0.8 * evp
                lines.append(
                    f"- **Placebo test:** Evergy's gap ranks {bsum['placebo_rank']} of {bsum['placebo_n']} "
                    f"({evp:+.0f} cumulative index points vs. {nxt:+.0f} for the closest peer). "
                    + ("That margin is thin: at least one peer saw a similar divergence without merging, so "
                       "Evergy's result is large but not unusual." if close else
                       "Evergy stands well outside the peers' range." if bsum["placebo_rank"] == 1 else ""))
            rg = bsum["retail_gap_target_years_musd"]
            lines.append(
                f"- **All-in retail price per kWh** (including fuel) shows the same direction: "
                f"{bsum['evergy_cents_baseline']:.2f}¢ in 2016-17 vs. {bsum['evergy_cents_final_target_year']:.2f}¢ "
                f"in {max(ty)} ({bsum['cents_per_kwh_evergy_index_final_target_year'] * 100:.0f} vs. peer "
                f"{bsum['cents_per_kwh_peer_index_final_target_year'] * 100:.0f}). Its dollar gap ({_m(abs(rg))}) "
                f"is less reliable: {_m(abs(bsum['retail_gap_fuel_shock_years_musd']))} of it falls in the "
                "fuel-shock years.")
            lines.append(
                "- **Bottom line:** Evergy's customers saw much smaller increases than peers' customers after the "
                "merger, consistent with the merger commitments (bill credits, rate freeze) and savings flowing into "
                "rates. The direction is clear; the size can't be attributed to the merger, and total revenue "
                "includes wholesale and transmission revenue.")
        else:
            lines.append("- Peer data not available, so only Evergy's own trend is shown.")

    counts = dq["severity"].value_counts()
    lines += ["", "## Data quality", "",
              f"{counts.get('error', 0)} errors, {counts.get('warning', 0)} warnings and "
              f"{counts.get('info', 0)} informational flags. See `data_quality_log.csv`.", ""]
    for chk, n in dq.groupby("check").size().sort_values(ascending=False).items():
        lines.append(f"- `{chk}`: {n}")

    short = {k: v["short"] for k, v in settings["utilities"].items()}
    big = dq[(dq["check"] == "large_yoy_change") & dq["value"].notna()].copy()
    if not big.empty and items is not None:
        lines += ["", "### What drove the biggest swings", "",
                  "Largest line-item moves behind each flagged swing over $15M "
                  "(see `om_line_items.csv`):", ""]
        seen = set()
        for r in big.itertuples():
            key = (r.company, r.report_year)
            if key in seen:
                continue
            drivers = swing_drivers(items, r.company, int(r.report_year))
            if not drivers or max(abs(v) for _, v in drivers) < 15:
                continue
            seen.add(key)
            lines.append(f"- **{short.get(r.company, r.company)}, {int(r.report_year)}:** " +
                         "; ".join(f"`{k}` {v:+,.0f}M" for k, v in drivers))

    if meta.get("excluded_years"):
        ys = ", ".join(str(y) for y in meta["excluded_years"])
        n = 0 if late_dq is None else len(late_dq)
        lines += ["", f"### Why {ys} is excluded", "",
                  f"The same checks found {n} issues in {ys} (`data_quality_excluded_years.csv`):", ""]
        if late_dq is not None and not late_dq.empty:
            for r in late_dq.itertuples():
                lines.append(f"- {short.get(r.company, r.company)}, {int(r.report_year)}: {r.detail}")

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
