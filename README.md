# Evergy Merger Synergy Tracker

**Did the 2018 Westar Energy + Great Plains Energy merger deliver the savings it promised regulators?**

This project tests that question the way an integration management office (IMO) would: public cost data,
reconciled and checked, measured against public savings targets, and reported as an executive dashboard
with a RAID log.

## Results at a glance

![Did Evergy deliver the merger savings it promised? Promised vs. estimated savings by year](outputs/charts/target_vs_implied.png)

- **Costs fell by more than the promised amount.** Over 2018–2022, non-fuel O&M came in **$741M–$1,354M**
  below the estimated no-merger path (median **$1,038M**), against a public savings target of **$572M**. All
  four counterfactual methods clear the target. This is a top-down estimate: it shows cost reductions
  *consistent with* the merger plan, not proof the merger caused all of them.
- **Evergy beat utilities that didn't merge.** Measured against the cost trend of 10 nearby SPP/MISO utilities
  with no merger, Evergy's savings come to **$873M**. In a placebo test that treats each peer as if it had
  merged, Evergy's result (+85% of its 2016–17 annual cost, cumulatively) ranks **1st of 11**; the peers range
  from −68% to +36%. One caveat: Evergy was already drifting about 1 point a year below the peers before the
  merger, so the peer estimate may be somewhat high.
- **Slow start, strong finish.** Costs *rose* about $20M in 2018. Evergy reported that severance from its
  voluntary exit program pushed 2018 net savings below target, which is likely part of the explanation;
  transition costs and other 2018 effects aren't separated here. Savings beat the target from 2019; the 2022
  median is **$362M** vs. a **$146M** target.
- **Conservative read:** excluding power production (where plant retirements outside the merger plan muddy
  the picture), transmission, distribution, customer and A&G functions alone show **$491M**.
- **Cross-check:** Evergy said it saved more than $1B in operating costs over the first five years. That's a
  broader measure than non-fuel O&M, so it supports the direction of this estimate rather than confirming it.

![Evergy vs. utilities that didn't merge](outputs/charts/peer_index.png)

### The adjustments, and how much they matter

The headline removes eight accounts that are pass-through charges, fuel-recovery adjustments or accounting
swings (see [methodology](docs/methodology.md)). Those are judgment calls, so here is what happens without them
(cumulative 2018–2022, target $572M):

| Scenario | Low | Median | High |
|---|---:|---:|---:|
| All eight excluded (headline) | $741M | **$1,038M** | $1,354M |
| None excluded (as reported) | $800M | $1,259M | $1,548M |
| 557 kept in | $493M | $883M | $1,153M |
| 565 kept in | $724M | $925M | $1,204M |
| 565 + 566 kept in together | $901M | $1,228M | $1,477M |
| 926 pensions & benefits kept in | $729M | $1,086M | $1,503M |

The median beats the target in every scenario tested (full table: `outputs/exclusion_sensitivity.csv`). Most
exclusions *lower* the estimate. Two raise it: **account 557** (+$155M), now confirmed as fuel-recovery
accounting, and **account 565 alone** (+$113M), the remaining judgment call. Account 557 is excluded because it holds fuel-recovery entries, confirmed on FERC Form 1 page 232 (regulatory assets): KCP&L deferred $47.2M under its Missouri fuel clause in 2016 (its 557 that year: −$46M) and wrote $30.7M back to 557 in 2019; GMO wrote fuel and steam adjustments off to 557 in 2019–20; and Southwestern Public Service, a peer, wrote $310.4M of deferred fuel off to 557 in 2021 (its non-fuel production cost goes *negative* with 557 included). Run `python -m synergy regassets` to reproduce. With 557 kept in, the placebo test is distorted by the SPS data and Evergy ranks 2nd of 11.

What the data-integrity checks caught:

- **Account switch:** ~$120–150M per utility of transmission charges moved from account 566 to 565 in 2020
  and back in 2021. Adjusting only one of the two accounts would create a false one-year "saving" of
  ~$240M. The `likely_reclassification` check flags these automatically.
- **Pension accounting:** KCP&L's employee pensions & benefits (account 926) fell ~$90M in 2023 alone, most
  likely an accounting change. Some 926 movement could reflect real merger headcount savings, which is why the
  table shows the result with it kept in.
- **2025 left out:** all four utilities' 2025 data fail reconciliation (A&G totals 7–13% above their parts at
  every utility, a 23% production-plant gap at Evergy Kansas Central). Whether that's incomplete data or a
  change in the 2025 form structure is unresolved; every failure is listed in
  `outputs/data_quality_excluded_years.csv`.

### Two follow-up checks (vs. the same peers)

- **Did the savings move to capital? No sign of it.** Evergy's distribution, general and intangible plant
  additions (where capitalized overhead and labor show up) were $260M *below* the peer path over 2018–22.
  Transmission additions ran $1.19B above it, which is usually driven by regional projects; savings stay above
  target unless more than 39% of that were relabeled O&M.
- **Did customers see the benefit? Directionally, yes.** Non-fuel revenue per customer (revenue minus fuel
  and purchased power) tracked the peers within ~1 point a year from 2012 to 2017, then fell well behind: by
  2022, Evergy 94 vs. peer median 121 (2016–17 = 100). The direction is clear, but the size ($3.2B over
  2018–22, about 3x the O&M saving) can't be attributed to the merger: it also reflects the base-rate freeze
  and peers raising rates for new investment. In a placebo test, OG&E saw almost as large a divergence
  without merging.

Full memo: [`outputs/findings.md`](outputs/findings.md).

---

## The question

When Westar Energy and Great Plains Energy (KCP&L) combined to form **Evergy** on June 4, 2018, the companies
told the Missouri PSC to expect **$627M of gross efficiencies over 2018-2022**, of which **$571.6M was non-fuel
O&M**, ramping to **$146.3M a year by 2022**
([Integration Success Update to MPSC, June 2019](https://efis.psc.mo.gov/Document/Display/167283)).
Evergy later said it had beaten those targets.

Every utility files its costs with FERC every year. So the claim can be checked from the outside.

## Approach

| Step | What it does | Where |
|---|---|---|
| 1. Pull | Downloads FERC Form 1 tables from [PUDL](https://catalyst.coop/pudl/) (free, cleaned) | `src/synergy/fetch.py` |
| 2. Identify | Finds the four legacy utilities and follows them through renames (Westar → Evergy Kansas Central, etc.) | `src/synergy/identify.py` |
| 3. Check | Logs duplicate keys, missing years and lines, totals that don't add up, and outlier swings | `src/synergy/quality.py` |
| 4. Track synergies | Builds non-fuel O&M by FERC function and compares it to three no-merger counterfactuals and to the public target | `src/synergy/om.py` |
| 4b. Compare with peers | Indexes Evergy's cost per customer against 10 nearby utilities that didn't merge; pre-merger fit check and placebo test | `src/synergy/peers.py` |
| 5. Follow-up checks | Did savings move to capital (plant additions vs. peers)? Did customers benefit (retail prices vs. peers)? | `src/synergy/capital.py`, `src/synergy/bills.py` |
| 6. Report | Auto-writes the executive memo and charts; Streamlit dashboard for drill-down | `src/synergy/report.py`, `dashboard/app.py` |
| 7. Govern | RAID log rebuilt from Evergy's public integration updates | `raid/raid_log.csv` |

Full method and limitations: [`docs/methodology.md`](docs/methodology.md).

## What you get

- **`outputs/findings.md`:** the executive memo: cumulative and run-rate savings vs. target, where the savings
  came from by function, the Westar vs. Great Plains split, the peer comparison, the capital-shift and customer-bills checks, and
  data-quality results.
  Every number is computed, so it refreshes when the data does.
- **Dashboard** (`make dashboard`): summary KPIs, target vs. implied tracker, peer comparison, capital shift,
  customer bills, savings by function, data-quality log, RAID log, and sources.
- **CSV outputs:** `synergy_by_year.csv`, `peer_placebo.csv`, `capital_shift.csv`, `customer_bills.csv`,
  `data_quality_log.csv` and more, ready for Excel or Power BI.

## Run it

```bash
git clone https://github.com/psodj/evergy-merger-synergy-tracker.git
cd evergy-merger-synergy-tracker
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

make run          # re-run the analysis on the committed Evergy extract (data/interim)
make all          # or: re-download the PUDL tables first, then run
python -m synergy peers   # re-extract the peer utilities from downloaded tables
make dashboard    # open the dashboard at http://localhost:8501
make test         # run the tests
```

No `make` on Windows? Use `python -m synergy all` and `streamlit run dashboard/app.py`.

`make demo` runs everything on a **synthetic** fixture (fake utilities, watermarked outputs, separate
folders). It exists only to test the code.

## Design choices worth knowing

- **Four counterfactuals, not one.** There's no observed "no-merger" Evergy, so the memo reports a range
  (CPI-adjusted baseline, CPI and customer-adjusted baseline, pre-merger trend, and the cost trend of peer
  utilities that didn't merge) and says when the verdict depends on the method.
- **Confounders are called out, not credited.** Great Plains Energy's 2017 plant retirements were outside the
  merger plan, so production savings are treated as an upper bound; T&D, customer and A&G are the cleaner read.
- **Data issues are logged, not fixed.** FERC Form 1 gets little quality control at the source. The log shows
  where the numbers can and can't be trusted.
- **Every target is sourced.** `config/targets.yaml` carries the filing and URL for each figure.
- **Account definitions follow the FERC Uniform System of Accounts**
  ([18 CFR Part 101](https://www.ecfr.gov/current/title-18/chapter-I/subchapter-C/part-101)). Where a utility's
  booking departs from the definition (Evergy's account 566), the methodology says so.
- **Inflation** is measured with CPI-U, which may have run hotter than utility cost inflation in 2021–23.

## Repo map

```
config/      settings.yaml (utilities, baseline, thresholds, CPI) · targets.yaml (public targets + sources)
src/synergy/ fetch · identify · quality · om · peers · capital · bills · report · charts · synthetic · pipeline
dashboard/   Streamlit app
raid/        RAID log rebuilt from public filings
docs/        methodology
tests/       unit + end-to-end tests (synthetic data only)
outputs/     generated results (created by `make run`)
```

## Sources

- FERC Form 1 via Catalyst Cooperative's [Public Utility Data Liberation project (PUDL)](https://catalyst.coop/pudl/)
- Evergy, Integration Success Updates to the Missouri PSC: [Dec 2018](https://efis.psc.mo.gov/Document/Display/168128), [Jun 2019](https://efis.psc.mo.gov/Document/Display/167283)
- Kansas merger settlement terms: [Missouri PSC EFIS 106756](https://efis.psc.mo.gov/Document/Display/106756)
- Direct testimony of Darrin R. Ives, [KCC Docket 23-EKCE-775-RTS](https://sunflowerstatejournal.com/wp-content/uploads/2023/07/S202304251455548747.pdf)
- BLS CPI-U, [series CUUR0000SA0](https://data.bls.gov/timeseries/CUUR0000SA0)

All data used is public. This project isn't affiliated with Evergy.
