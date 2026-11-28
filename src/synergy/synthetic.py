"""Generate a SYNTHETIC fixture shaped like the PUDL FERC Form 1 tables.

Used only to test the code end to end where the real data can't be
downloaded. Every utility name starts with "SYNTHETIC", the output goes to
data_synthetic/ and outputs_synthetic/, and every chart and memo built from
it is watermarked. None of these numbers describe Evergy or any real utility.

Defects are planted on purpose so the data-quality checks have something
to catch:
  * one A&G total that doesn't equal its parts (KCP&L-like utility, 2020)
  * one missing customer-service line (GMO-like utility, 2015)
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import Paths, load_settings

YEARS = list(range(2012, 2025))
RENAME_YEAR = 2019
COMPANIES = {
    # key: (pre-rename name, post-rename name, scale, customers)
    "westar": ("Westar Energy (KPL)", "Evergy Kansas Central, Inc.", 1.00, 390_000),
    "kge": ("Kansas Gas and Electric Company", "Evergy Kansas South, Inc.", 0.55, 320_000),
    "kcpl": ("Kansas City Power & Light Company", "Evergy Metro, Inc.", 0.95, 530_000),
    "gmo": ("KCP&L Greater Missouri Operations Company", "Evergy Missouri West, Inc.", 0.50, 330_000),
    "decoy": ("Decoy Power Company", "Decoy Power Company", 0.70, 400_000),
    # synthetic peers: no merger; one (sps) runs its own cost program from 2019
    "oge": ("Oklahoma Gas and Electric Company", "Oklahoma Gas and Electric Company", 0.90, 850_000),
    "pso": ("Public Service Company of Oklahoma", "Public Service Company of Oklahoma", 0.60, 560_000),
    "swepco": ("Southwestern Electric Power Company", "Southwestern Electric Power Company", 0.70, 540_000),
    "sps": ("Southwestern Public Service Company", "Southwestern Public Service Company", 0.55, 390_000),
    "ameren_mo": ("Union Electric Company", "Union Electric Company", 1.20, 1_200_000),
    "ipl": ("Interstate Power and Light Company", "Interstate Power and Light Company", 0.75, 495_000),
}
IDS = {"westar": 101, "kge": 102, "kcpl": 103, "gmo": 104, "decoy": 999,
       "oge": 201, "pso": 202, "swepco": 203, "sps": 204, "ameren_mo": 205, "ipl": 206}
EVERGY = {"westar", "kge", "kcpl", "gmo"}
PEER_PROGRAM = {"sps": 0.10}   # a peer-level cost program, so the placebo test isn't trivial

# base-year (2012) $M for a scale-1.0 utility, and the post-merger saving ramp
FUNCTION_BASE = {
    "transmission_expenses": (40, 0.10),
    "distribution_expenses": (70, 0.08),
    "customer_account_expenses": (35, 0.15),
    "customer_service_and_information_expenses": (12, 0.20),
    "sales_expenses": (1.5, 0.30),
    "regional_market_expenses": (2, 0.0),
}
AG_BASE, AG_SAVE = (120, 0.22)
PROD_NONFUEL_BASE, PROD_SAVE = (180, 0.12)
FUEL_BASE = 260
RAMP = {2018: 0.3, 2019: 0.7, 2020: 0.9, 2021: 1.0, 2022: 1.0, 2023: 1.0, 2024: 1.0}

PLANT_BASE = {  # $M, 2012, scale 1.0, annual growth, depreciation rate by company offset
    "intangible_plant": (250, 0.08, 0.090),
    "steam_production_plant": (3500, 0.01, 0.030),
    "other_production_plant": (900, 0.04, 0.034),
    "transmission_plant": (1500, 0.06, 0.022),
    "distribution_plant": (3000, 0.045, 0.027),
    "general_plant": (450, 0.05, 0.045),
}
DEPR_RATE_OFFSET = {"westar": 0.000, "kge": 0.002, "kcpl": -0.004, "gmo": 0.007}
PLANT_TO_DEPR_FN = {
    "intangible_plant": "intangible", "steam_production_plant": "steam_production",
    "other_production_plant": "other_production", "transmission_plant": "transmission",
    "distribution_plant": "distribution", "general_plant": "general",
}


def _name(key, year):
    pre, post, *_ = COMPANIES[key]
    return "SYNTHETIC " + (post if year >= RENAME_YEAR else pre)


def _evergy(key):
    return key in EVERGY


def _om_rows(rng):
    rows = []
    for key, (_, _, scale, _) in COMPANIES.items():
        for y in YEARS:
            infl = 1.025 ** (y - 2012)
            ramp = RAMP.get(y, 0.0) if _evergy(key) else 0.0
            program = PEER_PROGRAM.get(key, 0.0) * min(max(y - 2018, 0), 3) / 3
            noise = lambda: rng.normal(1, 0.02) * (1 - program)  # noqa: E731
            vals = {}
            for line, (base, save) in FUNCTION_BASE.items():
                vals[line] = base * scale * infl * (1 - save * ramp) * noise()
            ag_op = AG_BASE * scale * infl * (1 - AG_SAVE * ramp) * noise()
            ag_mt = 0.08 * ag_op
            vals["administrative_and_general_operation_expense"] = ag_op
            vals["maintenance_of_general_plant"] = ag_mt
            vals["administrative_and_general_expenses"] = ag_op + ag_mt
            prod_nf = PROD_NONFUEL_BASE * scale * infl * (1 - PROD_SAVE * ramp) * noise()
            fuel = FUEL_BASE * scale * infl * rng.normal(1, 0.08)
            vals["fuel_steam_power_generation"] = 0.7 * fuel
            vals["fuel"] = 0.1 * fuel
            vals["purchased_power"] = 0.2 * fuel
            steam = 0.75 * prod_nf + 0.7 * fuel
            other = 0.15 * prod_nf + 0.1 * fuel
            supply = 0.10 * prod_nf + 0.2 * fuel
            vals["power_production_expenses_steam_power"] = steam
            vals["power_production_expenses_other_power"] = other
            vals["other_power_supply_expense"] = supply
            vals["power_production_expenses"] = steam + other + supply
            # planted defects
            if key == "kcpl" and y == 2020:
                vals["administrative_and_general_expenses"] *= 1.03
            if key == "gmo" and y == 2015:
                vals.pop("customer_service_and_information_expenses")
            for line, v in vals.items():
                rows.append({"report_year": y, "utility_id_ferc1": IDS[key],
                             "utility_name_ferc1": _name(key, y), "utility_id_pudl": IDS[key],
                             "expense_type": line, "dollar_value": v * 1e6,
                             "utility_type": "electric", "record_id": f"syn_{key}_{y}_{line}"})
    return pd.DataFrame(rows)


def _revenue_rows(rng):
    rows = []
    for key, (*_, cust0) in COMPANIES.items():
        for y in YEARS:
            cust = cust0 * 1.006 ** (y - 2012)
            rows.append({"report_year": y, "utility_id_ferc1": IDS[key], "utility_name_ferc1": _name(key, y),
                         "revenue_type": "sales_to_ultimate_consumers", "avg_customers_per_month": round(cust),
                         "dollar_value": cust * 1300.0 * 1.02 ** (y - 2012), "sales_mwh": cust * 12.5,
                         "utility_type": "electric"})
            rows.append({"report_year": y, "utility_id_ferc1": IDS[key], "utility_name_ferc1": _name(key, y),
                         "revenue_type": "electric_operating_revenues", "avg_customers_per_month": None,
                         "dollar_value": cust * 1450.0 * 1.02 ** (y - 2012), "sales_mwh": None,
                         "utility_type": "electric"})
            rows.append({"report_year": y, "utility_id_ferc1": IDS[key], "utility_name_ferc1": _name(key, y),
                         "revenue_type": "residential_sales", "avg_customers_per_month": round(cust * 0.86),
                         "dollar_value": cust * 600.0, "sales_mwh": cust * 9.0, "utility_type": "electric"})
    return pd.DataFrame(rows)


def _plant_and_depr_rows(rng):
    prows, drows = [], []
    for key, (_, _, scale, _) in COMPANIES.items():
        for y in YEARS:
            t = y - 2012
            fn_end = {}
            for label, (base, g, rate) in PLANT_BASE.items():
                start = base * scale * (1 + g) ** t
                end = base * scale * (1 + g) ** (t + 1)
                fn_end[label] = (start, end)
                prows.append({"report_year": y, "utility_id_ferc1": IDS[key], "utility_name_ferc1": _name(key, y),
                              "ferc_account_label": label, "starting_balance": start * 1e6,
                              "ending_balance": end * 1e6, "additions": (end - start) * 1e6 * rng.normal(1, 0.05),
                              "plant_status": "in_service", "utility_type": "electric"})
                r = rate + DEPR_RATE_OFFSET.get(key, 0.0) + rng.normal(0, 0.0005)
                depr = r * (start + end) / 2
                for lab, v in (("depreciation_expense", depr * 0.97),
                               ("depreciation_amortization_total", depr)):
                    drows.append({"report_year": y, "utility_id_ferc1": IDS[key],
                                  "utility_name_ferc1": _name(key, y), "plant_function": PLANT_TO_DEPR_FN[label],
                                  "ferc_account_label": lab, "dollar_value": v * 1e6, "utility_type": "electric"})
            prod = [k for k in fn_end if "production" in k]
            for label, keys in (("production_plant", prod), ("electric_plant_in_service", list(fn_end))):
                prows.append({"report_year": y, "utility_id_ferc1": IDS[key], "utility_name_ferc1": _name(key, y),
                              "ferc_account_label": label,
                              "starting_balance": sum(fn_end[k][0] for k in keys) * 1e6,
                              "ending_balance": sum(fn_end[k][1] for k in keys) * 1e6,
                              "additions": sum(fn_end[k][1] - fn_end[k][0] for k in keys) * 1e6,
                              "plant_status": "in_service", "utility_type": "electric"})
    return pd.DataFrame(prows), pd.DataFrame(drows)


def write_fixture(paths: Paths, seed: int = 7) -> None:
    rng = np.random.default_rng(seed)
    tables = load_settings()["pudl"]["tables"]
    plant, depr = _plant_and_depr_rows(rng)
    frames = {"om": _om_rows(rng), "revenue": _revenue_rows(rng), "plant": plant, "depreciation": depr}
    for key, df in frames.items():
        df.to_parquet(paths.raw / f"{tables[key]}.parquet", index=False)
    (paths.raw / "SYNTHETIC_DATA_README.txt").write_text(
        "Everything in this folder is generated test data. It does not describe any real utility.\n")
    print(f"Wrote SYNTHETIC fixture to {paths.raw}")
