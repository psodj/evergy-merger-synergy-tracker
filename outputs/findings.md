# Findings: Evergy merger synergy tracker

_Generated 2026-11-27 from PUDL release `stable` (FERC Form 1, report years 2012-2024)._

## Bottom line

- **Cumulative 2018-2022 (adjusted view):** non-fuel O&M came in $741M-$1,354M below the estimated no-merger path (median method $1,038M), against a public NFOM savings target of $572M. The estimate exceeds the target under every method. These are cost reductions consistent with the merger savings plan; a top-down estimate can't prove the merger caused all of them.
- **2022 run-rate:** implied savings of $362M vs. a target of $146M ($216M variance).
- **Without production:** $491M of the cumulative implied savings (CPI method) comes from transmission, distribution, customer and A&G functions. Production savings overlap with plant retirements that were outside the merger plan, so this is the more conservative read.
- **Cross-check:** Evergy itself said (2023) it saved more than $1,000M in operating costs in the first five years, well above the original target. This estimate's median of $1,038M is 1.0x that figure. Note the company's number covers all operating costs, not just non-fuel O&M.
- **Adjusted vs. reported:** the adjusted view removes 8 accounts that are passed through or swing for accounting reasons (`transmission_of_electricity_by_others`, `miscellaneous_transmission_expenses`, `scheduling_system_control_and_dispatch_services`, `reliability_planning_and_standards_development_services`, `regional_market_expenses`, `other_expenses_other_power_supply_expenses`, `customer_assistance_expenses`, `employee_pensions_and_benefits`). On reported NFOM the cumulative median would be $1,259M.
- **Where it came from (2022):** Production (non-fuel) $222M; Administrative & general $85M; Distribution $73M. Weakest: Customer service & info (-$3M).
- **By legacy company (cumulative, median method):** Great Plains Energy side $604M; Westar Energy side $433M.

## Peer comparison (utilities that didn't merge)

- **Peer counterfactual:** if Evergy's cost per customer had moved like the median of 10 nearby utilities that didn't merge, cumulative 2018-2022 savings would be $873M. This is now one of the four methods in the range above.
- **Pre-merger fit (2012-2017):** Evergy's cost-per-customer index stayed within 3.4% of the peer median on average (largest gap 4.7%; drift -1.1 points a year). The fit is reasonably close, so the peers are a credible stand-in. Evergy was already drifting below the peers before the merger, so part of the post-merger gap may be a continuation of that trend; the peer estimate may be somewhat high.
- **Placebo test:** treating each peer as if it had merged, Evergy's result (+85% of its 2016-17 annual cost) ranks 1 of 11; it is larger than 10 of 10 peers' placebo results (peer range -68% to +36%). Evergy stands outside the range of ordinary utility-to-utility variation.
- Peers are listed in `config/settings.yaml` with their selection rules; results in `peer_index.csv`, `peer_panel.csv` and `peer_placebo.csv`.

## How much do the excluded accounts matter?

Cumulative 2018-2022 implied savings under alternative exclusion sets (target $572M). See `exclusion_sensitivity.csv`.

| Scenario | Low | Median | High | Median beats target? |
|---|---:|---:|---:|:---:|
| All exclusions (headline) | $741M | $1,038M | $1,354M | yes |
| No exclusions (as reported) | $800M | $1,259M | $1,548M | yes |
| Put back 565 Transmission of electricity by others | $724M | $925M | $1,204M | yes |
| Put back 566 Miscellaneous transmission expenses | $1,004M | $1,307M | $1,631M | yes |
| Put back 561.4 Scheduling, system control & dispatch | $722M | $1,015M | $1,335M | yes |
| Put back 561.8 Reliability planning & standards | $736M | $1,033M | $1,349M | yes |
| Put back 575 Regional market expenses | $761M | $1,051M | $1,363M | yes |
| Put back 557 Other power supply expenses | $493M | $883M | $1,153M | yes |
| Put back 908 Customer assistance | $972M | $1,228M | $1,505M | yes |
| Put back 926 Employee pensions & benefits | $729M | $1,086M | $1,503M | yes |
| Put back 565 + 566 together (reclassification nets out) | $901M | $1,228M | $1,477M | yes |

The median ranges $883M-$1,307M across these scenarios. It beats the target in every one. Most exclusions lower the estimate, but these raise it by more than $25M: 565 Transmission of electricity by others ($113M); 557 Other power supply expenses ($155M). Those are the judgment calls to scrutinize.

## Year by year

| Year | Actual NFOM | Counterfactual (CPI) | Implied savings (range) | Target | Variance (median vs target) |
|---|---:|---:|---:|---:|---:|
| 2016 | $1,056M | $1,022M | -$40M to -$25M | - | - |
| 2017 | $1,009M | $1,044M | $29M to $41M | - | - |
| 2018 | $1,097M | $1,069M | -$51M to -$11M | $47M | -$69M |
| 2019 | $924M | $1,088M | $129M to $189M | $108M | $46M |
| 2020 | $826M | $1,102M | $182M to $313M | $133M | $122M |
| 2021 | $829M | $1,154M | $238M to $379M | $137M | $152M |
| 2022 | $832M | $1,246M | $243M to $483M | $146M | $216M |
| 2023 | $753M | $1,297M | $329M to $627M | - | - |
| 2024 | $780M | $1,335M | $310M to $653M | - | - |

## Did the savings move to capital?

- **Distribution, general and intangible plant additions, 2018-2022:** $3,640M actual vs. $3,900M if Evergy's additions per customer had grown like the peers' ($260M below the peer path).
- Evergy did **not** add capital faster than its peers in the areas where capitalized overhead shows up, so there's no sign the O&M savings were relabeled as capital.
- **Open question, transmission:** Evergy's transmission additions ran $1,188M above the peer path. Transmission spending is usually driven by large regional (SPP) projects rather than overhead, but transmission capital earns a return through formula rates, so a skeptic could ask. Savings stay above the target unless more than 39% of that extra transmission spending were relabeled O&M.

## Did customers see the benefit?

- **Non-fuel revenue per customer** (revenue minus fuel and purchased power, the part of the bill that covers everything else): indexed to 2016-17, Evergy 94 vs. peer median 121 in 2022, and 97 vs. 123 in 2024.
- **Pre-merger fit (2012-2017):** Evergy tracked the peer median within 1.2 points on average (largest gap 2.3). The divergence starts at the merger.
- **Dollar difference:** on the peers' path, Evergy's customers would have paid $3,240M more in non-fuel revenue over 2018-2022 ($5,610M through 2024).
- **That's 3.1x the $1,038M O&M saving,** so it can't all be merger savings reaching customers. The rest likely reflects the base-rate freeze and peers raising rates for their own investment programs; this data can't split the two.
- **Placebo test:** Evergy's gap ranks 1 of 11 (+76 cumulative index points vs. +71 for the closest peer). That margin is thin: at least one peer saw a similar divergence without merging, so Evergy's result is large but not unusual.
- **All-in retail price per kWh** (including fuel) shows the same direction: 10.69¢ in 2016-17 vs. 10.97¢ in 2022 (103 vs. peer 123). Its dollar gap ($1,737M) is less reliable: $1,403M of it falls in the fuel-shock years.
- **Bottom line:** Evergy's customers saw much smaller increases than peers' customers after the merger, consistent with the merger commitments (bill credits, rate freeze) and savings flowing into rates. The direction is clear; the size can't be attributed to the merger, and total revenue includes wholesale and transmission revenue.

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
