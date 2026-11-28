# Evergy Merger Synergy Tracker

When Westar Energy and Great Plains Energy merged into Evergy in 2018, they promised regulators $571.6M in
non-fuel O&M savings over five years. I wanted to see if that actually happened, using only public data.

I pulled the public cost data, checked it, compared it to the public savings targets, and put it all in a
dashboard with a RAID log.

## What I found

![Did Evergy deliver the merger savings it promised? Promised vs. estimated savings by year](outputs/charts/target_vs_implied.png)

Costs fell by more than they promised. From 2018 to 2022, non-fuel O&M came in $741M to $1,354M below what it
probably would have been without the merger. The middle estimate is $1,038M. The target was $572M, and all four
methods I used beat it. This is a top-down estimate though. It shows the cost cuts line up with the merger
plan. It doesn't prove the merger caused all of them.

Evergy also beat utilities that didn't merge. I compared it to 10 nearby utilities in SPP and MISO with no
merger. Measured against their cost trend, Evergy saved $873M. I also ran a placebo test where I treated each of
those utilities as if it had merged. Evergy came out first of 11, at +85% of its 2016-17 annual cost over the
five years. The others ranged from -68% to +36%. One thing to keep in mind is that Evergy was already drifting
about 1 point a year below the peers before the merger. So the peer number might be a little high.

It was a slow start. Costs actually went up about $20M in 2018. Evergy said severance from its voluntary exit
program hurt 2018, and that's probably part of it. I can't separate out transition costs or anything else from
that year. From 2019 on they beat the target every year. In 2022 the estimate is $362M against a $146M target.

If you leave out power production, the savings are still $491M. I'd call that the conservative number.
Great Plains retired some plants in 2017 that weren't part of the merger plan, so production is the least
reliable piece.

For a gut check, Evergy itself said it saved over $1B in operating costs in the first five years. That's a
broader number than non-fuel O&M, so it points the same direction but doesn't confirm my estimate.

![Evergy vs. utilities that didn't merge](outputs/charts/peer_index.png)

### The adjustments and how much they matter

The headline leaves out eight accounts. They're either pass-through charges, fuel recovery entries, or
accounting swings (details in the [methodology](docs/methodology.md)). Picking which accounts to leave out is a
judgment call, so here's what happens if you put them back (2018-2022 total, target $572M):

| Scenario | Low | Median | High |
|---|---:|---:|---:|
| All eight excluded (headline) | $741M | **$1,038M** | $1,354M |
| None excluded (as reported) | $800M | $1,259M | $1,548M |
| 557 kept in | $493M | $883M | $1,153M |
| 565 kept in | $724M | $925M | $1,204M |
| 565 + 566 kept in together | $901M | $1,228M | $1,477M |
| 926 pensions & benefits kept in | $729M | $1,086M | $1,503M |

The median beats the target in every case (full table in `outputs/exclusion_sensitivity.csv`). Most of the
exclusions actually lower the number. Two of them raise it. Account 557 adds $155M and account 565 by itself
adds $113M.

I checked 557 against FERC Form 1 page 232, which lists regulatory assets and where they get written off. It
holds fuel recovery entries. KCP&L deferred $47.2M under its Missouri fuel clause in 2016, and its 557 that year
was -$46M. In 2019 KCP&L wrote $30.7M back to 557. GMO wrote fuel and steam adjustments off to 557 in 2019 and
2020. One of the peers, Southwestern Public Service, wrote $310.4M of deferred fuel off to 557 in 2021, which
makes its non-fuel production cost go negative if you leave 557 in. You can rerun this with
`python -m synergy regassets`. That leaves 565 by itself as the one real judgment call.

What the data checks caught:

- Transmission charges of about $120-150M per utility moved from account 566 to 565 in 2020 and then back in
  2021. If you only adjust one of those accounts, you get a fake $240M "saving" in 2020. The
  `likely_reclassification` check flags this automatically.
- KCP&L's pensions and benefits (account 926) dropped about $90M in 2023 alone. That's most likely an accounting
  change. Some of 926 could be real headcount savings from the merger though, which is why the table shows it
  both ways.
- I left 2025 out. All four utilities fail the reconciliation checks that year. A&G totals are 7-13% higher than
  their parts, and Evergy Kansas Central has a 23% gap in production plant. I don't know yet if that's
  incomplete data or a change to the 2025 form. Every issue is listed in
  `outputs/data_quality_excluded_years.csv`.

### Two follow-up checks

I used the same peers for both.

- Did the savings just move to capital? I don't see it. Distribution, general and intangible plant is where
  capitalized labor and overhead would show up. Evergy's additions there were $260M below the peer path from
  2018 to 2022. Transmission additions were $1.19B above it, but that's usually big regional projects. The
  savings would only drop below target if more than 39% of that transmission spending was really O&M.
- Did customers see the benefit? It looks like it. I took revenue minus fuel and purchased power, per
  customer. Evergy tracked the peers within about 1 point a year from 2012 to 2017. After that it fell way
  behind. By 2022 Evergy was at 94 and the peers were at 121 (2016-17 = 100). The direction is pretty clear.
  The size isn't something I'd credit to the merger though. It's $3.2B over 2018-2022, about 3x the O&M
  savings, so it also reflects the rate freeze and peers raising rates for their own investments. OG&E also
  diverged almost as much without merging.

The full memo is in [`outputs/findings.md`](outputs/findings.md).

---

## The question

Westar Energy and Great Plains Energy (KCP&L) became Evergy on June 4, 2018. They told the Missouri PSC to expect
$627M in gross efficiencies over 2018-2022. $571.6M of that was non-fuel O&M, ramping up to $146.3M a year by 2022
([Integration Success Update to MPSC, June 2019](https://efis.psc.mo.gov/Document/Display/167283)).
Evergy later said it beat those targets.

Every utility files its costs with FERC every year, so you can check that from the outside.

## How it works

| Step | What it does | Where |
|---|---|---|
| 1. Pull | Downloads FERC Form 1 tables from [PUDL](https://catalyst.coop/pudl/) (free, cleaned up) | `src/synergy/fetch.py` |
| 2. Identify | Finds the four legacy utilities and follows them through name changes (Westar to Evergy Kansas Central, etc.) | `src/synergy/identify.py` |
| 3. Check | Logs duplicates, missing years and lines, totals that don't add up, and big swings | `src/synergy/quality.py` |
| 4. Track savings | Builds non-fuel O&M by FERC function and compares it to the no-merger estimates and the target | `src/synergy/om.py` |
| 5. Compare to peers | Compares Evergy's cost per customer to 10 nearby utilities that didn't merge, with a pre-merger fit check and a placebo test | `src/synergy/peers.py` |
| 6. Follow-up checks | Did savings move to capital? Did customers benefit? | `src/synergy/capital.py`, `src/synergy/bills.py` |
| 7. Report | Writes the memo and charts, plus a Streamlit dashboard | `src/synergy/report.py`, `dashboard/app.py` |
| 8. RAID log | Rebuilt from Evergy's public integration updates | `raid/raid_log.csv` |

The full method and limitations are in [`docs/methodology.md`](docs/methodology.md).

## What's in here

- `outputs/findings.md` is the memo. It covers savings vs. target, where the savings came from, the Westar vs.
  Great Plains split, the peer comparison, the two follow-up checks, and the data issues. Every number in it is
  calculated, so it updates when the data does.
- The dashboard (`make dashboard`) has tabs for the summary, savings tracker, peer comparison, capital shift,
  customer bills, savings by function, data quality, RAID log, and sources.
- The CSVs (`synergy_by_year.csv`, `peer_placebo.csv`, `capital_shift.csv`, `customer_bills.csv`,
  `data_quality_log.csv` and others) work in Excel or Power BI.

## Running it

```bash
git clone https://github.com/psodj/evergy-merger-synergy-tracker.git
cd evergy-merger-synergy-tracker
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

make run                    # rerun the analysis on the saved Evergy data (data/interim)
make all                    # or download the PUDL tables again first, then run
python -m synergy peers     # re-pull the peer utilities from the downloaded tables
python -m synergy regassets # pull FERC page 232 to check the account 557 exclusion
make dashboard              # open the dashboard at http://localhost:8501
make test                   # run the tests
```

No `make` on Windows? Use `python -m synergy all` and `streamlit run dashboard/app.py`.

`make demo` runs everything on fake test data (made-up utilities, watermarked charts, separate folders). It's
only there to test the code.

## Choices I made

- I used four no-merger estimates instead of one. There's no way to see what Evergy would have done without
  the merger, so I show a range: CPI-adjusted baseline, CPI and customer-adjusted baseline, the pre-merger
  trend, and the cost trend of peers that didn't merge.
- I didn't give the merger credit for things it didn't do. The 2017 plant retirements weren't part of the
  plan, so I treat production savings as an upper bound.
- I logged data problems instead of quietly fixing them. FERC Form 1 doesn't get much quality control, so the
  log shows where the numbers can and can't be trusted.
- Every target has a source. `config/targets.yaml` has the filing and link for each one.
- Account definitions follow the FERC Uniform System of Accounts
  ([18 CFR Part 101](https://www.ecfr.gov/current/title-18/chapter-I/subchapter-C/part-101)). When a utility
  books something differently than the definition says (like Evergy's account 566), the methodology points it out.
- Inflation uses CPI-U, which may have run hotter than utility costs did in 2021-23.

## Repo map

```
config/      settings.yaml (utilities, baseline, thresholds, CPI) · targets.yaml (targets + sources)
src/synergy/ fetch · identify · quality · om · peers · capital · bills · regassets · report · charts · synthetic · pipeline
dashboard/   Streamlit app
raid/        RAID log rebuilt from public filings
docs/        methodology
tests/       unit and end-to-end tests (fake data only)
outputs/     results (created by `make run`)
```

## Sources

- FERC Form 1 via Catalyst Cooperative's [Public Utility Data Liberation project (PUDL)](https://catalyst.coop/pudl/)
- Evergy, Integration Success Updates to the Missouri PSC: [Dec 2018](https://efis.psc.mo.gov/Document/Display/168128), [Jun 2019](https://efis.psc.mo.gov/Document/Display/167283)
- Kansas merger settlement terms: [Missouri PSC EFIS 106756](https://efis.psc.mo.gov/Document/Display/106756)
- Direct testimony of Darrin R. Ives, [KCC Docket 23-EKCE-775-RTS](https://sunflowerstatejournal.com/wp-content/uploads/2023/07/S202304251455548747.pdf)
- BLS CPI-U, [series CUUR0000SA0](https://data.bls.gov/timeseries/CUUR0000SA0)

Everything here is public data. I'm not affiliated with Evergy.
