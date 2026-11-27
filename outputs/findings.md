# Findings: Evergy merger synergy tracker

_Generated 2026-11-27 from PUDL release `stable` (FERC Form 1, report years 2012-2024)._

## Bottom line

- **Cumulative 2018-2022 (adjusted view):** non-fuel O&M came in $533M-$1,128M below the estimated no-merger path (median method $928M), against a public NFOM savings target of $572M. The estimate is above the target under some methods and below it under others. These are cost reductions consistent with the merger savings plan; a top-down estimate can't prove the merger caused all of them.
- **2022 run-rate:** implied savings of $380M vs. a target of $146M ($233M variance).
- **Without production:** $491M of the cumulative implied savings (CPI method) comes from transmission, distribution, customer and A&G functions. Production savings overlap with plant retirements that were outside the merger plan, so this is the more conservative read.
- **Cross-check:** Evergy itself said (2023) it saved more than $1,000M in operating costs in the first five years, well above the original target. This estimate's median of $928M is 0.9x that figure. Note the company's number covers all operating costs, not just non-fuel O&M.
- **Adjusted vs. reported:** the adjusted view removes 7 accounts that are passed through or swing for accounting reasons (`transmission_of_electricity_by_others`, `miscellaneous_transmission_expenses`, `scheduling_system_control_and_dispatch_services`, `reliability_planning_and_standards_development_services`, `regional_market_expenses`, `customer_assistance_expenses`, `employee_pensions_and_benefits`). On reported NFOM the cumulative median would be $1,355M.
- **Where it came from (2022):** Production (non-fuel) $188M; Administrative & general $85M; Distribution $73M. Weakest: Customer service & info (-$3M).
- **By legacy company (cumulative, median method):** Great Plains Energy side $441M; Westar Energy side $487M.

## How much do the excluded accounts matter?

Cumulative 2018-2022 implied savings under alternative exclusion sets (target $572M). See `exclusion_sensitivity.csv`.

| Scenario | Low | Median | High | Median beats target? |
|---|---:|---:|---:|:---:|
| All exclusions (headline) | $533M | $928M | $1,128M | yes |
| No exclusions (as reported) | $1,130M | $1,355M | $1,542M | yes |
| Put back 565 Transmission of electricity by others | $549M | $747M | $965M | yes |
| Put back 566 Miscellaneous transmission expenses | $958M | $1,156M | $1,404M | yes |
| Put back 561.4 Scheduling, system control & dispatch | $512M | $907M | $1,108M | yes |
| Put back 561.8 Reliability planning & standards | $527M | $923M | $1,123M | yes |
| Put back 575 Regional market expenses | $555M | $935M | $1,136M | yes |
| Put back 908 Customer assistance | $845M | $1,060M | $1,273M | yes |
| Put back 926 Employee pensions & benefits | $557M | $1,041M | $1,276M | yes |
| Put back 565 + 566 together (reclassification nets out) | $887M | $1,063M | $1,241M | yes |

The median ranges $747M-$1,355M across these scenarios. It beats the target in every one. Putting accounts back mostly *raises* the estimate, so the headline exclusions are a conservative choice, not the source of the result.

## Year by year

| Year | Actual NFOM | Counterfactual (CPI) | Implied savings (range) | Target | Variance (median vs target) |
|---|---:|---:|---:|---:|---:|
| 2016 | $1,011M | $1,005M | -$10M to $14M | - | - |
| 2017 | $1,021M | $1,027M | $6M to $11M | - | - |
| 2018 | $1,101M | $1,052M | -$71M to -$32M | $47M | -$96M |
| 2019 | $981M | $1,071M | $51M to $114M | $108M | -$18M |
| 2020 | $868M | $1,084M | $167M to $252M | $133M | $83M |
| 2021 | $844M | $1,135M | $193M to $345M | $137M | $154M |
| 2022 | $846M | $1,226M | $193M to $448M | $146M | $233M |
| 2023 | $766M | $1,277M | $276M to $592M | - | - |
| 2024 | $795M | $1,314M | $250M to $615M | - | - |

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
- These are composite ratios (depreciation expense / average plant), not approved depreciation rates. Gaps can reflect asset mix, asset age, fully depreciated plant or acquisition accounting as well as different approved lives. Treat them as items to investigate against each jurisdiction's depreciation study, not as proof of unfinished integration work.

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

### Why 2025 is excluded

The same checks found 10 issues in 2025 (`data_quality_excluded_years.csv`):

- GMO / Evergy Missouri West, 2025: O&M: reported administrative_and_general_expenses $64.2M vs sum of parts $59.5M (7.2% gap; parts: administrative_and_general_operation_expense, maintenance_of_general_plant)
- GMO / Evergy Missouri West, 2025: Plant: reported production_plant $1,575.8M vs sum of parts $1,550.0M (1.6% gap; parts: steam_production_plant, nuclear_production_plant, other_production_plant)
- KCP&L / Evergy Metro, 2025: O&M: reported administrative_and_general_expenses $77.7M vs sum of parts $67.3M (13.4% gap; parts: administrative_and_general_operation_expense, maintenance_of_general_plant)
- KCP&L / Evergy Metro, 2025: Plant: reported production_plant $7,106.1M vs sum of parts $6,807.5M (4.2% gap; parts: steam_production_plant, nuclear_production_plant, other_production_plant)
- KCP&L / Evergy Metro, 2025: O&M: customer_account_expenses is negative
- KG&E / Evergy Kansas South, 2025: O&M: reported administrative_and_general_expenses $85.8M vs sum of parts $79.1M (7.9% gap; parts: administrative_and_general_operation_expense, maintenance_of_general_plant)
- Westar / Evergy Kansas Central, 2025: O&M: reported administrative_and_general_expenses $69.7M vs sum of parts $62.3M (10.7% gap; parts: administrative_and_general_operation_expense, maintenance_of_general_plant)
- Westar / Evergy Kansas Central, 2025: O&M: reported power_production_expenses $449.0M vs sum of parts $429.2M (4.4% gap; parts: power_production_expenses_steam_power, power_production_expenses_nuclear_power, power_production_expenses_other_power, other_power_supply_expense)
- Westar / Evergy Kansas Central, 2025: Plant: reported production_plant $4,470.3M vs sum of parts $3,458.2M (22.6% gap; parts: steam_production_plant, nuclear_production_plant, other_production_plant)
- Westar / Evergy Kansas Central, 2025: O&M: distribution_expenses moved -77% vs prior year

## Read with care

- This is a top-down estimate. It can't separate merger savings from plant retirements, weather, storms or accounting reclassifications. Known confounders are listed in `config/targets.yaml`.
- The public target is gross savings. The company also reported costs to achieve (five-year net target $555M vs gross $627M).
- FERC Form 1 covers the regulated electric utilities only, not holding-company costs that weren't allocated to them.
