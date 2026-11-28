"""Evidence check for the account 557 exclusion: FERC Form 1 page 232.

Page 232 ("Other Regulatory Assets", account 182.3) lists each regulatory asset with
the account its write-offs were charged to. If a utility defers fuel costs and
recovers them through account 557, page 232 shows a deferred-fuel line written off
to 557. That's how the exclusion was confirmed for SPS (2021 Form 1, line 8).

This module downloads PUDL's cleaned page-232 table, keeps the Evergy utilities and
SPS (as a known-answer check), and writes:

  outputs/reg_assets_page232.csv   every page-232 row for those utilities
  outputs/reg_assets_557.csv       rows charged to account 557 or describing fuel

PUDL's column names for this table aren't hard-coded: the account, description and
amount columns are found by name and printed, so a schema change is easy to spot.
"""

from __future__ import annotations

import re

import pandas as pd

from .config import Paths, load_settings
from .fetch import download

TABLE = "out_ferc1__yearly_other_regulatory_assets_sched232"
FUEL_PATTERN = r"fuel|purchased power|energy cost|ecr|fac\b|fuel adjust|uri|winter storm"


def _find(cols, *keys):
    return [c for c in cols if any(k in c.lower() for k in keys)]


def run(paths: Paths, force: bool = False) -> pd.DataFrame:
    settings = load_settings()
    p = settings["pudl"]
    url = f"{p['base_url']}/{p['release']}/{TABLE}.parquet"
    raw = download(url, paths.raw / f"{TABLE}.parquet", force)
    df = pd.read_parquet(raw)
    print(f"  {TABLE}: {len(df):,} rows; columns:\n    " + ", ".join(df.columns))

    ev = pd.read_csv(paths.interim / "utility_identification.csv")[["utility_id_ferc1", "company"]]
    keep = ev.drop_duplicates()
    peers_file = paths.interim / "peers_identification.csv"
    if peers_file.exists():
        pe = pd.read_csv(peers_file)
        keep = pd.concat([keep, pe.loc[pe["company"] == "sps", ["utility_id_ferc1", "company"]]]).drop_duplicates()
    df = df.merge(keep, on="utility_id_ferc1", how="inner")

    acct_cols = _find(df.columns, "account")
    desc_cols = [c for c in _find(df.columns, "description", "purpose", "descr")
                 if not pd.api.types.is_numeric_dtype(df[c])]
    print(f"  account columns: {acct_cols}\n  description columns: {desc_cols}")

    acct_hit = pd.Series(False, index=df.index)
    for c in acct_cols:
        acct_hit |= df[c].astype(str).str.contains(r"\b557\b", regex=True, na=False)
    desc_hit = pd.Series(False, index=df.index)
    for c in desc_cols:
        desc_hit |= df[c].astype(str).str.contains(FUEL_PATTERN, case=False, regex=True, na=False)
    df["charged_to_557"] = acct_hit
    df["fuel_description"] = desc_hit

    o = paths.output_dir
    df.sort_values(["company", "report_year"]).to_csv(o / "reg_assets_page232.csv", index=False)
    hits = df[acct_hit | desc_hit].sort_values(["company", "report_year"])
    hits.to_csv(o / "reg_assets_557.csv", index=False)

    # Known-answer check: SPS 2021 deferred fuel written off to 557 ($310.4M on the filed form)
    sps = hits[(hits["company"] == "sps") & (hits["report_year"] == 2021) & hits["charged_to_557"]]
    num = [c for c in sps.columns if re.search(r"(written|decrease|credit|amount)", c.lower())
           and pd.api.types.is_numeric_dtype(sps[c])]
    if len(sps):
        vals = {c: round(float(sps[c].abs().max()) / 1e6, 1) for c in num}
        print(f"  check: SPS 2021 rows charged to 557 found; largest amounts ($M) by column: {vals} "
              "(filed form shows $310.4M written off)")
    else:
        print("  check: SPS 2021 row charged to 557 NOT found; review the column detection above.")

    ev_hits = hits[hits["company"] != "sps"]
    print(f"  Evergy utilities: {int(ev_hits['charged_to_557'].sum())} rows charged to 557, "
          f"{int(ev_hits['fuel_description'].sum())} rows with fuel-related descriptions "
          f"(years {sorted(ev_hits['report_year'].unique().tolist())})")
    return hits
