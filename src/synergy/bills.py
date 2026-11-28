"""Customer bills: did customers see the benefit?

The merger came with bill credits and a five-year base-rate freeze, and savings were
supposed to reach customers through future rates. This module compares Evergy with
the same 10 peers on two measures, each indexed to the utility's own 2016-17 average:

  * Non-fuel revenue per customer (primary): total electric operating revenue minus
    fuel, purchased power, emission allowances and fuel-recovery entries (account 557),
    per retail customer. Fuel is passed through to customers at cost and swings with gas
    prices, so removing it isolates the part of the bill that covers everything else:
    O&M, depreciation, return and taxes. That's where merger savings would show up.
  * Retail revenue per kWh (secondary): the all-in price, including fuel.

Credibility checks, as in the cost comparison: pre-merger fit with the peer median, and
a placebo test treating each peer as if it had merged.

Read with care: total revenue includes wholesale sales and transmission revenue, and
the peers' rates also reflect their own investment programs (e.g. new wind farms)
and rate cases. Evergy's flat rates partly reflect the merger commitments themselves
(bill credits, rate freeze), which is part of what this measures.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

FUEL_LINES = ["fuel_steam_power_generation", "nuclear_fuel_expense", "fuel", "purchased_power",
              "allowances", "other_expenses_other_power_supply_expenses"]


def _electric(df):
    if "utility_type" in df and df["utility_type"].notna().any():
        df = df[df["utility_type"].isna() | (df["utility_type"] == "electric")]
    return df


def panel(rev: pd.DataFrame, om_: pd.DataFrame) -> pd.DataFrame:
    """Per (company, report_year): revenue, fuel, retail revenue/MWh/customers and both measures."""
    r = _electric(rev).groupby(["company", "report_year", "revenue_type"])[
        ["dollar_value", "sales_mwh", "avg_customers_per_month"]].sum(min_count=1)
    total = r.xs("electric_operating_revenues", level="revenue_type")["dollar_value"]
    retail = r.xs("sales_to_ultimate_consumers", level="revenue_type")
    o = _electric(om_)
    fuel = o[o["expense_type"].isin(FUEL_LINES)].groupby(["company", "report_year"])["dollar_value"].sum()
    df = pd.DataFrame({"revenue": total, "fuel": fuel, "retail_revenue": retail["dollar_value"],
                       "retail_mwh": retail["sales_mwh"], "customers": retail["avg_customers_per_month"]})
    df["fuel"] = df["fuel"].fillna(0)
    df["nonfuel_per_customer"] = (df["revenue"] - df["fuel"]) / df["customers"]
    df["cents_per_kwh"] = df["retail_revenue"] / df["retail_mwh"] / 10
    return df


def _index(s: pd.Series, base) -> pd.Series:
    return s / s.reindex([y for y in base if y in s.index]).mean()


def _median_index(tab: pd.DataFrame, base, mn) -> pd.Series:
    idx = tab / tab.loc[[y for y in base if y in tab.index]].mean()
    return idx.median(axis=1).where(idx.notna().sum(axis=1) >= mn)


def analyze(ev_rev, ev_om, peer_rev, peer_om, settings) -> tuple[pd.DataFrame, dict]:
    a = settings["analysis"]
    base, ty = a["baseline_years"], a["target_years"]
    mn = settings.get("peer_settings", {}).get("min_peers_per_year", 5)
    ev = panel(ev_rev, ev_om).groupby("report_year")[["revenue", "fuel", "retail_revenue", "retail_mwh",
                                                       "customers"]].sum(min_count=1)
    ev["nonfuel_per_customer"] = (ev["revenue"] - ev["fuel"]) / ev["customers"]
    ev["cents_per_kwh"] = ev["retail_revenue"] / ev["retail_mwh"] / 10
    years = sorted(ev.index)
    has_peers = peer_rev is not None and peer_om is not None and len(peer_rev) > 0 and len(peer_om) > 0
    pp = panel(peer_rev, peer_om) if has_peers else None

    out = pd.DataFrame(index=pd.Index(years, name="report_year"))
    for m in ("nonfuel_per_customer", "cents_per_kwh"):
        out[f"evergy_{m}"] = ev[m]
        out[f"evergy_{m}_index"] = _index(ev[m], base)
        out[f"peer_{m}_index"] = (_median_index(pp[m].unstack("company"), base, mn).reindex(years)
                                  if has_peers else np.nan)
        out[f"peer_path_{m}"] = ev[m].reindex([y for y in base if y in ev.index]).mean() * out[f"peer_{m}_index"]
    out["evergy_customers"] = ev["customers"]
    out["evergy_retail_mwh"] = ev["retail_mwh"]
    out["nonfuel_gap_musd"] = ((out["peer_path_nonfuel_per_customer"] - out["evergy_nonfuel_per_customer"])
                               * out["evergy_customers"] / 1e6)
    out["retail_gap_musd"] = ((out["peer_path_cents_per_kwh"] - out["evergy_cents_per_kwh"]) * 10
                              * out["evergy_retail_mwh"] / 1e6)
    out = out.reset_index()

    w = out[out["report_year"].isin(ty)]
    shock = [y for y in settings.get("bills", {}).get("fuel_shock_years", []) if y in ty]
    summary = {
        "has_peers": bool(has_peers),
        "nonfuel_gap_target_years_musd": float(w["nonfuel_gap_musd"].sum(min_count=len(ty))),
        "nonfuel_gap_through_latest_musd": float(out.loc[out["report_year"] >= min(ty), "nonfuel_gap_musd"].sum()),
        "retail_gap_target_years_musd": float(w["retail_gap_musd"].sum(min_count=len(ty))),
        "retail_gap_fuel_shock_years_musd": float(w.loc[w["report_year"].isin(shock), "retail_gap_musd"].sum()),
        "fuel_shock_years": shock,
        "evergy_cents_baseline": float(out.loc[out["report_year"].isin(base), "evergy_cents_per_kwh"].mean()),
        "evergy_cents_final_target_year": float(w.loc[w["report_year"] == max(ty), "evergy_cents_per_kwh"].sum()),
        "latest_year": int(out["report_year"].iloc[-1]),
    }
    for m in ("nonfuel_per_customer", "cents_per_kwh"):
        for label, yr in (("final_target_year", max(ty)), ("latest", out["report_year"].iloc[-1])):
            row = out[out["report_year"] == yr]
            summary[f"{m}_evergy_index_{label}"] = float(row[f"evergy_{m}_index"].iloc[0])
            summary[f"{m}_peer_index_{label}"] = float(row[f"peer_{m}_index"].iloc[0])

    if has_peers:
        pre = out[out["report_year"] <= max(base)].dropna(subset=["peer_nonfuel_per_customer_index"])
        gap = (pre["evergy_nonfuel_per_customer_index"] - pre["peer_nonfuel_per_customer_index"]) * 100
        summary["pre_fit_mean_abs_gap_pts"] = float(gap.abs().mean())
        summary["pre_fit_max_abs_gap_pts"] = float(gap.abs().max())
        summary["pre_fit_years"] = f"{int(pre['report_year'].min())}-{int(pre['report_year'].max())}"
        tab = pp["nonfuel_per_customer"].unstack("company")
        rows = []
        for co in tab.columns:
            own = _index(tab[co], base)
            others = _median_index(tab.drop(columns=co), base, max(3, mn - 1))
            rows.append({"company": co, "is_evergy": False,
                         "cum_gap_pts": float((others - own).reindex(ty).sum() * 100)})
        e = out.set_index("report_year")
        ev_gap = float((e["peer_nonfuel_per_customer_index"] - e["evergy_nonfuel_per_customer_index"])
                       .reindex(ty).sum() * 100)
        rows.append({"company": "evergy_total", "is_evergy": True, "cum_gap_pts": ev_gap})
        pl = pd.DataFrame(rows).sort_values("cum_gap_pts", ascending=False).reset_index(drop=True)
        pl["rank"] = pl["cum_gap_pts"].rank(ascending=False, method="min")
        summary["placebo"] = pl.to_dict("records")
        summary["placebo_rank"] = int(pl.loc[pl["is_evergy"], "rank"].iloc[0])
        summary["placebo_n"] = int(len(pl))
        summary["placebo_next_best_pts"] = float(pl.loc[~pl["is_evergy"], "cum_gap_pts"].max())
    return out, summary
