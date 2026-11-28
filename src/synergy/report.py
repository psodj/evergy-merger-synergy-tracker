"""Write outputs/findings.md: the memo, built from the outputs.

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
        return "beats the target with every method"
    if implied_high < target:
        return "misses the target with every method"
    return "beats the target with some methods and misses it with others"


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
        lines += ["> **FAKE TEST DATA.** These numbers come from made-up utilities I use to test the code.",
                  "> They don't say anything about Evergy. Run `make all` for the real results.", ""]
    lines += [
        "# Findings: Evergy merger synergy tracker",
        "",
        f"_Built {meta['generated']} from PUDL release `{meta['pudl_release']}` "
        f"(FERC Form 1, report years {min(meta['years'])}-{max(meta['years'])})._",
        "",
        "## The short version",
        "",
    ]
    if not c["complete"]:
        lines.append(f"- The data only covers {c['years_available']} of {c['target_years']}, so the totals "
                     "below are partial.")
    cr = meta.get("cumulative_reported")
    excl = meta.get("adjusted_exclusions") or {}
    lines += [
        f"- **{c['target_years']} total (adjusted view):** non-fuel O&M came in "
        f"{_m(c['implied_low_total'])} to {_m(c['implied_high_total'])} below what it probably would have been "
        f"without the merger. The middle estimate is {_m(c['implied_mid_total'])}. The target was "
        f"{_m(c['target_nfom_total'])}, and the estimate "
        f"{_verdict(c['implied_low_total'], c['implied_high_total'], c['target_nfom_total'])}. "
        "The cost cuts line up with the merger plan, but this doesn't prove the merger caused all of them.",
        f"- **{fy} by itself:** {_m(c['final_year_implied_mid'])} in savings against a "
        f"{_m(c['final_year_target'])} target, a difference of "
        f"{_m(c['final_year_implied_mid'] - c['final_year_target'])}.",
    ]
    if c.get("implied_cpi_flat_ex_production_total") is not None:
        lines.append(
            f"- **Without production:** {_m(c['implied_cpi_flat_ex_production_total'])} of the savings (CPI "
            "method) comes from transmission, distribution, customer and A&G. Some production savings come from "
            "plant retirements that weren't part of the merger plan, so this is the conservative number.")
    for cl in targets.get("company_claims", []):
        if cl.get("cumulative_musd"):
            lines.append(
                f"- **Gut check:** Evergy said in {cl['as_of']} that it saved over "
                + (f"${cl['cumulative_musd'] / 1000:g}B" if cl['cumulative_musd'] >= 1000 else _m(cl['cumulative_musd']))
                + " in operating costs in the first five years. My middle estimate of "
                f"{_m(c['implied_mid_total'])} is "
                + ("about the same" if abs(c['implied_mid_total'] / cl['cumulative_musd'] - 1) < 0.1 else
                   f"{c['implied_mid_total'] / cl['cumulative_musd']:.1f}x that")
                + ". Their number covers all operating costs though, not just non-fuel O&M.")
    if cr and excl:
        lines.append(
            f"- **Adjusted vs. reported:** the adjusted view leaves out {len(excl)} accounts that are passed "
            f"through or swing for accounting reasons ({', '.join(f'`{k}`' for k in excl)}). With every account "
            f"included, the middle estimate would be {_m(cr['implied_mid_total'])}.")

    fn = by_fn[by_fn["report_year"] == fy].sort_values("implied_savings", ascending=False)
    if not fn.empty:
        top = fn.head(3)
        worst = fn.tail(1).iloc[0]
        lines.append("- **Where it came from in " + str(fy) + ":** " + ", ".join(
            f"{r.label} {_m(r.implied_savings)}" for r in top.itertuples())
            + f". The weakest was {worst.label} ({_m(worst.implied_savings)}).")

    p = by_parent[by_parent["report_year"].isin(ty)]
    if not p.empty:
        cols = [c_ for c_ in p.columns if c_.startswith("implied_")]
        sp = p.assign(mid=p[cols].median(axis=1)).groupby("legacy_parent")["mid"].sum()
        lines.append("- **By legacy company (total, middle estimate):** " +
                     ", ".join(f"{k} side {_m(v)}" for k, v in sp.items()) + ".")

    if peer_out:
        pm = meta.get("peers") or {}
        tc = pm.get("trend_check") or {}
        pl = peer_out["placebo"].dropna(subset=["implied_pct_of_baseline"])
        ev = pl[pl["is_evergy"]]
        others = pl[~pl["is_evergy"]]
        w = by_year[by_year["report_year"].isin(ty)]
        lines += ["", "## Compared to utilities that didn't merge", "",
                  f"- **Peer estimate:** if Evergy's cost per customer had moved like the median of "
                  f"{pm.get('count', '?')} nearby utilities that didn't merge, the {c['target_years']} savings "
                  f"would be {_m(w['implied_peer_index'].sum())}. This is one of the four methods in the range above.",
                  f"- **Before the merger ({tc.get('years', '')}):** Evergy stayed within "
                  f"{tc.get('mean_abs_gap_pct', float('nan')):.1f}% of the peer median on average. The biggest gap "
                  f"was {tc.get('max_abs_gap_pct', float('nan')):.1f}%, and it drifted "
                  f"{tc.get('gap_slope_pct_per_year', float('nan')):+.1f} points a year. "
                  + ("That's pretty close, so the peers are a fair comparison."
                     if tc.get("mean_abs_gap_pct", 99) <= 5 and abs(tc.get("gap_slope_pct_per_year", 99)) <= 1.5
                     else "That's a loose fit, so I wouldn't lean too hard on the peer method.")
                  + (" Evergy was already drifting below the peers before the merger though, so some of the "
                     "gap after the merger could just be that trend continuing. The peer number might be a "
                     "little high." if tc.get("gap_slope_pct_per_year", 0) < -0.5 else ""),
                  ]
        if not ev.empty and not others.empty:
            e = ev.iloc[0]
            beat = int((others["implied_pct_of_baseline"] < e["implied_pct_of_baseline"]).sum())
            lines.append(
                f"- **Placebo test:** I treated each peer as if it had merged. Evergy's result "
                f"({e['implied_pct_of_baseline']:+.0f}% of its 2016-17 annual cost) ranks "
                f"{int(e['rank'])} of {len(pl)}, "
                + (f"ahead of all {len(others)} peers" if beat == len(others) else f"ahead of {beat} of the {len(others)} peers")
                + ". The peers ranged from "
                f"{others['implied_pct_of_baseline'].min():+.0f}% to "
                f"{others['implied_pct_of_baseline'].max():+.0f}%. "
                + ("Evergy is outside the normal range of differences between utilities."
                   if beat == len(others) else
                   "Some peers cut costs as much without merging, so some of Evergy's cuts could be things "
                   "happening across the industry and not the merger."))
        lines.append("- The peer list and how I picked them are in `config/settings.yaml`. The results are in "
                     "`peer_index.csv`, `peer_panel.csv` and `peer_placebo.csv`.")

    if sens is not None and not sens.empty:
        lines += ["", "## How much do the excluded accounts matter?", "",
                  f"Total {c['target_years']} savings if you put the excluded accounts back "
                  f"(target {_m(c['target_nfom_total'])}). Also in `exclusion_sensitivity.csv`.", "",
                  "| Scenario | Low | Median | High | Median beats target? |",
                  "|---|---:|---:|---:|:---:|"]
        for r in sens.itertuples():
            lines.append(f"| {r.scenario} | {_m(r.implied_low)} | {_m(r.implied_mid)} | {_m(r.implied_high)} | "
                         f"{'yes' if r.mid_beats_target else 'no'} |")
        lo, hi = sens["implied_mid"].min(), sens["implied_mid"].max()
        head = sens.iloc[0]["implied_mid"]
        puts = sens[sens["scenario"].str.startswith("Put back") & ~sens["scenario"].str.contains(r"\+")]
        favorable = puts[puts["implied_mid"] < head - 25]   # excluding these raises the headline
        txt = (f"The middle estimate ranges from {_m(lo)} to {_m(hi)}. "
               + ("It beats the target every time. " if sens["mid_beats_target"].all() else ""))
        if favorable.empty:
            txt += "Putting accounts back raises the estimate, so leaving them out is the conservative choice."
        else:
            names = "; ".join(f"{r.scenario.replace('Put back ', '')} ({_m(head - r.implied_mid)})"
                              for r in favorable.itertuples())
            txt += ("Most of the exclusions lower the estimate. These raise it by more than $25M: " + names
                    + ". Those are the ones worth a closer look.")
        lines += ["", txt]

    lines += ["", "## Year by year", "",
              "| Year | Actual NFOM | No-merger estimate (CPI) | Savings (range) | Target | Middle estimate vs. target |",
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
                f"- **Distribution, general and intangible plant added, {c['target_years']}:** "
                f"{_m(g['cumulative_actual_musd'])}. If Evergy had grown like the peers it would have been "
                f"{_m(g['cumulative_peer_path_musd'])}, so Evergy was {_m(abs(ex))} "
                + ("above" if ex >= 0 else "below") + " the peers.")
            if ex <= 0:
                lines.append("- Evergy didn't add capital faster than the peers in the areas where capitalized "
                             "overhead shows up. I don't see any sign the O&M savings were just moved to capital.")
            else:
                share = ex / o_sav if o_sav else float("nan")
                lines.append(
                    f"- That extra is {share:.0%} of the {_m(o_sav)} O&M savings. It's the most that could have "
                    "shifted, since capital also grows for reasons that have nothing to do with the merger. "
                    + ("Even if all of it was shifted cost, the savings would still beat the target."
                       if o_sav - ex > c["target_nfom_total"] else
                       "If most of it was shifted cost, the savings would drop below the target, so this needs a "
                       "closer look at capitalization policies and overhead rates."))
        else:
            lines.append("- The peer plant data hasn't been pulled yet (`python -m synergy peers`), so this only "
                         "shows Evergy's own trend.")
        tr = cs.get("transmission") or {}
        tex = tr.get("cumulative_excess_musd", float("nan"))
        if pd.notna(tex) and tex > 0 and cs.get("has_peers"):
            cushion = o_sav - c["target_nfom_total"]
            lines.append(
                f"- **Open question on transmission:** Evergy's transmission additions were {_m(tex)} above the "
                "peers. That's usually big regional (SPP) projects and not overhead, but transmission earns a return "
                "through formula rates, so it's a fair thing to ask about. "
                + (f"The savings stay above the target unless more than {cushion / tex:.0%} of that extra "
                   "transmission spending was really O&M." if cushion > 0 else ""))

    bsum = meta.get("bills") or {}
    if bsum:
        lines += ["", "## Did customers see the benefit?", ""]
        if bsum.get("has_peers") and pd.notna(bsum.get("nonfuel_per_customer_peer_index_final_target_year")):
            e22 = bsum["nonfuel_per_customer_evergy_index_final_target_year"] * 100
            p22 = bsum["nonfuel_per_customer_peer_index_final_target_year"] * 100
            eL = bsum["nonfuel_per_customer_evergy_index_latest"] * 100
            pL = bsum["nonfuel_per_customer_peer_index_latest"] * 100
            lines.append(
                f"- **Non-fuel revenue per customer** (revenue minus fuel and purchased power, which is the part of "
                f"the bill that pays for everything else): with 2016-17 = 100, Evergy was at {e22:.0f} and the peers "
                f"were at {p22:.0f} in {max(ty)}. In {bsum['latest_year']} it was {eL:.0f} vs. {pL:.0f}.")
            lines.append(
                f"- **Before the merger ({bsum['pre_fit_years']}):** Evergy stayed within "
                f"{bsum['pre_fit_mean_abs_gap_pts']:.1f} points of the peers on average, and the biggest gap was "
                f"{bsum['pre_fit_max_abs_gap_pts']:.1f}. The split starts at the merger.")
            g = bsum["nonfuel_gap_target_years_musd"]
            lines.append(
                f"- **In dollars:** if Evergy had followed the peers, its customers would have paid {_m(abs(g))} "
                + ("more" if g > 0 else "less") + f" over {c['target_years']}, and "
                f"{_m(abs(bsum['nonfuel_gap_through_latest_musd']))} through {bsum['latest_year']}.")
            if g > 0 and c["implied_mid_total"]:
                lines.append(
                    f"- **That's {g / c['implied_mid_total']:.1f}x the {_m(c['implied_mid_total'])} O&M savings,** so "
                    "it can't all be merger savings getting passed to customers. The rest is probably the rate freeze "
                    "and the peers raising rates for their own investments. I can't split those apart with this data.")
            if bsum.get("placebo_rank"):
                evp = [r["cum_gap_pts"] for r in bsum["placebo"] if r["is_evergy"]][0]
                nxt = bsum["placebo_next_best_pts"]
                close = evp > 0 and nxt >= 0.8 * evp
                lines.append(
                    f"- **Placebo test:** Evergy's gap ranks {bsum['placebo_rank']} of {bsum['placebo_n']} "
                    f"({evp:+.0f} index points over the period vs. {nxt:+.0f} for the closest peer). "
                    + ("That's close. At least one peer saw almost the same split without merging, so Evergy's "
                       "result is big but not unusual." if close else
                       "Evergy is well outside the peers' range." if bsum["placebo_rank"] == 1 else ""))
            rg = bsum["retail_gap_target_years_musd"]
            lines.append(
                f"- **The all-in price per kWh** (with fuel) points the same way. It was "
                f"{bsum['evergy_cents_baseline']:.2f}¢ in 2016-17 and {bsum['evergy_cents_final_target_year']:.2f}¢ "
                f"in {max(ty)}, an index of {bsum['cents_per_kwh_evergy_index_final_target_year'] * 100:.0f} vs. "
                f"{bsum['cents_per_kwh_peer_index_final_target_year'] * 100:.0f} for the peers. I wouldn't trust "
                f"its dollar gap ({_m(abs(rg))}) as much though, since "
                f"{_m(abs(bsum['retail_gap_fuel_shock_years_musd']))} of it is from the fuel spike years.")
            lines.append(
                "- **Bottom line:** Evergy's customers saw much smaller increases than the peers' customers after "
                "the merger. That fits with the merger commitments (bill credits and the rate freeze) and the savings "
                "making it into rates. The direction is pretty clear. The size isn't something I'd credit to the "
                "merger, and total revenue also includes wholesale and transmission revenue.")
        else:
            lines.append("- There's no peer data yet, so this only shows Evergy's own trend.")

    counts = dq["severity"].value_counts()
    lines += ["", "## Data quality", "",
              f"{counts.get('error', 0)} errors, {counts.get('warning', 0)} warnings and "
              f"{counts.get('info', 0)} info flags. The full list is in `data_quality_log.csv`.", ""]
    for chk, n in dq.groupby("check").size().sort_values(ascending=False).items():
        lines.append(f"- `{chk}`: {n}")

    short = {k: v["short"] for k, v in settings["utilities"].items()}
    big = dq[(dq["check"] == "large_yoy_change") & dq["value"].notna()].copy()
    if not big.empty and items is not None:
        lines += ["", "### What drove the biggest swings", "",
                  "The biggest account moves behind each swing over $15M "
                  "(details in `om_line_items.csv`):", ""]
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
        lines += ["", f"### Why I left out {ys}", "",
                  f"The same checks found {n} problems in {ys} (also in `data_quality_excluded_years.csv`):", ""]
        if late_dq is not None and not late_dq.empty:
            for r in late_dq.itertuples():
                lines.append(f"- {short.get(r.company, r.company)}, {int(r.report_year)}: {r.detail}")

    lines += ["", "## Things to keep in mind", "",
              "- This is a top-down estimate. It can't separate merger savings from plant retirements, "
              "weather, storms or accounting changes. The known ones are listed in `config/targets.yaml`.",
              "- The target is gross savings. Evergy also reported costs to achieve the merger (the five-year "
              f"net target was {_m(targets['gross_efficiencies']['net_of_costs_to_achieve_five_year_total'])}"
              f" vs. {_m(targets['gross_efficiencies']['five_year_total'])} gross).",
              "- FERC Form 1 only covers the regulated utilities. Holding company costs only show up if they "
              "were allocated down to them.",
              ""]
    (out_dir / "findings.md").write_text("\n".join(lines))
