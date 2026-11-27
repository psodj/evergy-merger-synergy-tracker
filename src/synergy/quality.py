"""Data-integrity checks on the FERC Form 1 extracts.

FERC Form 1 gets little quality control at the source (PUDL's docs say as
much), so each check here writes a row to a log instead of silently fixing
the data. The log is an output in its own right: it shows where the numbers
can and can't be trusted.
"""

from __future__ import annotations

import pandas as pd

# reported total -> the lines that should add up to it
OM_RECONCILIATIONS = {
    "administrative_and_general_expenses": [
        "administrative_and_general_operation_expense",
        "maintenance_of_general_plant",
    ],
    "power_production_expenses": [
        "power_production_expenses_steam_power",
        "power_production_expenses_nuclear_power",
        "power_production_expenses_hydraulic_power",
        "power_production_expenses_other_power",
        "other_power_supply_expense",
    ],
}

PLANT_RECONCILIATIONS = {
    "production_plant": [
        "steam_production_plant",
        "nuclear_production_plant",
        "hydraulic_production_plant",
        "other_production_plant",
    ],
}

REQUIRED_OM_LINES = [
    "power_production_expenses",
    "transmission_expenses",
    "distribution_expenses",
    "customer_account_expenses",
    "customer_service_and_information_expenses",
    "administrative_and_general_expenses",
]


def _issue(severity, check, company, year, detail, value=None):
    return {"severity": severity, "check": check, "company": company,
            "report_year": int(year) if year is not None else None,
            "detail": detail, "value": value}


def check_duplicates(df: pd.DataFrame, key: list[str], table: str) -> list[dict]:
    d = df[df.duplicated(key, keep=False)]
    return [
        _issue("error", "duplicate_key", r.company, r.report_year,
               f"{table}: duplicate rows for {', '.join(str(getattr(r, k)) for k in key[2:])}")
        for r in d.drop_duplicates(key).itertuples()
    ]


def check_reconciliation(wide: pd.DataFrame, rules: dict, tol: float, table: str) -> list[dict]:
    """wide: index (company, report_year), columns = line items."""
    issues = []
    for total, parts in rules.items():
        if total not in wide:
            continue
        present = [p for p in parts if p in wide]
        if not present:
            continue
        calc = wide[present].fillna(0).sum(axis=1)
        rep = wide[total]
        gap = (rep - calc).abs() / rep.abs().where(rep.abs() > 0)
        for (company, year), g in gap.items():
            if pd.notna(g) and g > tol:
                r_, c_ = rep.loc[(company, year)], calc.loc[(company, year)]
                issues.append(_issue(
                    "warning", "reconciliation", company, year,
                    f"{table}: reported {total} ${r_ / 1e6:,.1f}M vs sum of parts ${c_ / 1e6:,.1f}M "
                    f"({g:.1%} gap; parts: {', '.join(present)})",
                    float(r_ - c_)))
    return issues


def check_missing(wide: pd.DataFrame, required: list[str], table: str) -> list[dict]:
    issues = []
    for (company, year), row in wide.iterrows():
        for col in required:
            if col not in wide or pd.isna(row.get(col)):
                issues.append(_issue("warning", "missing_line", company, year,
                                     f"{table}: {col} not reported"))
    return issues


def check_yoy(wide: pd.DataFrame, cols: list[str], threshold: float, table: str) -> list[dict]:
    issues = []
    for col in [c for c in cols if c in wide]:
        s = wide[col].unstack("company").sort_index()
        chg = s.pct_change(fill_method=None)
        for year, row in chg.iterrows():
            for company, v in row.items():
                if pd.notna(v) and abs(v) > threshold:
                    issues.append(_issue("info", "large_yoy_change", company, year,
                                         f"{table}: {col} moved {v:+.0%} vs prior year",
                                         float(s.loc[year, company])))
    return issues


def check_negative(wide: pd.DataFrame, cols: list[str], table: str) -> list[dict]:
    issues = []
    for col in [c for c in cols if c in wide]:
        neg = wide[col][wide[col] < 0]
        for (company, year), v in neg.items():
            issues.append(_issue("warning", "negative_value", company, year,
                                 f"{table}: {col} is negative", float(v)))
    return issues


def check_coverage(wide: pd.DataFrame, years: list[int], table: str) -> list[dict]:
    issues = []
    have = wide.reset_index().groupby("company")["report_year"].apply(set)
    for company, ys in have.items():
        for y in years:
            if y not in ys:
                issues.append(_issue("error", "missing_year", company, y,
                                     f"{table}: no filing found for this year"))
    return issues


def check_reclassifications(items: pd.DataFrame, leaf: list[str], min_musd: float, tol: float) -> list[dict]:
    """Two leaf accounts moving in opposite directions by similar amounts in the
    same utility-year usually means costs were reclassified, not cut."""
    issues = []
    it = items[items["expense_type"].isin(leaf)]
    w = it.pivot_table(index=["company", "expense_type"], columns="report_year", values="musd", aggfunc="sum")
    chg = w.diff(axis=1)
    for company, g in chg.groupby(level="company"):
        g = g.droplevel("company")
        for year in g.columns[1:]:
            c = g[year].dropna()
            ups, downs = c[c >= min_musd], c[c <= -min_musd]
            used = set()
            for a_name, a in ups.sort_values(ascending=False).items():
                for b_name, b in downs.sort_values().items():
                    if b_name in used:
                        continue
                    if abs(a + b) <= tol * max(a, -b):
                        used.add(b_name)
                        issues.append(_issue(
                            "warning", "likely_reclassification", company, year,
                            f"O&M: {a_name} {a:+,.0f}M offset by {b_name} {b:+,.0f}M", float(a)))
                        break
    return issues


def run_all(om_wide, plant_wide, om_long, plant_long, years, settings, items=None, leaf=None) -> pd.DataFrame:
    a = settings["analysis"]
    issues = []
    issues += check_duplicates(om_long, ["company", "report_year", "expense_type"], "O&M")
    issues += check_duplicates(plant_long, ["company", "report_year", "ferc_account_label"], "Plant")
    issues += check_coverage(om_wide, years, "O&M")
    issues += check_missing(om_wide, REQUIRED_OM_LINES, "O&M")
    issues += check_reconciliation(om_wide, OM_RECONCILIATIONS, a["reconciliation_tolerance"], "O&M")
    issues += check_reconciliation(plant_wide, PLANT_RECONCILIATIONS, a["reconciliation_tolerance"], "Plant")
    issues += check_negative(om_wide, REQUIRED_OM_LINES, "O&M")
    issues += check_yoy(om_wide, REQUIRED_OM_LINES, a["yoy_flag_threshold"], "O&M")
    if items is not None and leaf is not None:
        issues += check_reclassifications(items, leaf, a.get("reclass_min_musd", 20),
                                          a.get("reclass_offset_tolerance", 0.25))
    log = pd.DataFrame(issues, columns=["severity", "check", "company", "report_year", "detail", "value"])
    order = {"error": 0, "warning": 1, "info": 2}
    return log.sort_values(["severity", "company", "report_year"],
                           key=lambda s: s.map(order) if s.name == "severity" else s).reset_index(drop=True)
