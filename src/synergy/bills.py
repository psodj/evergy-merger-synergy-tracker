"""Customer bills: did customers see the benefit?

The merger came with bill credits and a five-year base-rate freeze, and the savings
were supposed to flow to customers through future rates. This module compares
Evergy's retail revenue per kWh and per customer (FERC schedule 300, sales to
ultimate consumers) with the same 10 peers, each indexed to its own 2016-17 average.

Read with care: retail revenue includes fuel and purchased-power costs, which
swing with gas prices (e.g. Winter Storm Uri in 2021, the 2022 gas spike). The
peers face the same regional fuel markets, which helps, but fuel mix differs by
utility. Revenue also reflects rate design, weather and sales mix, so this is a
directional check, not a measure of merger savings.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def retail(rev: pd.DataFrame) -> pd.DataFrame:
    """Retail revenue, MWh and customers by (company, report_year)."""
    r = rev[rev["revenue_type"] == "sales_to_ultimate_consumers"]
    if "utility_type" in r and r["utility_type"].notna().any():
        r = r[r["utility_type"].isna() | (r["utility_type"] == "electric")]
    g = r.groupby(["company", "report_year"])[["dollar_value", "sales_mwh", "avg_customers_per_month"]].sum(min_count=1)
    g.columns = ["revenue", "mwh", "customers"]
    return g


def _metrics(g: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame(index=g.index)
    out["cents_per_kwh"] = g["revenue"] / g["mwh"] / 10
    out["revenue_per_customer"] = g["revenue"] / g["customers"]
    return out


def analyze(ev_rev, peer_rev, settings) -> tuple[pd.DataFrame, dict]:
    base = settings["analysis"]["baseline_years"]
    ty = settings["analysis"]["target_years"]
    mn = settings.get("peer_settings", {}).get("min_peers_per_year", 5)

    ev = retail(ev_rev).groupby("report_year").sum(min_count=1)
    evm = _metrics(ev)
    years = sorted(ev.index)

    peer_med = {m: pd.Series(np.nan, index=years) for m in evm.columns}
    if peer_rev is not None and len(peer_rev):
        pm = _metrics(retail(peer_rev))
        for m in evm.columns:
            tab = pm[m].unstack("company")
            idx = tab / tab.loc[[y for y in base if y in tab.index]].mean()
            ok = idx.notna().sum(axis=1) >= mn
            peer_med[m] = idx.median(axis=1).where(ok).reindex(years)

    rows = []
    for y in years:
        row = {"report_year": y, "evergy_revenue_musd": ev.loc[y, "revenue"] / 1e6,
               "evergy_mwh": ev.loc[y, "mwh"], "evergy_customers": ev.loc[y, "customers"]}
        for m in evm.columns:
            b = evm.loc[[yy for yy in base if yy in evm.index], m].mean()
            row[f"evergy_{m}"] = evm.loc[y, m]
            row[f"evergy_{m}_index"] = evm.loc[y, m] / b
            row[f"peer_{m}_index"] = peer_med[m].get(y)
            row[f"peer_path_{m}"] = b * peer_med[m].get(y)
        # what Evergy's retail customers would have paid on the peer price path
        row["peer_path_revenue_musd"] = row["peer_path_cents_per_kwh"] * 10 * row["evergy_mwh"] / 1e6
        row["customer_difference_musd"] = row["peer_path_revenue_musd"] - row["evergy_revenue_musd"]
        rows.append(row)
    out = pd.DataFrame(rows)
    w = out[out["report_year"].isin(ty)]
    late = out[out["report_year"] > max(ty)]
    summary = {
        "cumulative_customer_difference_musd": float(w["customer_difference_musd"].sum(min_count=len(ty))),
        "evergy_cents_baseline": float(out.loc[out["report_year"].isin(base), "evergy_cents_per_kwh"].mean()),
        "evergy_cents_final_target_year": float(w.loc[w["report_year"] == max(ty), "evergy_cents_per_kwh"].sum()),
        "evergy_index_final_target_year": float(w.loc[w["report_year"] == max(ty), "evergy_cents_per_kwh_index"].sum()),
        "peer_index_final_target_year": float(w.loc[w["report_year"] == max(ty), "peer_cents_per_kwh_index"].sum()),
        "evergy_index_latest": float(out["evergy_cents_per_kwh_index"].iloc[-1]),
        "peer_index_latest": float(out["peer_cents_per_kwh_index"].iloc[-1]),
        "latest_year": int(out["report_year"].iloc[-1]),
        "post_years_customer_difference_musd": float(late["customer_difference_musd"].sum()) if len(late) else None,
    }
    shock = settings.get("bills", {}).get("fuel_shock_years", [])
    summary["fuel_shock_years"] = [y for y in shock if y in ty]
    summary["difference_in_fuel_shock_years_musd"] = float(w.loc[w["report_year"].isin(shock), "customer_difference_musd"].sum())
    summary["difference_other_target_years_musd"] = float(w.loc[~w["report_year"].isin(shock), "customer_difference_musd"].sum())
    return out, summary
