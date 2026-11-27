# Evergy Merger Synergy Tracker

**Did the 2018 Westar Energy + Great Plains Energy merger deliver the savings it promised regulators?**

This project tests that question the way an integration management office (IMO) would: public cost data,
reconciled and checked, measured against public savings targets, and reported as an executive dashboard
with a RAID log.

> **Status:** the pipeline, checks, dashboard and RAID log are complete and tested. Real results are
> produced by `make all`, which downloads the public FERC data and writes `outputs/findings.md`.
> Until that has run, this memo describes the method, not the answer.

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
| 5. Harmonize fixed assets | Compares plant mix and implied depreciation rates across the legacy books and flags gaps | `src/synergy/fixed_assets.py` |
| 6. Report | Auto-writes the executive memo and charts; Streamlit dashboard for drill-down | `src/synergy/report.py`, `dashboard/app.py` |
| 7. Govern | RAID log rebuilt from Evergy's public integration updates | `raid/raid_log.csv` |

Full method and limitations: [`docs/methodology.md`](docs/methodology.md).

## What you get

- **`outputs/findings.md`:** the executive memo: cumulative and run-rate savings vs. target, where the savings
  came from by function, the Westar vs. Great Plains split, fixed-asset gaps, and data-quality results.
  Every number is computed, so it refreshes when the data does.
- **Dashboard** (`make dashboard`): summary KPIs, target vs. implied tracker, savings by function,
  depreciation-rate harmonization, data-quality log, RAID log, and sources.
- **CSV outputs:** `synergy_by_year.csv`, `synergy_by_function.csv`, `harmonization_gaps.csv`,
  `data_quality_log.csv` and more, ready for Excel or Power BI.

## Run it

```bash
git clone https://github.com/psodj/evergy-merger-synergy-tracker.git
cd evergy-merger-synergy-tracker
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

make all          # download four PUDL tables (cached after the first run) and analyze
make dashboard    # open the dashboard at http://localhost:8501
make test         # run the tests
```

No `make` on Windows? Use `python -m synergy all` and `streamlit run dashboard/app.py`.

`make demo` runs everything on a **synthetic** fixture (fake utilities, watermarked outputs, separate
folders). It exists only to test the code.

## Design choices worth knowing

- **Three counterfactuals, not one.** There's no observed "no-merger" Evergy, so the memo reports a range
  (CPI-adjusted baseline, CPI and customer-adjusted baseline, pre-merger trend) and says when the verdict
  depends on the method.
- **Confounders are called out, not credited.** Great Plains Energy's 2017 plant retirements were outside the
  merger plan, so production savings are treated as an upper bound; T&D, customer and A&G are the cleaner read.
- **Data issues are logged, not fixed.** FERC Form 1 gets little quality control at the source. The log shows
  where the numbers can and can't be trusted.
- **Every target is sourced.** `config/targets.yaml` carries the filing and URL for each figure.

## Repo map

```
config/      settings.yaml (utilities, baseline, thresholds, CPI) · targets.yaml (public targets + sources)
src/synergy/ fetch · identify · quality · om · fixed_assets · report · charts · synthetic · pipeline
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
