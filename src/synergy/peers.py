"""Peer comparison: the fourth counterfactual.

Idea: if Evergy hadn't merged, its cost per customer would have moved like that of
similar utilities that didn't merge. That controls for industry-wide changes
(technology, wages, storms, regional market costs) that the CPI and trend methods
can't see.

  1. For each peer, build non-fuel O&M with the same adjustments as Evergy, divide by
     retail customers, and index to its own 2016-17 average (= 1.00).
  2. Peer index for a year = median of the peers' indexes.
  3. peer_index counterfactual = Evergy's 2016-17 cost per customer
                                 x peer index x Evergy's actual customers.

Two credibility checks:
  * Pre-merger trend check: before 2018, did Evergy's index track the peers'? If not,
    the peers are a poor stand-in.
  * Placebo test: run the same calculation pretending each peer was the "merged"
    utility, measured against the other peers. If Evergy's savings sit far outside the
    peers' placebo results, the gap is unlikely to be ordinary utility-to-utility noise.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import om


def peer_nfom(peer_wide: pd.DataFrame, exclusions: dict | None) -> pd.Series:
    """Adjusted NFOM by (company, report_year), $ millions."""
    f = om.function_om(peer_wide, exclusions)
    f = f[f["company"] != "evergy_total"]
    return f.groupby(["company", "report_year"])["musd"].sum()


def peer_customers(peer_rev: pd.DataFrame) -> pd.Series:
    c = om.customers(peer_rev)
    c = c[c["company"] != "evergy_total"]
    return c.set_index(["company", "report_year"])["customers"]


def per_customer_index(nfom: pd.Series, cust: pd.Series, base_years: list[int]) -> pd.DataFrame:
    """Rows = company, columns = year. Nominal NFOM per customer / its baseline average."""
    pc = (nfom * 1e6 / cust.reindex(nfom.index)).unstack("report_year")
    base = pc[[y for y in base_years if y in pc]].mean(axis=1)
    idx = pc.div(base.where(base > 0), axis=0)
    return idx


def peer_median_index(idx: pd.DataFrame, min_peers: int) -> pd.DataFrame:
    """Per year: median, quartiles and count of peer indexes."""
    out = pd.DataFrame({
        "peer_median": idx.median(), "peer_p25": idx.quantile(0.25),
        "peer_p75": idx.quantile(0.75), "n_peers": idx.notna().sum(),
    })
    out.loc[out["n_peers"] < min_peers, ["peer_median", "peer_p25", "peer_p75"]] = np.nan
    out.index.name = "report_year"
    return out


def peer_index(peer_wide, peer_cust, exclusions, settings) -> pd.Series:
    """Median peer index by year (the input to the peer_index counterfactual)."""
    base = settings["analysis"]["baseline_years"]
    mn = settings.get("peer_settings", {}).get("min_peers_per_year", 5)
    idx = per_customer_index(peer_nfom(peer_wide, exclusions), peer_cust, base)
    return peer_median_index(idx, mn)["peer_median"]


def evergy_index(fom: pd.DataFrame, cust: pd.DataFrame, base_years) -> pd.Series:
    n = fom[fom["company"] == "evergy_total"].groupby("report_year")["musd"].sum()
    c = cust[cust["company"] == "evergy_total"].set_index("report_year")["customers"]
    pc = n * 1e6 / c.reindex(n.index)
    return pc / pc[[y for y in base_years if y in pc]].mean()


def trend_check(ev_idx: pd.Series, peer_med: pd.Series, settings) -> dict:
    """Pre-merger fit between Evergy's index and the peer median."""
    a = settings["analysis"]
    pre = [y for y in range(a["first_year"], max(a["baseline_years"]) + 1)
           if y in ev_idx.index and y in peer_med.index and pd.notna(peer_med.get(y))]
    gap = (ev_idx[pre] - peer_med[pre])
    slope = float(np.polyfit(pre, gap.values, 1)[0]) if len(pre) >= 3 else np.nan
    return {
        "years": f"{min(pre)}-{max(pre)}" if pre else "",
        "mean_abs_gap_pct": float(gap.abs().mean() * 100) if pre else np.nan,
        "max_abs_gap_pct": float(gap.abs().max() * 100) if pre else np.nan,
        "gap_slope_pct_per_year": slope * 100,
    }


def _implied(nfom: pd.Series, cust: pd.Series, index: pd.Series, settings) -> tuple[float, float]:
    """Cumulative implied savings over the target years, $M and % of baseline NFOM."""
    a = settings["analysis"]
    base, ty = a["baseline_years"], a["target_years"]
    pc_base = np.mean([nfom[y] * 1e6 / cust[y] for y in base])
    cf = pd.Series({y: pc_base * index.get(y, np.nan) * cust.get(y, np.nan) / 1e6 for y in ty})
    act = nfom.reindex(ty)
    if cf.isna().any() or act.isna().any():
        return np.nan, np.nan
    implied = float((cf - act).sum())
    return implied, implied / float(np.mean([nfom[y] for y in base])) * 100


def placebo(peer_wide, peer_cust, exclusions, settings, fom, cust, labels: dict) -> pd.DataFrame:
    """Each peer treated as if it had merged, measured against the other peers."""
    base = settings["analysis"]["baseline_years"]
    mn = max(3, settings.get("peer_settings", {}).get("min_peers_per_year", 5) - 1)
    pn = peer_nfom(peer_wide, exclusions)
    idx = per_customer_index(pn, peer_cust, base)
    rows = []
    for p in idx.index:
        others = peer_median_index(idx.drop(index=p), mn)["peer_median"]
        n = pn.xs(p, level="company")
        c = peer_cust.xs(p, level="company")
        try:
            musd, pct = _implied(n, c, others, settings)
        except (KeyError, ZeroDivisionError):
            musd, pct = np.nan, np.nan
        rows.append({"company": p, "label": labels.get(p, p), "is_evergy": False,
                     "implied_musd": musd, "implied_pct_of_baseline": pct})
    ev_n = fom[fom["company"] == "evergy_total"].groupby("report_year")["musd"].sum()
    ev_c = cust[cust["company"] == "evergy_total"].set_index("report_year")["customers"]
    all_med = peer_median_index(idx, settings.get("peer_settings", {}).get("min_peers_per_year", 5))
    musd, pct = _implied(ev_n, ev_c, all_med["peer_median"], settings)
    rows.append({"company": "evergy_total", "label": "Evergy (merged)", "is_evergy": True,
                 "implied_musd": musd, "implied_pct_of_baseline": pct})
    out = pd.DataFrame(rows).sort_values("implied_pct_of_baseline", ascending=False).reset_index(drop=True)
    out["rank"] = out["implied_pct_of_baseline"].rank(ascending=False, method="min")
    return out


def panel(peer_wide, peer_cust, exclusions, settings, labels) -> pd.DataFrame:
    """Long table of each peer's NFOM, customers, cost per customer and index."""
    base = settings["analysis"]["baseline_years"]
    n = peer_nfom(peer_wide, exclusions).rename("nfom_musd")
    df = n.to_frame().join(peer_cust.rename("customers"), how="left")
    df["nfom_per_customer_usd"] = df["nfom_musd"] * 1e6 / df["customers"]
    idx = per_customer_index(n, peer_cust, base).stack().rename("index_vs_2016_17")
    df = df.join(idx, how="left").reset_index()
    df["label"] = df["company"].map(labels)
    return df
