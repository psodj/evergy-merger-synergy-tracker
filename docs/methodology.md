# Methodology

This is how the numbers get built, what I adjusted and why, and where the limits are.

## 1. Data

| What | Source | Table (PUDL) |
|---|---|---|
| O&M expense by FERC account | FERC Form 1, schedule 320 | `out_ferc1__yearly_operating_expenses_sched320` |
| Revenue and retail customers | FERC Form 1, schedule 300 | `out_ferc1__yearly_operating_revenues_sched300` |
| Plant in service and additions | FERC Form 1, schedule 204 | `out_ferc1__yearly_plant_in_service_sched204` |
| Regulatory assets (for the 557 check) | FERC Form 1, page 232 | `out_ferc1__yearly_other_regulatory_assets_sched232` |
| Merger savings targets | Evergy's integration updates to the Missouri PSC | `config/targets.yaml` |
| Inflation | BLS CPI-U annual average (CUUR0000SA0) | `config/settings.yaml` |

PUDL is Catalyst Cooperative's free, cleaned up version of FERC Form 1. It lines up the old pre-2021 filings with
the newer XBRL filings, so I can use one series for the whole period. I checked the CPI figures against BLS in
November 2026.

## 2. Which utilities

There are four legacy utilities. The code matches them by name in any year, then follows the FERC ID through
name changes.

| Key | Legacy parent | Pre-merger name | Current name |
|---|---|---|---|
| `westar` | Westar Energy | Westar Energy (KPL) | Evergy Kansas Central |
| `kge` | Westar Energy | Kansas Gas and Electric | Evergy Kansas South |
| `kcpl` | Great Plains Energy | Kansas City Power & Light | Evergy Metro |
| `gmo` | Great Plains Energy | KCP&L Greater Missouri Operations | Evergy Missouri West |

`data/interim/utility_identification.csv` lists every ID and name that matched, so you can check it.

## 3. Non-fuel O&M (NFOM)

The target was stated in non-fuel O&M, so that's what I measure.

NFOM = production + transmission + regional market + distribution + customer accounts + customer service +
sales + A&G, minus fuel (accounts 501, 518, 547), purchased power (555) and emission allowances (509).

### Adjusted view

The headline uses an adjusted version that also leaves out accounts that are passed through to customers or
swing for reasons that have nothing to do with merger savings. The list is in `config/settings.yaml` under
`analysis.adjusted_exclusions`.

| Account (18 CFR Part 101) | Why I took it out |
|---|---|
| 565 Transmission of electricity by others | Payments to other companies for moving the utility's power. |
| 566 Miscellaneous transmission expenses | By definition this is map and record work, transmission office costs and other transmission costs. Evergy books $226-383M a year here though, about 70% of its transmission O&M. About $120-150M per utility also moved from 566 to 565 in 2020 and back in 2021. So I treat it as the same pool of regional transmission charges as 565. |
| 561.4 Scheduling, system control and dispatch | Billed by the regional transmission organization (RTO). |
| 561.8 Reliability planning and standards | Billed by the regional transmission provider. |
| 575.1-575.8 Regional market expenses | Market administration costs, including RTO billings (575.7). Reported as zero starting in 2021. |
| 557 Other power supply expenses | Fuel recovery entries. I confirmed this on FERC Form 1 page 232 (`python -m synergy regassets` writes `outputs/reg_assets_557.csv`). KCP&L's Missouri fuel adjustment clause deferred $47.2M in 2016, when its 557 was -$46M, and wrote $30.7M off to 557 in 2019, when its 557 was +$32M. GMO wrote fuel and steam adjustments off to 557 in 2019 ($24.3M) and 2020 ($10.8M). The 2016 KCP&L row doesn't name the account, so that match is based on the amount. For SPS, one of the peers, the 2021 line "RA Deferred Electric Fuel ST" shows $456.5M deferred and $310.4M written off to 557. Leaving 557 out raises Evergy's headline by about $155M. |
| 908 Customer assistance expenses | Customer programs like energy efficiency, which are recovered through riders. |
| 926 Employee pensions and benefits | Pension accounting swings, like KCP&L's 926 dropping about $90M in 2023. Regulatory accounting also runs through 926. SPS's 2021 page 232 shows a pension regulatory asset written off to 926. |

Source: [18 CFR Part 101, Uniform System of Accounts](https://www.ecfr.gov/current/title-18/chapter-I/subchapter-C/part-101).

The unadjusted view is saved in the `*_reported.csv` files and you can switch to it in the dashboard.

## 4. What would costs have been without the merger?

You can't see what Evergy would have spent without the merger, so I estimate it four ways and show the range.
The headline is the median of the four. I leave 2018 out of the baseline because the merger closed on June 4, 2018.

1. **cpi_flat:** the 2016-17 average NFOM, grown with inflation (CPI-U).
2. **cpi_per_customer:** the 2016-17 NFOM per customer, times actual customers, grown with inflation. This
   accounts for customer growth.
3. **pre_trend:** a straight line through 2012-2017 NFOM, extended forward.
4. **peer_index:** Evergy's 2016-17 cost per customer, times the median cost per customer trend of utilities
   that didn't merge, times Evergy's actual customers. This is the only one that accounts for things happening
   across the whole industry.

Implied savings = estimate minus actual. Variance = the median implied savings minus the target.

### Peer utilities

I used 10 vertically integrated utilities in the same regional markets (SPP and MISO) that had no merger or
acquisition from 2016 to 2024: OG&E, PSO, SWEPCO, SPS, Ameren Missouri, Interstate Power & Light, Wisconsin Power
& Light, MidAmerican, NSP-Minnesota and Entergy Arkansas. The list and the reasons are in `config/settings.yaml`.
Each peer gets the same adjustments as Evergy. Then I divide by its retail customers and index it to its own
2016-17 average. The peer index is the median of the peers, and a year needs at least 5 peers reporting.

There are two checks on whether the peers are a fair comparison.

- **Pre-merger fit:** how closely Evergy tracked the peer median from 2012 to 2017. If they didn't move together
  before the merger, the comparison doesn't mean much.
- **Placebo test:** I treat each peer as if it merged and measure it against the other peers. If Evergy's
  savings (as a % of its 2016-17 cost) are way outside the peers' results, it's probably not just normal
  differences between utilities. Peers that ran their own cost cutting will show up here too, and that's the
  point. It shows how much a utility can cut without merging.

The peers also cut costs and retired plants. So this method only gives the merger credit for savings beyond
what similar utilities got on their own. That makes it the strictest test.

## 5. Follow-up checks

### Did the savings move to capital?

A utility can make O&M look lower by capitalizing more labor and overhead. To check, I compare Evergy's plant
additions (FERC schedule 204) per customer to the peers', the same way as the peer comparison.

- I focus on distribution, general and intangible plant, since that's where capitalized labor and overhead show
  up. Production and transmission are driven by big one-off projects, so I only show them for reference.
- The baseline is the 2014-2017 average. I used four years because additions are lumpy.
- Excess additions = actual minus (Evergy's baseline per customer x the peer index x Evergy's customers), added
  up over 2018-2022. That's an upper bound on how much cost could have shifted, since capital also grows for
  reasons unrelated to the merger.

### Did customers see the benefit?

The main measure is non-fuel revenue per customer. That's total electric revenue (schedule 300) minus fuel,
purchased power, allowances and fuel recovery entries (account 557, schedule 320), divided by retail customers.
Fuel is passed through at cost, so taking it out leaves the part of the bill that pays for O&M, depreciation,
return and taxes. I also show the all-in retail price per kWh. Both are indexed to 2016-17 and compared to the
peer median, with the same fit check and placebo test as above. The dollar gap shows how much less Evergy's
customers paid compared to the peers' path. It also reflects the rate freeze and the peers' own rate increases,
so it's not a measure of merger savings.

### What I removed

An earlier version compared depreciation rates (depreciation divided by average plant) across the four
utilities. I took it out because those ratios can't tell real rate differences apart from asset mix and age, and
I didn't see the gaps closing after the merger.

## 6. Data checks

| Check | What it catches |
|---|---|
| `duplicate_key` | the same line reported twice for a utility and year |
| `missing_year` | a utility missing a year that the others have |
| `missing_line` | a required O&M function that wasn't reported |
| `reconciliation` | a total that doesn't equal its parts (A&G, production, production plant) |
| `negative_value` | a function total that's negative |
| `large_yoy_change` | a function moving more than 40% in a year, which is often a reclassification and not a real change |
| `likely_reclassification` | two accounts moving opposite directions by similar amounts (at least $20M, within 25% of each other) in the same year |

Problems get logged. I don't quietly fix them.

## 7. Limitations

The estimate shows non-fuel O&M fell well below several no-merger estimates, by amounts that line up with the
merger plan. It doesn't prove the merger caused all of it. The peer comparison is the best test I can do with
public data, but it can't rule out things that were specific to Evergy and had nothing to do with the merger.

- **Attribution:** a top-down approach can't separate merger savings from plant retirements, storms, weather or
  accounting changes. Great Plains retired plants in 2017 that weren't part of the merger plan, so production
  savings are an upper bound. Transmission, distribution, customer and A&G are a cleaner read.
- **Gross vs. net:** the target is gross savings. Costs to achieve the merger can't be pulled out of FERC Form 1
  on their own.
- **Scope:** FERC Form 1 only covers the regulated utilities. Holding company costs only show up if they were
  allocated down to the utilities.
- **Inflation:** CPI-U is a general price index. Utility labor and materials costs can run above or below it,
  especially in 2021-23.
