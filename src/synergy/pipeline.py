"""Run the full analysis on data/interim/ and write everything to outputs/."""

from __future__ import annotations

import json
from datetime import date

import pandas as pd

from . import charts, fixed_assets as fa, om, quality, report
from .config import Paths, load_settings, load_targets


def load_interim(paths: Paths) -> dict[str, pd.DataFrame]:
    out = {}
    for key in ("om", "revenue", "plant", "depreciation"):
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
    by_year_rep = om.synergy_by_year(fom_rep, cust, targets, settings)
    by_fn_rep = om.synergy_by_function(fom_rep, settings)
    by_year = om.synergy_by_year(fom, cust, targets, settings)
    by_fn = om.synergy_by_function(fom, settings)
    by_parent = om.synergy_by_parent(fom, cust, settings["utilities"], settings)
    cumulative = om.cumulative_summary(by_year, targets, settings, by_fn)
    cumulative_rep = om.cumulative_summary(by_year_rep, targets, settings, by_fn_rep)
    sens = om.exclusion_sensitivity(wide, cust, targets, settings, excl)
    items = om.line_items(wide)
    excluded = (items[items["expense_type"].isin(excl)]
                .pivot_table(index="report_year", columns="expense_type", values="musd", aggfunc="sum")
                .reset_index())

    # --- Fixed-asset harmonization --------------------------------------
    plant_fn = fa.plant_by_function(d["plant"])
    depr_fn = fa.depreciation_by_function(d["depreciation"])
    rates = fa.depreciation_rates(plant_fn, depr_fn)
    compare_years = [y for y in [max(a["baseline_years"]), max(years)] if y in years]
    gaps = fa.harmonization_gaps(rates, sorted(set(compare_years)), a["depreciation_rate_spread_flag"])
    mix = fa.plant_mix(plant_fn)
    short = {k: v["short"] for k, v in settings["utilities"].items()}
    for col in ("lowest", "highest"):
        if col in gaps:
            gaps[col] = gaps[col].map(short).fillna(gaps[col])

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
    plant_fn.to_csv(o / "plant_by_function.csv", index=False)
    rates.to_csv(o / "depreciation_rates.csv", index=False)
    gaps.to_csv(o / "harmonization_gaps.csv", index=False)
    mix.to_csv(o / "plant_mix.csv", index=False)
    dq.to_csv(o / "data_quality_log.csv", index=False)
    sens.to_csv(o / "exclusion_sensitivity.csv", index=False)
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
        "data_quality_counts": dq["severity"].value_counts().to_dict(),
        "utilities": pd.read_csv(ids_file).to_dict("records") if ids_file.exists() else [],
    }
    (o / "summary.json").write_text(json.dumps(meta, indent=2, default=str))

    charts.render_all(o, by_year, by_fn, rates, settings, synthetic)
    report.write_findings(o, meta, by_year, by_fn, by_parent, gaps, dq, targets, settings, items,
                          sens, late_dq)
    print(f"Wrote outputs to {o}")
    return meta
