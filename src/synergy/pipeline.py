"""Run the full analysis on data/interim/ and write everything to outputs/."""

from __future__ import annotations

import json
from datetime import date

import pandas as pd

from . import bills, capital, charts, fixed_assets as fa, om, peers, quality, report
from .config import Paths, load_settings, load_targets


def load_interim(paths: Paths) -> dict[str, pd.DataFrame]:
    out = {}
    for key in ("om", "revenue", "plant"):
        f = paths.interim / f"{key}.parquet"
        if not f.exists():
            raise FileNotFoundError(f"{f} not found. Run `python -m synergy fetch` first.")
        out[key] = pd.read_parquet(f)
    return out


def run(paths: Paths, synthetic: bool = False) -> dict:
    settings, targets = load_settings(), load_targets()
    a = settings["analysis"]
    d = load_interim(paths)
    last = a.get("last_year", 9999)
    late = {k: v[v["report_year"] > last] for k, v in d.items()}
    late_ctx = {k: v[v["report_year"] >= last] for k, v in d.items()}  # + last year, for swing checks
    for k in d:
        d[k] = d[k][(d[k]["report_year"] >= a["first_year"]) & (d[k]["report_year"] <= last)]
    years = sorted(d["om"]["report_year"].unique().tolist())

    # --- O&M synergy tracking -------------------------------------------
    # Two views: "reported" NFOM, and "adjusted" NFOM with pass-through and
    # accounting-driven accounts removed (config: analysis.adjusted_exclusions).
    # The adjusted view is the headline.
    wide = om.om_wide(d["om"])
    excl = a.get("adjusted_exclusions") or {}
    cust = om.customers(d["revenue"])
    fom_rep = om.function_om(wide)
    fom = om.function_om(wide, excl)

    # --- Peer comparison (fourth counterfactual), if the peer extract exists
    peer_data, pidx, pidx_rep, peer_out = None, None, None, None
    peer_plant, peer_rev_kept, peer_cust, peer_om_kept = None, None, None, None
    pf = paths.interim / "peers_om.parquet"
    if pf.exists() and settings.get("peers"):
        p_om = pd.read_parquet(pf)
        p_rev = pd.read_parquet(paths.interim / "peers_revenue.parquet")
        keep = lambda x: x[(x["report_year"] >= a["first_year"]) & (x["report_year"] <= last)]  # noqa: E731
        peer_om_kept = keep(p_om)
        peer_wide = om.om_wide(peer_om_kept)
        peer_rev_kept = keep(p_rev)
        peer_cust = peers.peer_customers(peer_rev_kept)
        ppf = paths.interim / "peers_plant.parquet"
        if ppf.exists():
            peer_plant = keep(pd.read_parquet(ppf))
        peer_data = (peer_wide, peer_cust)
        pidx = peers.peer_index(peer_wide, peer_cust, excl, settings)
        pidx_rep = peers.peer_index(peer_wide, peer_cust, {}, settings)
        labels = {k: v["label"] for k, v in settings["peers"].items()}
        base = a["baseline_years"]
        mn = settings.get("peer_settings", {}).get("min_peers_per_year", 5)
        med = peers.peer_median_index(peers.per_customer_index(
            peers.peer_nfom(peer_wide, excl), peer_cust, base), mn)
        ev_idx = peers.evergy_index(fom, cust, base)
        idx_table = med.join(ev_idx.rename("evergy_index"), how="outer").reset_index()
        peer_out = {
            "index": idx_table,
            "panel": peers.panel(peer_wide, peer_cust, excl, settings, labels),
            "placebo": peers.placebo(peer_wide, peer_cust, excl, settings, fom, cust, labels),
            "trend": peers.trend_check(ev_idx, med["peer_median"], settings),
        }

    by_year_rep = om.synergy_by_year(fom_rep, cust, targets, settings, pidx_rep)
    by_fn_rep = om.synergy_by_function(fom_rep, settings)
    by_year = om.synergy_by_year(fom, cust, targets, settings, pidx)
    by_fn = om.synergy_by_function(fom, settings)
    by_parent = om.synergy_by_parent(fom, cust, settings["utilities"], settings, pidx)
    cumulative = om.cumulative_summary(by_year, targets, settings, by_fn)
    cumulative_rep = om.cumulative_summary(by_year_rep, targets, settings, by_fn_rep)
    sens = om.exclusion_sensitivity(wide, cust, targets, settings, excl, peer_data)
    items = om.line_items(wide)
    excluded = (items[items["expense_type"].isin(excl)]
                .pivot_table(index="report_year", columns="expense_type", values="musd", aggfunc="sum")
                .reset_index())

    # --- Capital shift: did O&M savings move to the balance sheet? -------
    ev_cust = cust[cust["company"] == "evergy_total"].set_index("report_year")["customers"]
    cap_table, cap_summary = capital.analyze(
        capital.additions(d["plant"]), ev_cust,
        capital.additions(peer_plant) if peer_plant is not None else None, peer_cust, settings)
    cap_summary["has_peers"] = peer_plant is not None

    # --- Customer bills: did customers see the benefit? -------------------
    bill_table, bill_summary = bills.analyze(d["revenue"], d["om"], peer_rev_kept, peer_om_kept, settings)

    # --- Data quality -----------------------------------------------------
    dq = quality.run_all(wide, fa.plant_wide(d["plant"]), d["om"], fa.plant_long(d["plant"]),
                         [y for y in years], settings, items, report.leaf_lines(items))

    # Years after last_year: run the same checks and publish why they were left out
    late_dq = pd.DataFrame()
    if len(late["om"]):
        late_years = sorted(late["om"]["report_year"].unique().tolist())
        late_dq = quality.run_all(om.om_wide(late_ctx["om"]), fa.plant_wide(late_ctx["plant"]),
                                  late_ctx["om"], fa.plant_long(late_ctx["plant"]), late_years, settings)
        late_dq = late_dq[late_dq["report_year"] > last].reset_index(drop=True)

    # --- Write ------------------------------------------------------------
    o = paths.output_dir
    fom.to_csv(o / "nfom_by_function.csv", index=False)
    fom_rep.to_csv(o / "nfom_by_function_reported.csv", index=False)
    items.to_csv(o / "om_line_items.csv", index=False)
    excluded.to_csv(o / "adjusted_exclusions_by_year.csv", index=False)
    cust.to_csv(o / "customers.csv", index=False)
    by_year.to_csv(o / "synergy_by_year.csv", index=False)
    by_year_rep.to_csv(o / "synergy_by_year_reported.csv", index=False)
    by_fn.to_csv(o / "synergy_by_function.csv", index=False)
    by_fn_rep.to_csv(o / "synergy_by_function_reported.csv", index=False)
    by_parent.to_csv(o / "synergy_by_legacy_parent.csv", index=False)
    cap_table.to_csv(o / "capital_shift.csv", index=False)
    bill_table.to_csv(o / "customer_bills.csv", index=False)
    for stale in ("depreciation_rates.csv", "harmonization_gaps.csv", "plant_mix.csv", "plant_by_function.csv"):
        (o / stale).unlink(missing_ok=True)
    dq.to_csv(o / "data_quality_log.csv", index=False)
    sens.to_csv(o / "exclusion_sensitivity.csv", index=False)
    if peer_out:
        peer_out["index"].to_csv(o / "peer_index.csv", index=False)
        peer_out["panel"].to_csv(o / "peer_panel.csv", index=False)
        peer_out["placebo"].to_csv(o / "peer_placebo.csv", index=False)
    late_dq.to_csv(o / "data_quality_excluded_years.csv", index=False)

    ids_file = paths.interim / "utility_identification.csv"
    meta = {
        "synthetic": synthetic,
        "generated": date.today().isoformat(),
        "pudl_release": settings["pudl"]["release"],
        "years": [int(y) for y in years],
        "cumulative": cumulative,
        "cumulative_reported": cumulative_rep,
        "adjusted_exclusions": excl,
        "excluded_years": sorted(int(y) for y in late["om"]["report_year"].unique()),
        "excluded_years_issue_count": int(len(late_dq)),
        "peers": None if not peer_out else {
            "count": int(peer_out["panel"]["company"].nunique()),
            "trend_check": peer_out["trend"],
            "evergy_placebo_rank": int(peer_out["placebo"].loc[peer_out["placebo"]["is_evergy"], "rank"].iloc[0])
            if peer_out["placebo"]["implied_pct_of_baseline"].notna().any() else None,
            "placebo_n": int(peer_out["placebo"]["implied_pct_of_baseline"].notna().sum()),
        },
        "capital": cap_summary,
        "bills": bill_summary,
        "data_quality_counts": dq["severity"].value_counts().to_dict(),
        "utilities": pd.read_csv(ids_file).to_dict("records") if ids_file.exists() else [],
    }
    (o / "summary.json").write_text(json.dumps(meta, indent=2, default=str))

    charts.render_all(o, by_year, by_fn, settings, synthetic, peer_out, cap_table, bill_table)
    report.write_findings(o, meta, by_year, by_fn, by_parent, dq, targets, settings, items,
                          sens, late_dq, peer_out, cap_table, bill_table)
    print(f"Wrote outputs to {o}")
    return meta
