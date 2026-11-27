"""Find the four legacy Evergy operating utilities in FERC Form 1.

FERC respondent IDs are stable across renames, so a utility is matched by
name in *any* year and then followed by ID through every year. That is what
lets 'Westar Energy (KPL)' in 2016 and 'Evergy Kansas Central, Inc.' in 2022
line up as one company.
"""

from __future__ import annotations

import pandas as pd


def identify_utilities(df: pd.DataFrame, utilities: dict) -> pd.DataFrame:
    names = (
        df[["report_year", "utility_id_ferc1", "utility_name_ferc1"]]
        .dropna(subset=["utility_name_ferc1"])
        .drop_duplicates()
    )
    matched = []
    for company, spec in utilities.items():
        hit = names["utility_name_ferc1"].str.contains(spec["pattern"], case=False, regex=True)
        for uid in names.loc[hit, "utility_id_ferc1"].unique():
            matched.append({"utility_id_ferc1": uid, "company": company,
                            "legacy_parent": spec.get("legacy_parent", spec.get("holding", "")),
                            "label": spec["label"]})
    if not matched:
        raise ValueError("No utilities matched. Check the name patterns in config/settings.yaml.")
    ids = pd.DataFrame(matched)

    dupes = ids[ids.duplicated("utility_id_ferc1", keep=False)]
    if not dupes.empty:
        raise ValueError(f"A FERC respondent matched more than one company:\n{dupes}")

    out = names.merge(ids, on="utility_id_ferc1")
    summary = (
        out.groupby(["company", "label", "legacy_parent", "utility_id_ferc1", "utility_name_ferc1"])
        ["report_year"].agg(first_year="min", last_year="max").reset_index()
        .sort_values(["company", "first_year"])
    )
    return summary
