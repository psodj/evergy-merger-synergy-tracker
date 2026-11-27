# Findings: Evergy merger synergy tracker

_Generated 2026-11-27 from PUDL release `stable` (FERC Form 1, report years 2012-2024)._

## Bottom line

- **Cumulative 2018-2022 (adjusted view):** FERC filings imply non-fuel O&M savings of $529M-$1,111M (median method $908M) against a public NFOM target of $572M. The estimate is **within the range** of the target, so the answer depends on the counterfactual method.
- **2022 run-rate:** implied savings of $383M vs. a target of $146M ($236M variance).
- **Without production:** $471M of the cumulative implied savings (CPI method) comes from transmission, distribution, customer and A&G functions. Production savings overlap with plant retirements that were outside the merger plan, so this is the more conservative read.
- **Cross-check:** Evergy itself said (2023) it saved more than $1,000M in operating costs in the first five years, well above the original target. This estimate's median of $908M is 0.9x that figure. Note the company's number covers all operating costs, not just non-fuel O&M.
- **Adjusted vs. reported:** the adjusted view removes 4 accounts that are passed through or swing for accounting reasons (`transmission_of_electricity_by_others`, `miscellaneous_transmission_expenses`, `customer_assistance_expenses`, `employee_pensions_and_benefits`). On reported NFOM the cumulative median would be $1,355M.
- **Where it came from (2022):** Production (non-fuel) $188M; Administrative & general $85M; Distribution $73M. Weakest: Customer service & info ($-3M).
- **By legacy company (cumulative, median method):** Great Plains Energy side $468M; Westar Energy side $440M.

## Year by year

| Year | Actual NFOM | Counterfactual (CPI) | Implied savings (range) | Target | Variance (median vs target) |
|---|---:|---:|---:|---:|---:|
| 2016 | $1,028M | $1,023M | $-9M to $16M | - | - |
| 2017 | $1,040M | $1,045M | $5M to $9M | - | - |
| 2018 | $1,120M | $1,070M | $-70M to $-33M | $47M | $-96M |
| 2019 | $1,011M | $1,090M | $43M to $104M | $108M | $-29M |
| 2020 | $902M | $1,103M | $155M to $238M | $133M | $68M |
| 2021 | $859M | $1,155M | $201M to $350M | $137M | $158M |
| 2022 | $865M | $1,247M | $199M to $452M | $146M | $236M |
| 2023 | $787M | $1,299M | $281M to $595M | - | - |
| 2024 | $819M | $1,337M | $252M to $614M | - | - |

## Fixed-asset harmonization

- **2017:** 6 plant functions where implied depreciation rates differ by more than 50 bps across the legacy utilities.
  - Intangible: GMO / Evergy Missouri West 5.49% vs Westar / Evergy Kansas Central 17.64% (1,214 bps, $545M of plant)
  - General: GMO / Evergy Missouri West 2.37% vs KCP&L / Evergy Metro 5.68% (330 bps, $960M of plant)
  - Other production: KG&E / Evergy Kansas South 2.09% vs Westar / Evergy Kansas Central 4.24% (215 bps, $2,068M of plant)
  - Distribution: Westar / Evergy Kansas Central 2.02% vs GMO / Evergy Missouri West 2.90% (88 bps, $6,141M of plant)
- **2024:** 4 plant functions where implied depreciation rates differ by more than 50 bps across the legacy utilities.
  - Intangible: GMO / Evergy Missouri West 1.66% vs Westar / Evergy Kansas Central 12.75% (1,109 bps, $1,568M of plant)
  - General: GMO / Evergy Missouri West 2.69% vs Westar / Evergy Kansas Central 8.04% (535 bps, $1,434M of plant)
  - Other production: KG&E / Evergy Kansas South 1.65% vs Westar / Evergy Kansas Central 3.65% (200 bps, $2,833M of plant)
  - Steam production: Westar / Evergy Kansas Central 3.14% vs KG&E / Evergy Kansas South 5.02% (188 bps, $9,480M of plant)
- Each state commission sets the depreciation rates, so these gaps stay open until a depreciation study is filed in each jurisdiction. That makes them a long-running integration item, not a quick fix.

## Data quality

0 errors, 7 warnings and 18 informational flags. See `data_quality_log.csv`.

- `large_yoy_change`: 18
- `negative_value`: 4
- `likely_reclassification`: 3

### What drove the biggest swings

Largest line-item moves behind each flagged swing over $15M (see `om_line_items.csv`):

- **KCP&L / Evergy Metro, 2015:** `maintenance_of_reactor_plant_equipment_nuclear_power_generation` -18M; `customer_assistance_expenses` +14M; `transmission_of_electricity_by_others` +11M
- **KCP&L / Evergy Metro, 2016:** `other_expenses_other_power_supply_expenses` -52M; `customer_assistance_expenses` +11M; `injuries_and_damages` +7M
- **KCP&L / Evergy Metro, 2021:** `customer_records_and_collection_expenses` -27M; `other_expenses_other_power_supply_expenses` -18M; `administrative_expenses_transferred_credit` -16M
- **KCP&L / Evergy Metro, 2022:** `administrative_expenses_transferred_credit` -18M; `maintenance_of_general_plant` -14M; `employee_pensions_and_benefits` +14M
- **KCP&L / Evergy Metro, 2023:** `employee_pensions_and_benefits` -90M; `customer_assistance_expenses` -10M; `miscellaneous_customer_service_and_informational_expenses` -9M
- **KCP&L / Evergy Metro, 2024:** `employee_pensions_and_benefits` +19M; `administrative_and_general_salaries` +6M; `maintenance_of_boiler_plant_steam_power_generation` -6M
- **KG&E / Evergy Kansas South, 2021:** `miscellaneous_transmission_expenses` +135M; `transmission_of_electricity_by_others` -118M; `customer_records_and_collection_expenses` +9M
- **Westar / Evergy Kansas Central, 2021:** `miscellaneous_transmission_expenses` +147M; `transmission_of_electricity_by_others` -127M; `employee_pensions_and_benefits` +30M

## Read with care

- This is a top-down estimate. It can't separate merger savings from plant retirements, weather, storms or accounting reclassifications. Known confounders are listed in `config/targets.yaml`.
- The public target is gross savings. The company also reported costs to achieve (five-year net target $555M vs gross $627M).
- FERC Form 1 covers the regulated electric utilities only, not holding-company costs that weren't allocated to them.
