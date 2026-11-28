"""Download the PUDL FERC Form 1 tables and keep only the Evergy utilities.

PUDL (Catalyst Cooperative's Public Utility Data Liberation project) publishes
each cleaned table as a free Parquet file in a public AWS S3 bucket:
https://docs.catalyst.coop/pudl/en/stable/data_access.html
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import requests

from .config import Paths, load_settings
from .identify import identify_utilities


def table_url(settings: dict, table: str) -> str:
    p = settings["pudl"]
    return f"{p['base_url']}/{p['release']}/{table}.parquet"


def download(url: str, dest: Path, force: bool = False) -> Path:
    if dest.exists() and not force:
        print(f"  cached  {dest.name}")
        return dest
    print(f"  fetch   {url}")
    tmp = dest.with_suffix(".part")
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        total = int(r.headers.get("content-length", 0))
        done = 0
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(chunk_size=1 << 20):
                f.write(chunk)
                done += len(chunk)
                if total:
                    sys.stdout.write(f"\r          {done / total:6.1%} of {total / 1e6:,.0f} MB")
                    sys.stdout.flush()
        if total:
            print()
    tmp.rename(dest)
    return dest


def fetch_all(paths: Paths, force: bool = False) -> None:
    """Download each configured table to data/raw/ (full national table)."""
    settings = load_settings()
    print(f"PUDL release: {settings['pudl']['release']}")
    for key, table in settings["pudl"]["tables"].items():
        download(table_url(settings, table), paths.raw / f"{table}.parquet", force)


def extract_evergy(paths: Paths) -> pd.DataFrame:
    """Filter each raw table to the Evergy legacy utilities -> data/interim/.

    Returns the utility identification table (also saved) so the match can
    be audited: every FERC respondent ID, every name it filed under, and
    the legacy company it was assigned to.
    """
    settings = load_settings()
    tables = settings["pudl"]["tables"]
    om_raw = pd.read_parquet(
        paths.raw / f"{tables['om']}.parquet",
        columns=["report_year", "utility_id_ferc1", "utility_name_ferc1"],
    )
    ids = identify_utilities(om_raw, settings["utilities"])
    ids.to_csv(paths.interim / "utility_identification.csv", index=False)
    missing = set(settings["utilities"]) - set(ids["company"])
    if missing:
        print(f"WARNING: no FERC filings matched {sorted(missing)}. Check the name patterns in "
              "config/settings.yaml against data/interim/utility_identification.csv.")
    keep = ids[["utility_id_ferc1", "company", "legacy_parent"]].drop_duplicates()

    for key, table in tables.items():
        df = pd.read_parquet(paths.raw / f"{table}.parquet")
        df = df[df["utility_id_ferc1"].isin(keep["utility_id_ferc1"])]
        df = df.merge(keep, on="utility_id_ferc1", how="left")
        df.to_parquet(paths.interim / f"{key}.parquet", index=False)
        print(f"  {key:<13} {len(df):>7,} rows for Evergy utilities")
    return ids


def extract_peers(paths: Paths) -> pd.DataFrame | None:
    """Filter the raw O&M and revenue tables to the peer utilities -> data/interim/peers_*.parquet."""
    settings = load_settings()
    peers = settings.get("peers") or {}
    if not peers:
        return None
    tables = settings["pudl"]["tables"]
    om_raw = pd.read_parquet(
        paths.raw / f"{tables['om']}.parquet",
        columns=["report_year", "utility_id_ferc1", "utility_name_ferc1"],
    )
    ids = identify_utilities(om_raw, peers)
    evergy_ids = set()
    ev_file = paths.interim / "utility_identification.csv"
    if ev_file.exists():
        evergy_ids = set(pd.read_csv(ev_file)["utility_id_ferc1"])
    if evergy_ids & set(ids["utility_id_ferc1"]):
        raise ValueError("A peer pattern matched an Evergy utility. Fix config/settings.yaml peers.")
    ids.to_csv(paths.interim / "peers_identification.csv", index=False)
    missing = set(peers) - set(ids["company"])
    if missing:
        print(f"WARNING: no FERC filings matched peers {sorted(missing)}.")
    keep = ids[["utility_id_ferc1", "company"]].drop_duplicates()
    for key in ("om", "revenue", "plant"):
        df = pd.read_parquet(paths.raw / f"{tables[key]}.parquet")
        df = df[df["utility_id_ferc1"].isin(keep["utility_id_ferc1"])].merge(keep, on="utility_id_ferc1")
        df.to_parquet(paths.interim / f"peers_{key}.parquet", index=False)
        print(f"  peers_{key:<8} {len(df):>7,} rows for {df['company'].nunique()} peer utilities")
    return ids
