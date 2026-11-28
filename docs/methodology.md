# Methodology

## 1. Data

| What | Source | Table (PUDL) |
|---|---|---|
| O&M expense by FERC account | FERC Form 1, schedule 320 | `out_ferc1__yearly_operating_expenses_sched320` |
| Retail customers | FERC Form 1, schedule 300 | `out_ferc1__yearly_operating_revenues_sched300` |
| Plant in service and additions by account | FERC Form 1, schedule 204 | `out_ferc1__yearly_plant_in_service_sched204` |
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
| 557 Other power supply expenses | Fuel and purchased-power recovery entries, confirmed from FERC Form 1 page 232 (regulatory assets; `python -m synergy regassets` → `outputs/reg_assets_557.csv`). **Evergy:** KCP&L's Missouri fuel adjustment clause deferred $47.2M in 2016 (KCP&L's 557 that year: −$46M) and wrote off $30.7M to account 557 in 2019 (557: +$32M); GMO wrote off fuel and steam cost adjustments to 557 in 2019 ($24.3M) and 2020 ($10.8M). The 2016 row doesn't name the account; that match rests on the amount. **SPS (peer):** 2021 line "RA Deferred Electric Fuel ST", $456.5M deferred and $310.4M written off to 557. Excluding 557 raises Evergy's headline by ~$155M (see the sensitivity table). |
| 908 Customer assistance expenses | Customer instruction and efficiency programs, recovered through riders |
| 926 Employee pensions and benefits | Pension and benefit accounting swings (e.g. KCP&L 926 fell ~$90M in 2023) Regulatory accounting also runs through 926: SPS's 2021 Form 1, page 232, line 2 shows a pension regulatory asset written off to account 926. |

Source: [18 CFR Part 101, Uniform System of Accounts](https://www.ecfr.gov/current/title-18/chapter-I/subchapter-C/part-101).

The reported (unadjusted) view is kept in `*_reported.csv` and in the dashboard for comparison.

## 4. Counterfactuals: what would costs have been without the merger?

There's no observed "no-merger" Evergy, so the analysis uses four counterfactuals
and reports the range (the headline is the median of the four):

1. **cpi_flat:** the average real NFOM for 2016-17, grown with CPI-U.
2. **cpi_per_customer:** the 2016-17 real NFOM per customer, times actual customers, grown with CPI-U. This adjusts for customer growth.
3. **pre_trend:** a linear trend fitted to pre-merger NFOM (2012-17), extended forward.

4. **peer_index:** Evergy's 2016-17 cost per customer, times the median cost-per-customer trend of
   peer utilities that didn't merge, times Evergy's actual customers. This is the only method that
   controls for industry-wide cost changes.

Implied savings = counterfactual − actual.

### Peer utilities

Ten vertically integrated electric utilities in the same regional markets (SPP and MISO) with no merger or
acquisition of the utility during 2016-2024: OG&E, PSO, SWEPCO, SPS, Ameren Missouri, Interstate Power &
Light, Wisconsin Power & Light, MidAmerican, NSP-Minnesota and Entergy Arkansas (list and rules in
`config/settings.yaml`). Each peer's non-fuel O&M gets the same adjustments as Evergy's, is divided by its retail
customers, and is indexed to its own 2016-17 average. The peer index is the median across peers (at least 5
reporting in a year).

Two checks on whether the peers are a fair stand-in:

- **Pre-merger fit:** over 2012-2017, how closely Evergy's index tracked the peer median (average and largest
  gap, and whether the gap drifted). A loose fit weakens the method.
- **Placebo test:** each peer is treated as if it had merged and measured against the other peers' median.
  If Evergy's savings (as a % of its 2016-17 cost) sit far outside the peers' placebo results, the drop is
  unlikely to be ordinary utility-to-utility variation. Peers that ran their own cost programs will show up
  here too, which is the point: it shows how much a utility can cut without merging.

Peers also ran efficiency programs and retired plants, so this method credits the merger only with the
reduction *beyond* what comparable utilities achieved. That makes it the strictest test of attribution. Variance = implied (median of the three) − target.

2018 is left out of the baseline because the merger closed on June 4, 2018.

## 5. Follow-up checks

### Did the savings move to capital?

A utility can lower O&M by capitalizing more labor and overhead. The test compares Evergy's plant additions
(FERC schedule 204) per retail customer with the peers', using the same index method as the peer comparison.

- **Test group:** distribution + general + intangible plant, where capitalized overhead and labor show up.
  Production and transmission additions are driven by large discrete projects and are shown for reference only.
- **Baseline:** 2014–2017 average (four years, because additions are lumpy).
- **Excess additions** = actual − (Evergy baseline per customer × peer median index × Evergy customers), summed
  over 2018–2022. This is an upper bound on shifted cost: capital growth also reflects grid investment unrelated
  to the merger.

### Did customers see the benefit?

Primary measure: **non-fuel revenue per customer** = total electric operating revenue (schedule 300) minus fuel,
purchased power, allowances and fuel-recovery entries (account 557, schedule 320), per retail customer. Fuel is
passed through at cost, so removing it isolates the part of the bill covering O&M, depreciation, return and taxes.
Secondary measure: all-in retail revenue per kWh. Both are indexed to 2016–17 and compared with the peer median,
with the same pre-merger fit check and placebo test as the cost comparison. The dollar gap shows how much less
Evergy's customers paid than on the peers' path; it also reflects the base-rate freeze and the peers' own rate
increases, so it isn't a measure of merger savings.

### Removed: depreciation-rate comparison

An earlier version compared composite depreciation rates (depreciation ÷ average plant) across the legacy
utilities. It was removed because composite ratios can't separate approved-rate differences from asset mix and
age, and showed no clear post-merger convergence.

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
the reduction. The peer comparison (method 4) is the strongest attribution test available from public data, but it
can't rule out Evergy-specific changes unrelated to the merger.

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
