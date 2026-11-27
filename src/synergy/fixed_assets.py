"""Fixed-asset harmonization: how different were the legacy books?

When two utilities combine, one of the slowest integration workstreams is
aligning the fixed-asset records: capitalization policies, asset classes and
depreciation rates. Rates are set by each state commission, so they don't
converge on their own. This module measures the gap from public data:

  * plant in service by FERC function, per legacy utility
  * implied composite depreciation rate per function
      = depreciation & amortization expense (sched. 336)
        / average of beginning and ending plant balance (sched. 204)
  * the spread in those rates across utilities, flagged where it exceeds a
    threshold: each flag is a harmonization item an IMO would track.
"""

from __future__ import annotations

import pandas as pd

PLANT_FUNCTIONS = {
    "intangible_plant": "intangible",
    "steam_production_plant": "steam_production",
    "nuclear_production_plant": "nuclear_production",
    "hydraulic_production_plant": "hydraulic_production",
    "other_production_plant": "other_production",
    "transmission_plant": "transmission",
    "distribution_plant": "distribution",
    "general_plant": "general",
    "electric_plant_in_service": "total",
}
DEPR_FUNCTION_MAP = {
    "intangible": "intangible",
    "steam_production": "steam_production",
    "nuclear_production": "nuclear_production",
    "hydraulic_production_conventional": "hydraulic_production",
    "hydraulic_production_pumped_storage": "hydraulic_production",
    "other_production": "other_production",
    "transmission": "transmission",
    "distribution": "distribution",
    "general": "general",
    "total": "total",
}
DEPR_TOTAL_LABEL = "depreciation_amortization_total"


def _electric_in_service(df: pd.DataFrame) -> pd.DataFrame:
    if "utility_type" in df and df["utility_type"].notna().any():
        df = df[df["utility_type"].isna() | (df["utility_type"] == "electric")]
    if "plant_status" in df and df["plant_status"].notna().any():
        df = df[df["plant_status"].isna() | (df["plant_status"] == "in_service")]
    return df


def plant_long(plant: pd.DataFrame) -> pd.DataFrame:
    return _electric_in_service(plant)


def plant_wide(plant: pd.DataFrame) -> pd.DataFrame:
    return _electric_in_service(plant).pivot_table(
        index=["company", "report_year"], columns="ferc_account_label",
        values="ending_balance", aggfunc="sum")


def plant_by_function(plant: pd.DataFrame) -> pd.DataFrame:
    df = _electric_in_service(plant)
    df = df[df["ferc_account_label"].isin(PLANT_FUNCTIONS)]
    df = df.assign(function=df["ferc_account_label"].map(PLANT_FUNCTIONS))
    g = df.groupby(["company", "report_year", "function"], as_index=False)[
        ["starting_balance", "ending_balance"]].sum(min_count=1)
    g["ending_musd"] = g["ending_balance"] / 1e6
    g["average_musd"] = g[["starting_balance", "ending_balance"]].mean(axis=1) / 1e6
    return g.drop(columns=["starting_balance", "ending_balance"])


def depreciation_by_function(depr: pd.DataFrame) -> pd.DataFrame:
    df = depr.copy()
    if "utility_type" in df and df["utility_type"].notna().any():
        df = df[df["utility_type"].isna() | (df["utility_type"] == "electric")]
    df["ferc_account_label"] = df["ferc_account_label"].str.replace("_dollar_value", "", regex=False)
    df = df[df["ferc_account_label"] == DEPR_TOTAL_LABEL]
    df = df.assign(function=df["plant_function"].map(DEPR_FUNCTION_MAP)).dropna(subset=["function"])
    g = df.groupby(["company", "report_year", "function"], as_index=False)["dollar_value"].sum(min_count=1)
    g["depr_musd"] = g["dollar_value"] / 1e6
    return g.drop(columns="dollar_value")


def depreciation_rates(plant_fn: pd.DataFrame, depr_fn: pd.DataFrame) -> pd.DataFrame:
    m = plant_fn.merge(depr_fn, on=["company", "report_year", "function"], how="inner")
    m["implied_rate"] = m["depr_musd"] / m["average_musd"].where(m["average_musd"] > 1)
    return m


def harmonization_gaps(rates: pd.DataFrame, years: list[int], threshold: float) -> pd.DataFrame:
    rows = []
    for y in years:
        r = rates[(rates["report_year"] == y) & rates["implied_rate"].notna()]
        for fn, g in r.groupby("function"):
            if len(g) < 2:
                continue
            spread = g["implied_rate"].max() - g["implied_rate"].min()
            rows.append({
                "report_year": y, "function": fn,
                "lowest": g.loc[g["implied_rate"].idxmin(), "company"],
                "lowest_rate": g["implied_rate"].min(),
                "highest": g.loc[g["implied_rate"].idxmax(), "company"],
                "highest_rate": g["implied_rate"].max(),
                "spread_bps": spread * 1e4,
                "plant_musd": g["average_musd"].sum(),
                "flag": spread > threshold,
            })
    return pd.DataFrame(rows).sort_values(["report_year", "spread_bps"], ascending=[True, False])


def plant_mix(plant_fn: pd.DataFrame) -> pd.DataFrame:
    """Share of each company's electric plant by function."""
    p = plant_fn[plant_fn["function"] != "total"]
    tot = p.groupby(["company", "report_year"])["ending_musd"].transform("sum")
    return p.assign(share=p["ending_musd"] / tot)
