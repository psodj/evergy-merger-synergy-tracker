# Findings: Evergy merger synergy tracker

_Built 2026-11-28 from PUDL release `stable` (FERC Form 1, report years 2012-2024)._

## The short version

- **2018-2022 total (adjusted view):** non-fuel O&M came in $741M to $1,354M below what it probably would have been without the merger. The middle estimate is $1,038M. The target was $572M, and the estimate beats the target with every method. The cost cuts line up with the merger plan, but this doesn't prove the merger caused all of them.
- **2022 by itself:** $362M in savings against a $146M target, a difference of $216M.
- **Without production:** $491M of the savings (CPI method) comes from transmission, distribution, customer and A&G. Some production savings come from plant retirements that weren't part of the merger plan, so this is the conservative number.
- **Gut check:** Evergy said in 2023 that it saved over $1B in operating costs in the first five years. My middle estimate of $1,038M is about the same. Their number covers all operating costs though, not just non-fuel O&M.
- **Adjusted vs. reported:** the adjusted view leaves out 8 accounts that are passed through or swing for accounting reasons (`transmission_of_electricity_by_others`, `miscellaneous_transmission_expenses`, `scheduling_system_control_and_dispatch_services`, `reliability_planning_and_standards_development_services`, `regional_market_expenses`, `other_expenses_other_power_supply_expenses`, `customer_assistance_expenses`, `employee_pensions_and_benefits`). With every account included, the middle estimate would be $1,259M.
- **Where it came from in 2022:** Production (non-fuel) $222M, Administrative & general $85M, Distribution $73M. The weakest was Customer service & info (-$3M).
- **By legacy company (total, middle estimate):** Great Plains Energy side $604M, Westar Energy side $433M.

## Compared to utilities that didn't merge

- **Peer estimate:** if Evergy's cost per customer had moved like the median of 10 nearby utilities that didn't merge, the 2018-2022 savings would be $873M. This is one of the four methods in the range above.
- **Before the merger (2012-2017):** Evergy stayed within 3.4% of the peer median on average. The biggest gap was 4.7%, and it drifted -1.1 points a year. That's pretty close, so the peers are a fair comparison. Evergy was already drifting below the peers before the merger though, so some of the gap after the merger could just be that trend continuing. The peer number might be a little high.
- **Placebo test:** I treated each peer as if it had merged. Evergy's result (+85% of its 2016-17 annual cost) ranks 1 of 11, ahead of all 10 peers. The peers ranged from -68% to +36%. Evergy is outside the normal range of differences between utilities.
- The peer list and how I picked them are in `config/settings.yaml`. The results are in `peer_index.csv`, `peer_panel.csv` and `peer_placebo.csv`.

## How much do the excluded accounts matter?

Total 2018-2022 savings if you put the excluded accounts back (target $572M). Also in `exclusion_sensitivity.csv`.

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

The middle estimate ranges from $883M to $1,307M. It beats the target every time. Most of the exclusions lower the estimate. These raise it by more than $25M: 565 Transmission of electricity by others ($113M); 557 Other power supply expenses ($155M). Those are the ones worth a closer look.

## Year by year

| Year | Actual NFOM | No-merger estimate (CPI) | Savings (range) | Target | Middle estimate vs. target |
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

- **Distribution, general and intangible plant added, 2018-2022:** $3,640M. If Evergy had grown like the peers it would have been $3,900M, so Evergy was $260M below the peers.
- Evergy didn't add capital faster than the peers in the areas where capitalized overhead shows up. I don't see any sign the O&M savings were just moved to capital.
- **Open question on transmission:** Evergy's transmission additions were $1,188M above the peers. That's usually big regional (SPP) projects and not overhead, but transmission earns a return through formula rates, so it's a fair thing to ask about. The savings stay above the target unless more than 39% of that extra transmission spending was really O&M.

## Did customers see the benefit?

- **Non-fuel revenue per customer** (revenue minus fuel and purchased power, which is the part of the bill that pays for everything else): with 2016-17 = 100, Evergy was at 94 and the peers were at 121 in 2022. In 2024 it was 97 vs. 123.
- **Before the merger (2012-2017):** Evergy stayed within 1.2 points of the peers on average, and the biggest gap was 2.3. The split starts at the merger.
- **In dollars:** if Evergy had followed the peers, its customers would have paid $3,240M more over 2018-2022, and $5,610M through 2024.
- **That's 3.1x the $1,038M O&M savings,** so it can't all be merger savings getting passed to customers. The rest is probably the rate freeze and the peers raising rates for their own investments. I can't split those apart with this data.
- **Placebo test:** Evergy's gap ranks 1 of 11 (+76 index points over the period vs. +71 for the closest peer). That's close. At least one peer saw almost the same split without merging, so Evergy's result is big but not unusual.
- **The all-in price per kWh** (with fuel) points the same way. It was 10.69¢ in 2016-17 and 10.97¢ in 2022, an index of 103 vs. 123 for the peers. I wouldn't trust its dollar gap ($1,737M) as much though, since $1,403M of it is from the fuel spike years.
- **Bottom line:** Evergy's customers saw much smaller increases than the peers' customers after the merger. That fits with the merger commitments (bill credits and the rate freeze) and the savings making it into rates. The direction is pretty clear. The size isn't something I'd credit to the merger, and total revenue also includes wholesale and transmission revenue.

## Data quality

0 errors, 7 warnings and 18 info flags. The full list is in `data_quality_log.csv`.

- `large_yoy_change`: 18
- `negative_value`: 4
- `likely_reclassification`: 3

### What drove the biggest swings

The biggest account moves behind each swing over $15M (details in `om_line_items.csv`):

- **KCP&L / Evergy Metro, 2015:** `maintenance_of_reactor_plant_equipment_nuclear_power_generation` -18M; `customer_assistance_expenses` +14M; `transmission_of_electricity_by_others` +11M
- **KCP&L / Evergy Metro, 2016:** `other_expenses_other_power_supply_expenses` -52M; `customer_assistance_expenses` +11M; `injuries_and_damages` +7M
- **KCP&L / Evergy Metro, 2021:** `customer_records_and_collection_expenses` -27M; `other_expenses_other_power_supply_expenses` -18M; `administrative_expenses_transferred_credit` -16M
- **KCP&L / Evergy Metro, 2022:** `administrative_expenses_transferred_credit` -18M; `maintenance_of_general_plant` -14M; `employee_pensions_and_benefits` +14M
- **KCP&L / Evergy Metro, 2023:** `employee_pensions_and_benefits` -90M; `customer_assistance_expenses` -10M; `miscellaneous_customer_service_and_informational_expenses` -9M
- **KCP&L / Evergy Metro, 2024:** `employee_pensions_and_benefits` +19M; `administrative_and_general_salaries` +6M; `maintenance_of_boiler_plant_steam_power_generation` -6M
- **KG&E / Evergy Kansas South, 2021:** `miscellaneous_transmission_expenses` +135M; `transmission_of_electricity_by_others` -118M; `customer_records_and_collection_expenses` +9M
- **Westar / Evergy Kansas Central, 2021:** `miscellaneous_transmission_expenses` +147M; `transmission_of_electricity_by_others` -127M; `employee_pensions_and_benefits` +30M

### Why I left out 2025

The same checks found 10 problems in 2025 (also in `data_quality_excluded_years.csv`):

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

## Things to keep in mind

- This is a top-down estimate. It can't separate merger savings from plant retirements, weather, storms or accounting changes. The known ones are listed in `config/targets.yaml`.
- The target is gross savings. Evergy also reported costs to achieve the merger (the five-year net target was $555M vs. $627M gross).
- FERC Form 1 only covers the regulated utilities. Holding company costs only show up if they were allocated down to them.
