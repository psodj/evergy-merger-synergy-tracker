"""Plant-in-service helpers used by the data-quality checks.

(The earlier depreciation-rate comparison was removed: composite depreciation
ratios couldn't separate real differences in approved rates from asset mix and
age, and showed no clear post-merger trend. Plant additions now feed the
capital-shift test in capital.py.)
"""

from __future__ import annotations

import pandas as pd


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
