"""Synergy tracking: did non-fuel O&M fall by what the merger promised?

Approach (top-down, from public data):
  1. Build non-fuel O&M (NFOM) by FERC function for each legacy utility.
  2. Set a pre-merger baseline (default: average of 2016-2017).
  3. Project a no-merger counterfactual up to four ways:
       cpi_flat         baseline grows with inflation only
       cpi_per_customer baseline cost per customer x actual customers x inflation
       pre_trend        linear trend of pre-merger NFOM, extended
       peer_index       baseline cost per customer x the median cost-per-customer trend of
                        peer utilities that didn't merge x actual customers (see peers.py)
  4. Implied savings = counterfactual - actual. Compare to the public
     NFOM savings targets by year; variance = implied - target.

Several methods give a range, not false precision. A top-down estimate can't
isolate the merger from plant retirements, weather or storms; see the
README's limitations section and the confounders in config/targets.yaml.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import cpi_index

# FERC Form 1 schedule 320 line items (PUDL expense_type values)
FUNCTION_LINES = {
    "production_nonfuel": "power_production_expenses",
    "transmission": "transmission_expenses",
    "regional_market": "regional_market_expenses",
    "distribution": "distribution_expenses",
    "customer_accounts": "customer_account_expenses",
    "customer_service": "customer_service_and_information_expenses",
    "sales": "sales_expenses",
    "admin_general": "administrative_and_general_expenses",
}
# Removed from production to get *non-fuel* O&M (accounts 501, 518, 547, 555, 509)
FUEL_AND_PURCHASED_POWER = [
    "fuel_steam_power_generation",
    "nuclear_fuel_expense",
    "fuel",
    "purchased_power",
    "allowances",
]
FUNCTION_LABELS = {
    "production_nonfuel": "Production (non-fuel)",
    "transmission": "Transmission",
    "regional_market": "Regional market",
    "distribution": "Distribution",
    "customer_accounts": "Customer accounts",
    "customer_service": "Customer service & info",
    "sales": "Sales",
    "admin_general": "Administrative & general",
}
ULTIMATE_CUSTOMER_LINES = [
    "residential_sales", "small_or_commercial", "large_or_industrial",
    "public_street_and_highway_lighting", "other_sales_to_public_authorities",
    "sales_to_railroads_and_railways", "interdepartmental_sales",
]
METHODS = ["cpi_flat", "cpi_per_customer", "pre_trend", "peer_index"]
ACCOUNT_LABELS = {
    "transmission_of_electricity_by_others": "565 Transmission of electricity by others",
    "miscellaneous_transmission_expenses": "566 Miscellaneous transmission expenses",
    "scheduling_system_control_and_dispatch_services": "561.4 Scheduling, system control & dispatch",
    "reliability_planning_and_standards_development_services": "561.8 Reliability planning & standards",
    "regional_market_expenses": "575 Regional market expenses",
    "other_expenses_other_power_supply_expenses": "557 Other power supply expenses",
    "customer_assistance_expenses": "908 Customer assistance",
    "employee_pensions_and_benefits": "926 Employee pensions & benefits",
}


def om_wide(om: pd.DataFrame) -> pd.DataFrame:
    """Long schedule-320 rows -> one row per (company, year), one column per line."""
    df = om
    if "utility_type" in df and df["utility_type"].notna().any():
        df = df[df["utility_type"].isna() | (df["utility_type"] == "electric")]
    return df.pivot_table(index=["company", "report_year"], columns="expense_type",
                          values="dollar_value", aggfunc="sum")


def line_items(wide: pd.DataFrame) -> pd.DataFrame:
    """Every schedule-320 line, $ millions, long format: the drill-down behind each function."""
    long = (wide / 1e6).reset_index().melt(["company", "report_year"], var_name="expense_type",
                                            value_name="musd")
    return long.dropna(subset=["musd"])


def function_om(wide: pd.DataFrame, exclusions: dict | None = None) -> pd.DataFrame:
    """NFOM by function, $ millions, long format incl. an 'evergy_total' company.

    exclusions: {expense_type: function}. Each listed line is subtracted from
    its function (the "adjusted" view). None = NFOM as reported.
    """
    out = pd.DataFrame(index=wide.index)
    for fn, line in FUNCTION_LINES.items():
        out[fn] = wide[line] if line in wide else 0.0
    fuel = [c for c in FUEL_AND_PURCHASED_POWER if c in wide]
    out["production_nonfuel"] = out["production_nonfuel"] - wide[fuel].fillna(0).sum(axis=1)
    for line, fn in (exclusions or {}).items():
        if line in wide:
            out[fn] = out[fn] - wide[line].fillna(0)
    out = out.fillna(0) / 1e6
    long = out.reset_index().melt(["company", "report_year"], var_name="function", value_name="musd")
    total = long.groupby(["report_year", "function"], as_index=False)["musd"].sum()
    total["company"] = "evergy_total"
    return pd.concat([long, total], ignore_index=True)


def customers(revenue: pd.DataFrame) -> pd.DataFrame:
    """Average retail customers per month by company and year."""
    r = revenue.dropna(subset=["avg_customers_per_month"])
    direct = r[r["revenue_type"] == "sales_to_ultimate_consumers"]
    parts = (r[r["revenue_type"].isin(ULTIMATE_CUSTOMER_LINES)]
             .groupby(["company", "report_year"])["avg_customers_per_month"].sum())
    direct = direct.groupby(["company", "report_year"])["avg_customers_per_month"].sum()
    cust = direct.where(direct > 0).combine_first(parts).rename("customers").reset_index()
    total = cust.groupby("report_year", as_index=False)["customers"].sum()
    total["company"] = "evergy_total"
    return pd.concat([cust, total], ignore_index=True)


def counterfactuals(nfom: pd.Series, cust: pd.Series, settings: dict,
                    peer_idx: pd.Series | None = None) -> pd.DataFrame:
    """nfom, cust: Series indexed by report_year for one entity.
    peer_idx: median peer cost-per-customer index (1.0 = 2016-17 average), or None."""
    a = settings["analysis"]
    base_years = a["baseline_years"]
    ref = max(base_years)
    years = sorted(nfom.index)
    cpi = cpi_index(settings, years)
    infl = pd.Series({y: cpi[y] / cpi[ref] for y in years})

    real = pd.Series({y: nfom[y] * cpi[ref] / cpi[y] for y in base_years if y in nfom})
    base_real = real.mean()

    cf = pd.DataFrame(index=pd.Index(years, name="report_year"))
    cf["cpi_flat"] = base_real * infl

    if cust is not None and all(y in cust and cust[y] > 0 for y in base_years):
        per_cust = np.mean([nfom[y] * cpi[ref] / cpi[y] / cust[y] for y in base_years])
        cf["cpi_per_customer"] = [per_cust * cust.get(y, np.nan) * infl[y] for y in years]
    else:
        cf["cpi_per_customer"] = np.nan

    pre = nfom[[y for y in years if y <= ref]].dropna()
    if len(pre) >= 3:
        slope, intercept = np.polyfit(pre.index.astype(float), pre.values, 1)
        cf["pre_trend"] = [intercept + slope * y for y in years]
    else:
        cf["pre_trend"] = np.nan

    if (peer_idx is not None and cust is not None
            and all(y in cust and cust[y] > 0 and y in nfom for y in base_years)):
        pc_base = np.mean([nfom[y] / cust[y] for y in base_years])
        cf["peer_index"] = [pc_base * peer_idx.get(y, np.nan) * cust.get(y, np.nan) for y in years]
    else:
        cf["peer_index"] = np.nan
    return cf


def synergy_by_year(fom: pd.DataFrame, cust: pd.DataFrame, targets: dict, settings: dict,
                    peer_idx: pd.Series | None = None) -> pd.DataFrame:
    tot = fom[fom["company"] == "evergy_total"].groupby("report_year")["musd"].sum()
    c = cust[cust["company"] == "evergy_total"].set_index("report_year")["customers"]
    cf = counterfactuals(tot, c, settings, peer_idx)
    out = cf.copy()
    out.insert(0, "actual_nfom", tot)
    out.insert(1, "customers", c.reindex(out.index))
    for m in METHODS:
        out[f"implied_{m}"] = out[m] - out["actual_nfom"]
    t = {int(k): float(v) for k, v in targets["gross_efficiencies"]["by_type"]["nfom"].items()}
    out["target_nfom"] = pd.Series(t)
    implied = out[[f"implied_{m}" for m in METHODS]]
    out["implied_low"] = implied.min(axis=1)
    out["implied_mid"] = implied.median(axis=1)
    out["implied_high"] = implied.max(axis=1)
    out["variance_mid_vs_target"] = out["implied_mid"] - out["target_nfom"]
    out["nfom_per_customer_usd"] = out["actual_nfom"] * 1e6 / out["customers"]
    return out.reset_index()


def synergy_by_function(fom: pd.DataFrame, settings: dict) -> pd.DataFrame:
    """Implied savings by FERC function (CPI-flat counterfactual)."""
    rows = []
    tot = fom[fom["company"] == "evergy_total"]
    for fn, g in tot.groupby("function"):
        s = g.set_index("report_year")["musd"].sort_index()
        cf = counterfactuals(s, None, settings)["cpi_flat"]
        for y in s.index:
            rows.append({"report_year": y, "function": fn, "label": FUNCTION_LABELS[fn],
                         "actual": s[y], "counterfactual": cf[y], "implied_savings": cf[y] - s[y]})
    return pd.DataFrame(rows)


def synergy_by_parent(fom: pd.DataFrame, cust: pd.DataFrame, companies: dict, settings: dict,
                      peer_idx: pd.Series | None = None) -> pd.DataFrame:
    """Implied savings split between the Westar side and the Great Plains side."""
    parent = {k: v["legacy_parent"] for k, v in companies.items()}
    f = fom[fom["company"] != "evergy_total"].assign(parent=lambda d: d["company"].map(parent))
    c = cust[cust["company"] != "evergy_total"].assign(parent=lambda d: d["company"].map(parent))
    rows = []
    for p, g in f.groupby("parent"):
        s = g.groupby("report_year")["musd"].sum()
        cc = c[c["parent"] == p].groupby("report_year")["customers"].sum()
        cf = counterfactuals(s, cc, settings, peer_idx)
        for y in s.index:
            rows.append({"report_year": y, "legacy_parent": p, "actual_nfom": s[y],
                         "customers": cc.get(y, np.nan),
                         **{f"implied_{m}": cf.loc[y, m] - s[y] for m in METHODS}})
    return pd.DataFrame(rows)


def cumulative_summary(by_year: pd.DataFrame, targets: dict, settings: dict,
                       by_fn: pd.DataFrame | None = None) -> dict:
    ty = settings["analysis"]["target_years"]
    w = by_year[by_year["report_year"].isin(ty)]
    complete = set(ty).issubset(set(w["report_year"]))
    ex_prod = None
    if by_fn is not None:
        f = by_fn[by_fn["report_year"].isin(ty) & (by_fn["function"] != "production_nonfuel")]
        ex_prod = float(f["implied_savings"].sum())
    return {
        "implied_cpi_flat_ex_production_total": ex_prod,
        "target_years": f"{min(ty)}-{max(ty)}",
        "years_available": sorted(int(y) for y in w["report_year"]),
        "complete": complete,
        "target_nfom_total": float(w["target_nfom"].sum()),
        "implied_low_total": float(w["implied_low"].sum()),
        "implied_mid_total": float(w["implied_mid"].sum()),
        "implied_high_total": float(w["implied_high"].sum()),
        "final_year": int(max(ty)),
        "final_year_target": float(w.loc[w["report_year"] == max(ty), "target_nfom"].sum()),
        "final_year_implied_mid": float(w.loc[w["report_year"] == max(ty), "implied_mid"].sum()),
    }


def exclusion_sensitivity(wide, cust, targets, settings, exclusions: dict, peer_data=None) -> pd.DataFrame:
    """Cumulative implied savings over the target window under alternative exclusion sets.

    Answers: how much does the headline depend on each excluded account?
    """
    ty = settings["analysis"]["target_years"]

    def run(excl):
        pidx = None
        if peer_data is not None:
            from .peers import peer_index  # local import avoids a cycle
            pidx = peer_index(peer_data[0], peer_data[1], excl, settings)
        by = synergy_by_year(function_om(wide, excl), cust, targets, settings, pidx)
        w = by[by["report_year"].isin(ty)]
        return {"implied_low": w["implied_low"].sum(), "implied_mid": w["implied_mid"].sum(),
                "implied_high": w["implied_high"].sum(),
                "first_year_mid": w.loc[w["report_year"] == min(ty), "implied_mid"].sum()}

    scenarios = [("All exclusions (headline)", exclusions), ("No exclusions (as reported)", {})]
    for acct in exclusions:
        scenarios.append((f"Put back {ACCOUNT_LABELS.get(acct, acct)}",
                          {k: v for k, v in exclusions.items() if k != acct}))
    pair = ["transmission_of_electricity_by_others", "miscellaneous_transmission_expenses"]
    if all(a in exclusions for a in pair):
        scenarios.append(("Put back 565 + 566 together (reclassification nets out)",
                          {k: v for k, v in exclusions.items() if k not in pair}))
    target = sum(float(v) for k, v in targets["gross_efficiencies"]["by_type"]["nfom"].items()
                 if int(k) in ty)
    rows = [{"scenario": name, **run(excl)} for name, excl in scenarios]
    out = pd.DataFrame(rows)
    out["target"] = target
    out["mid_beats_target"] = out["implied_mid"] > target
    out["low_beats_target"] = out["implied_low"] > target
    return out
