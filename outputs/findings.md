# Findings: Evergy merger synergy tracker

_Generated 2026-11-27 from PUDL release `stable` (FERC Form 1, report years 2012-2024)._

## Bottom line

- **Cumulative 2018-2022 (adjusted view):** FERC filings imply non-fuel O&M savings of $953M-$1,387M (median method $1,139M) against a public NFOM target of $572M. The estimate **met or beat** the target under every method.
- **2022 run-rate:** implied savings of $363M vs. a target of $146M ($217M variance).
- **Without production:** $699M of the cumulative implied savings (CPI method) comes from transmission, distribution, customer and A&G functions. Production savings overlap with plant retirements that were outside the merger plan, so this is the more conservative read.
- **Cross-check:** Evergy itself said (2023) it saved more than $1,000M in operating costs in the first five years, well above the original target. This estimate's median of $1,139M is 1.1x that figure. Note the company's number covers all operating costs, not just non-fuel O&M.
- **Adjusted vs. reported:** the adjusted view removes 3 accounts that are passed through or swing for accounting reasons (`transmission_of_electricity_by_others`, `customer_assistance_expenses`, `employee_pensions_and_benefits`). On reported NFOM the cumulative median would be $1,355M.
- **Where it came from (2022):** Production (non-fuel) $188M; Administrative & general $85M; Distribution $73M. Weakest: Transmission ($-18M).
- **By legacy company (cumulative, median method):** Great Plains Energy side $472M; Westar Energy side $696M.

## Year by year

| Year | Actual NFOM | Counterfactual (CPI) | Implied savings (range) | Target | Variance (median vs target) |
|---|---:|---:|---:|---:|---:|
| 2016 | $1,267M | $1,267M | $-5M to $20M | - | - |
| 2017 | $1,294M | $1,294M | $-0M to $13M | - | - |
| 2018 | $1,386M | $1,325M | $-61M to $-40M | $47M | $-106M |
| 2019 | $1,255M | $1,349M | $92M to $125M | $108M | $-14M |
| 2020 | $909M | $1,366M | $457M to $502M | $133M | $325M |
| 2021 | $1,147M | $1,430M | $240M to $351M | $137M | $146M |
| 2022 | $1,182M | $1,545M | $225M to $449M | $146M | $217M |
| 2023 | $1,084M | $1,608M | $343M to $627M | - | - |
| 2024 | $1,202M | $1,656M | $245M to $573M | - | - |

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

0 errors, 4 warnings and 18 informational flags. See `data_quality_log.csv`.

- `large_yoy_change`: 18
- `negative_value`: 4

### What drove the biggest swings

Largest line-item moves behind each flagged swing over $15M (see `om_line_items.csv`):

- **GMO / Evergy Missouri West, 2014:** `purchased_power` +69M; `fuel_steam_power_generation` -32M; `transmission_of_electricity_by_others` +12M
- **GMO / Evergy Missouri West, 2015:** `purchased_power` -63M; `customer_assistance_expenses` +8M; `miscellaneous_customer_service_and_informational_expenses` +7M
- **GMO / Evergy Missouri West, 2021:** `purchased_power` +364M; `fuel_steam_power_generation` -310M; `other_expenses_other_power_supply_expenses` -12M
- **KCP&L / Evergy Metro, 2015:** `fuel_steam_power_generation` -58M; `maintenance_of_reactor_plant_equipment_nuclear_power_generation` -18M; `purchased_power` -15M
- **KCP&L / Evergy Metro, 2016:** `other_expenses_other_power_supply_expenses` -52M; `purchased_power` +45M; `fuel_steam_power_generation` -17M
- **KCP&L / Evergy Metro, 2021:** `purchased_power` +116M; `fuel_steam_power_generation` +63M; `fuel` +38M
- **KCP&L / Evergy Metro, 2022:** `fuel_steam_power_generation` +19M; `administrative_expenses_transferred_credit` -18M; `allowances` -15M
- **KCP&L / Evergy Metro, 2023:** `employee_pensions_and_benefits` -90M; `purchased_power` -69M; `fuel` -20M
- **KCP&L / Evergy Metro, 2024:** `purchased_power` +40M; `fuel_steam_power_generation` -24M; `employee_pensions_and_benefits` +19M
- **KG&E / Evergy Kansas South, 2021:** `purchased_power` +180M; `miscellaneous_transmission_expenses` +135M; `fuel_steam_power_generation` -120M
- **Westar / Evergy Kansas Central, 2021:** `miscellaneous_transmission_expenses` +147M; `purchased_power` +133M; `transmission_of_electricity_by_others` -127M

## Read with care

- This is a top-down estimate. It can't separate merger savings from plant retirements, weather, storms or accounting reclassifications. Known confounders are listed in `config/targets.yaml`.
- The public target is gross savings. The company also reported costs to achieve (five-year net target $555M vs gross $627M).
- FERC Form 1 covers the regulated electric utilities only, not holding-company costs that weren't allocated to them.
