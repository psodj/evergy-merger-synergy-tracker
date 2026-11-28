"""Capital shift: did O&M savings just move to the balance sheet?

A utility can lower reported O&M by capitalizing more work: charging labor and
overheads to construction instead of expense. The cost doesn't disappear; it is
recovered later through depreciation and return on rate base. If Evergy's capital
additions grew much faster than its peers' after the merger, part of the O&M
"savings" may be cost that was relabeled rather than removed.

Method (same structure as the peer comparison):
  1. Plant additions by function (FERC schedule 204), per retail customer.
  2. Focus group: distribution + general + intangible plant, where capitalized
     overhead and labor show up. Production and transmission additions are driven
     by large discrete projects (plants, regional transmission), so they're shown
     separately and not used for the test.
  3. Index each utility to its own baseline average (2014-2017 by default; four
     years because additions are lumpy). Peer index = median across peers.
  4. Excess additions = Evergy's actual additions - (Evergy baseline per customer x
     peer index x Evergy customers). Cumulative excess over the target years is an
     upper bound on how much cost could have shifted from O&M to capital: capital
     growth also comes from grid investment that has nothing to do with the merger.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

GROUP_LABELS = {
    "delivery_support": "Distribution + general + intangible",
    "transmission": "Transmission",
    "production": "Production",
    "total": "All electric plant",
}
LABEL_TO_FUNCTION = {
    "distribution_plant": "distribution",
    "general_plant": "general",
    "intangible_plant": "intangible",
    "transmission_plant": "transmission",
    "production_plant": "production",
    "electric_plant_in_service": "total",
}
GROUPS = {
    "delivery_support": ["distribution", "general", "intangible"],
    "transmission": ["transmission"],
    "production": ["production"],
    "total": ["total"],
}


def additions(plant: pd.DataFrame) -> pd.DataFrame:
    """Plant additions by (company, report_year, group), $ millions."""
    df = plant
    if "utility_type" in df and df["utility_type"].notna().any():
        df = df[df["utility_type"].isna() | (df["utility_type"] == "electric")]
    if "plant_status" in df and df["plant_status"].notna().any():
        df = df[df["plant_status"].isna() | (df["plant_status"] == "in_service")]
    df = df[df["ferc_account_label"].isin(LABEL_TO_FUNCTION)]
    df = df.assign(function=df["ferc_account_label"].map(LABEL_TO_FUNCTION))
    fn = df.groupby(["company", "report_year", "function"])["additions"].sum(min_count=1) / 1e6
    rows = []
    for grp, funcs in GROUPS.items():
        g = fn[fn.index.get_level_values("function").isin(funcs)].groupby(["company", "report_year"]).sum(min_count=1)
        rows.append(g.rename("additions_musd").reset_index().assign(group=grp))
    return pd.concat(rows, ignore_index=True)


def _index(adds: pd.Series, cust: pd.Series, base_years) -> pd.Series:
    pc = adds * 1e6 / cust.reindex(adds.index)
    base = pc[[y for y in base_years if y in pc.index]].mean()
    return pc / base if base and base > 0 else pc * np.nan


def analyze(ev_adds, ev_cust, peer_adds, peer_cust, settings) -> tuple[pd.DataFrame, dict]:
    """Returns a by-year table for every group and a summary of the test group.

    ev_adds: additions() for the Evergy utilities. ev_cust: Series by year (Evergy total).
    peer_adds / peer_cust: same for peers (peer_cust indexed by company, year), or None.
    """
    cfg = settings.get("capital", {})
    base = cfg.get("baseline_years", [2014, 2015, 2016, 2017])
    ty = settings["analysis"]["target_years"]
    mn = settings.get("peer_settings", {}).get("min_peers_per_year", 5)
    rows, summary = [], {}
    for grp in GROUPS:
        ev = ev_adds[ev_adds["group"] == grp].groupby("report_year")["additions_musd"].sum(min_count=1)
        years = sorted(ev.index)
        ev_idx = _index(ev, ev_cust, base)
        med = pd.Series(np.nan, index=years)
        if peer_adds is not None and not peer_adds.empty:
            pa = peer_adds[peer_adds["group"] == grp]
            idx = {}
            for co, g in pa.groupby("company"):
                s = g.set_index("report_year")["additions_musd"]
                c = peer_cust.xs(co, level="company") if co in peer_cust.index.get_level_values("company") else None
                if c is not None:
                    idx[co] = _index(s, c, base)
            if idx:
                tab = pd.DataFrame(idx)
                ok = tab.notna().sum(axis=1) >= mn
                med = tab.median(axis=1).where(ok).reindex(years)
        pc_base = np.mean([ev[y] * 1e6 / ev_cust[y] for y in base if y in ev and y in ev_cust])
        cf = pd.Series({y: pc_base * med.get(y, np.nan) * ev_cust.get(y, np.nan) / 1e6 for y in years})
        for y in years:
            rows.append({"report_year": y, "group": grp, "label": GROUP_LABELS[grp],
                         "evergy_additions_musd": ev.get(y), "evergy_index": ev_idx.get(y),
                         "peer_median_index": med.get(y), "peer_path_musd": cf.get(y),
                         "excess_additions_musd": ev.get(y) - cf.get(y)})
        w = [y for y in ty if y in years]
        summary[grp] = {
            "label": GROUP_LABELS[grp],
            "cumulative_actual_musd": float(ev.reindex(w).sum()),
            "cumulative_peer_path_musd": float(cf.reindex(w).sum(min_count=len(w))) if len(w) else np.nan,
            "cumulative_excess_musd": float((ev.reindex(w) - cf.reindex(w)).sum(min_count=len(w))) if len(w) else np.nan,
            "evergy_index_avg_target_years": float(ev_idx.reindex(w).mean()),
            "peer_index_avg_target_years": float(med.reindex(w).mean()),
        }
    return pd.DataFrame(rows), summary
