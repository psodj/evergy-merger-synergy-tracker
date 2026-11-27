# Findings: Evergy merger synergy tracker

_Generated 2026-11-27 from PUDL release `stable` (FERC Form 1, report years 2012-2025)._

## Bottom line

- **Cumulative 2018-2022:** FERC filings imply non-fuel O&M savings of $1,130M-$1,542M (median method $1,355M) against a public NFOM target of $572M. The estimate **met or beat** the target under every method.
- **2022 run-rate:** implied savings of $453M vs. a target of $146M ($307M variance).
- **Where it came from (2022):** Production (non-fuel) $188M; Administrative & general $118M; Distribution $73M. Weakest: Sales ($-2M).
- **By legacy company (cumulative, median method):** Great Plains Energy side $885M; Westar Energy side $467M.

## Year by year

| Year | Actual NFOM | Counterfactual (CPI) | Implied savings (range) | Target | Variance (median vs target) |
|---|---:|---:|---:|---:|---:|
| 2016 | $1,602M | $1,611M | $2M to $27M | - | - |
| 2017 | $1,655M | $1,646M | $-9M to $19M | - | - |
| 2018 | $1,741M | $1,686M | $-56M to $-24M | $47M | $-76M |
| 2019 | $1,558M | $1,716M | $159M to $204M | $108M | $90M |
| 2020 | $1,451M | $1,738M | $287M to $355M | $133M | $211M |
| 2021 | $1,462M | $1,819M | $357M to $443M | $137M | $251M |
| 2022 | $1,511M | $1,965M | $383M to $563M | $146M | $307M |
| 2023 | $1,226M | $2,046M | $713M to $951M | - | - |
| 2024 | $1,379M | $2,106M | $604M to $879M | - | - |
| 2025 | $1,464M | $2,159M | $563M to $870M | - | - |

## Fixed-asset harmonization

- **2017:** 6 plant functions where implied depreciation rates differ by more than 50 bps across the legacy utilities.
  - Intangible: GMO / Evergy Missouri West 5.49% vs Westar / Evergy Kansas Central 17.64% (1,214 bps, $545M of plant)
  - General: GMO / Evergy Missouri West 2.37% vs KCP&L / Evergy Metro 5.68% (330 bps, $960M of plant)
  - Other production: KG&E / Evergy Kansas South 2.09% vs Westar / Evergy Kansas Central 4.24% (215 bps, $2,068M of plant)
  - Distribution: Westar / Evergy Kansas Central 2.02% vs GMO / Evergy Missouri West 2.90% (88 bps, $6,141M of plant)
- **2025:** 4 plant functions where implied depreciation rates differ by more than 50 bps across the legacy utilities.
  - General: GMO / Evergy Missouri West 2.97% vs Westar / Evergy Kansas Central 13.10% (1,013 bps, $2,239M of plant)
  - Intangible: KCP&L / Evergy Metro 0.37% vs Westar / Evergy Kansas Central 4.49% (412 bps, $879M of plant)
  - Steam production: Westar / Evergy Kansas Central 3.15% vs KG&E / Evergy Kansas South 4.69% (154 bps, $9,745M of plant)
  - Other production: Westar / Evergy Kansas Central 1.10% vs KG&E / Evergy Kansas South 2.33% (123 bps, $2,252M of plant)
- Each state commission sets the depreciation rates, so these gaps stay open until a depreciation study is filed in each jurisdiction. That makes them a long-running integration item, not a quick fix.

## Data quality

0 errors, 13 warnings and 19 informational flags. See `data_quality_log.csv`.

- `large_yoy_change`: 19
- `reconciliation`: 8
- `negative_value`: 5

## Read with care

- This is a top-down estimate. It can't separate merger savings from plant retirements, weather, storms or accounting reclassifications. Known confounders are listed in `config/targets.yaml`.
- The public target is gross savings. The company also reported costs to achieve (five-year net target $555M vs gross $627M).
- FERC Form 1 covers the regulated electric utilities only, not holding-company costs that weren't allocated to them.
