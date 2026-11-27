# Methodology

## 1. Data

| What | Source | Table (PUDL) |
|---|---|---|
| O&M expense by FERC account | FERC Form 1, schedule 320 | `out_ferc1__yearly_operating_expenses_sched320` |
| Retail customers | FERC Form 1, schedule 300 | `out_ferc1__yearly_operating_revenues_sched300` |
| Plant in service by account | FERC Form 1, schedule 204 | `out_ferc1__yearly_plant_in_service_sched204` |
| Depreciation & amortization by function | FERC Form 1, schedule 336 | `out_ferc1__yearly_depreciation_summary_sched336` |
| Merger savings targets | Evergy integration updates to the Missouri PSC | `config/targets.yaml` |
| Inflation | BLS CPI-U annual average (CUUR0000SA0) | `config/settings.yaml` |

PUDL is Catalyst Cooperative's open-source cleanup of FERC Form 1 and other energy
filings. It reconciles the pre-2021 Visual FoxPro filings with the post-2021 XBRL
filings, so one series covers the whole period.

## 2. Which utilities

Four legacy operating utilities, matched by name in any year and then followed by
FERC respondent ID through renames:

| Key | Legacy parent | Pre-merger name | Current name |
|---|---|---|---|
| `westar` | Westar Energy | Westar Energy (KPL) | Evergy Kansas Central |
| `kge` | Westar Energy | Kansas Gas and Electric | Evergy Kansas South |
| `kcpl` | Great Plains Energy | Kansas City Power & Light | Evergy Metro |
| `gmo` | Great Plains Energy | KCP&L Greater Missouri Operations | Evergy Missouri West |

`data/interim/utility_identification.csv` lists every respondent ID and name that
matched, so the match can be audited.

## 3. Non-fuel O&M (NFOM)

The public target is for **non-fuel O&M**, so the analysis builds the same measure:

NFOM = production + transmission + regional market + distribution + customer
accounts + customer service + sales + A&G, **minus** fuel (accounts 501, 518, 547),
purchased power (555) and emission allowances (509).

### Adjusted view

The headline uses **adjusted NFOM**, which also removes accounts that are passed
through or swing for reasons unrelated to merger efficiency
(`config/settings.yaml` → `analysis.adjusted_exclusions`):

| Account (USofA, 18 CFR Part 101) | Why it's removed |
|---|---|
| 565 Transmission of electricity by others | Amounts payable to others for transmitting the utility's electricity |
| 566 Miscellaneous transmission expenses | The USofA defines it as map and record work, transmission office and other transmission expenses. But Evergy books $226-383M a year here (~70% of transmission O&M), and ~$120-150M per utility moved 566 → 565 in 2020 and back in 2021. Treated as the same pool of regional transmission charges as 565. |
| 561.4 Scheduling, system control and dispatch services | RTO service billings for system control |
| 561.8 Reliability planning and standards development services | Costs billed by the regional transmission service provider |
| 575.1-575.8 Regional market expenses | Market administration, including costs billed by the RTO (575.7); reported as zero from 2021 |
| 908 Customer assistance expenses | Customer instruction and efficiency programs, recovered through riders |
| 926 Employee pensions and benefits | Pension and benefit accounting swings (e.g. KCP&L 926 fell ~$90M in 2023) |

Source: [18 CFR Part 101, Uniform System of Accounts](https://www.ecfr.gov/current/title-18/chapter-I/subchapter-C/part-101).

The reported (unadjusted) view is kept in `*_reported.csv` and in the dashboard for comparison.

## 4. Counterfactuals: what would costs have been without the merger?

There's no observed "no-merger" Evergy, so the analysis uses three counterfactuals
and reports the range:

1. **cpi_flat:** the average real NFOM for 2016-17, grown with CPI-U.
2. **cpi_per_customer:** the 2016-17 real NFOM per customer, times actual customers, grown with CPI-U. This adjusts for customer growth.
3. **pre_trend:** a linear trend fitted to pre-merger NFOM (2012-17), extended forward.

Implied savings = counterfactual − actual. Variance = implied (median of the three) − target.

2018 is left out of the baseline because the merger closed on June 4, 2018.

## 5. Fixed-asset comparison

Implied composite depreciation rate per function = depreciation & amortization expense
(sched. 336) ÷ average of beginning and ending plant in service (sched. 204). For each
function, the spread between the highest and lowest legacy utility is flagged when it
exceeds 50 bps (configurable). These are composite ratios, not approved depreciation rates:
gaps can reflect asset mix, asset age, fully depreciated plant or acquisition accounting. A flag is a prompt
to check against each jurisdiction's depreciation study, not proof of unfinished integration work.

## 6. Data-quality checks

| Check | What it catches |
|---|---|
| `duplicate_key` | the same line reported twice for a utility-year |
| `missing_year` | a utility with no filing in a year others have |
| `missing_line` | a required O&M function not reported |
| `reconciliation` | a reported total that doesn't equal its parts (A&G, production, production plant) |
| `negative_value` | a negative function total |
| `large_yoy_change` | a function moving more than 40% in a year: often a reclassification, not a real cost change |
| `likely_reclassification` | two accounts moving in opposite directions by similar amounts (≥ $20M, offsetting within 25%) in the same utility-year |

Issues are logged, never silently "fixed".

## 7. Limitations

**What the result does and doesn't show.** The estimate shows non-fuel O&M fell well below several
no-merger paths, by amounts consistent with the merger savings plan. It doesn't prove the merger caused all of
the reduction. A comparison against similar utilities that didn't merge would strengthen attribution (planned).

- **Attribution:** a top-down method can't separate merger savings from plant
  retirements, storms, weather or accounting reclassifications. Great Plains Energy's
  2017 plant retirements were outside the merger plan, so non-fuel production savings
  are an upper bound. T&D, customer and A&G functions are a cleaner read.
- **Gross vs. net:** the target is gross; costs to achieve aren't in FERC Form 1 in a
  separable way.
- **Scope:** FERC Form 1 covers the regulated electric utilities. Holding-company
  costs appear only where they were allocated to the utilities.
- **Inflation:** CPI-U is a general price index. Utility labor and materials costs can
  run above or below it, especially in 2021-23.
