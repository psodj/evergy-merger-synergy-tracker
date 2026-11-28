"""Evergy merger synergy tracker: executive dashboard.

    streamlit run dashboard/app.py

Reads the CSVs that `python -m synergy run` writes to outputs/. If only the
synthetic test outputs exist, it shows those under a warning banner.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yaml

ROOT = Path(__file__).resolve().parents[1]
REAL, SYN = ROOT / "outputs", ROOT / "outputs_synthetic"

BLUE, BLUE_LIGHT, RED, GRAY = "#257de0", "rgba(37,125,224,0.18)", "#ec4647", "#9c9c9c"
st.set_page_config(page_title="Evergy merger synergy tracker", layout="wide")


def layout(fig, title, ytitle="$ millions"):
    fig.update_layout(
        title=dict(text=title, x=0, font=dict(size=15)), template="simple_white",
        height=380, margin=dict(l=10, r=10, t=50, b=10), yaxis_title=ytitle,
        legend=dict(orientation="h", y=-0.18), hovermode="x unified",
    )
    fig.update_yaxes(gridcolor="#eeeeee", showgrid=True)
    return fig


@st.cache_data
def load(folder: str, view: str):
    f = Path(folder)
    read = lambda n: pd.read_csv(f / n)  # noqa: E731
    sfx = "_reported" if view == "reported" and (f / "synergy_by_year_reported.csv").exists() else ""
    return {
        "meta": json.loads((f / "summary.json").read_text()),
        "by_year": read(f"synergy_by_year{sfx}.csv"),
        "by_fn": read(f"synergy_by_function{sfx}.csv"),
        "by_parent": read("synergy_by_legacy_parent.csv"),
        "dq": read("data_quality_log.csv"),
    }


options = [p for p in (REAL, SYN) if (p / "summary.json").exists()]
if not options:
    st.error("No outputs found. Run `make all` (real data) or `make demo` (synthetic test data).")
    st.stop()
choice = st.sidebar.radio("Data", options, format_func=lambda p: "Real (PUDL FERC Form 1)"
                          if p == REAL else "SYNTHETIC test data")
view = st.sidebar.radio("O&M view", ["adjusted", "reported"], format_func=lambda v: {
    "adjusted": "Adjusted (pass-throughs removed)", "reported": "As reported"}[v])
d = load(str(choice), view)
meta = d["meta"]
if view == "reported" and meta.get("cumulative_reported"):
    meta = {**meta, "cumulative": meta["cumulative_reported"]}
settings = yaml.safe_load((ROOT / "config" / "settings.yaml").read_text())
targets = yaml.safe_load((ROOT / "config" / "targets.yaml").read_text())
short = {k: v["short"] for k, v in settings["utilities"].items()}
ty = settings["analysis"]["target_years"]

st.title("Evergy merger synergy tracker")
st.caption("Did the 2018 Westar Energy + Great Plains Energy merger deliver its promised savings? "
           "Public FERC Form 1 filings vs. public merger targets.")
if meta["synthetic"]:
    st.error("SYNTHETIC TEST DATA. These numbers are generated to test the code and say nothing "
             "about Evergy. Run `make all` to load the real FERC data.", icon="⚠️")

tabs = st.tabs(["Summary", "Synergy tracker", "Peer comparison", "Capital shift", "Customer bills",
                "By function", "Data quality", "RAID log", "Sources"])

# ---------------------------------------------------------------- Summary
with tabs[0]:
    c = meta["cumulative"]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric(f"Implied NFOM savings {c['target_years']}", f"${c['implied_mid_total']:,.0f}M",
              f"{c['implied_mid_total'] - c['target_nfom_total']:+,.0f}M vs target")
    k2.metric("Public NFOM target", f"${c['target_nfom_total']:,.0f}M")
    k3.metric(f"{c['final_year']} run-rate (implied)", f"${c['final_year_implied_mid']:,.0f}M",
              f"{c['final_year_implied_mid'] - c['final_year_target']:+,.0f}M vs target")
    k4.metric("Data-quality flags", f"{sum(meta['data_quality_counts'].values())}",
              f"{meta['data_quality_counts'].get('error', 0)} errors", delta_color="off")
    st.caption(f"Implied range across the counterfactual methods: ${c['implied_low_total']:,.0f}M "
               f"to ${c['implied_high_total']:,.0f}M. PUDL release `{meta['pudl_release']}`, "
               f"generated {meta['generated']}.")
    findings = (choice / "findings.md").read_text()
    with st.expander("Full findings memo", expanded=False):
        st.markdown(findings)

# ------------------------------------------------------- Synergy tracker
with tabs[1]:
    by = d["by_year"]
    t = by[by["report_year"].isin(ty)]
    yrs = t["report_year"].astype(str)
    fig = go.Figure()
    fig.add_bar(x=yrs, y=t["target_nfom"], name="Promised", marker_color=GRAY,
                text=[f"${v:,.0f}M" for v in t["target_nfom"]], textposition="outside",
                hovertemplate="Promised: $%{y:,.0f}M<extra></extra>")
    fig.add_bar(x=yrs, y=t["implied_mid"], name="Estimated from FERC filings", marker_color=BLUE,
                error_y=dict(type="data", symmetric=False, color="#191919", thickness=1, width=5,
                             array=t["implied_high"] - t["implied_mid"],
                             arrayminus=t["implied_mid"] - t["implied_low"]),
                customdata=t[["implied_low", "implied_high"]],
                hovertemplate="Estimated: $%{y:,.0f}M<br>Range: $%{customdata[0]:,.0f}M to "
                              "$%{customdata[1]:,.0f}M<extra></extra>")
    fig = layout(fig, "Did Evergy deliver the merger savings it promised?", "$ millions saved per year")
    fig.update_layout(barmode="group", bargap=0.3, bargroupgap=0.05, hovermode="x unified")
    st.plotly_chart(fig, width="stretch")
    st.caption("Gray = savings promised to regulators. Blue = savings estimated from FERC filings "
               "(median of the methods); the thin line on each blue bar spans the low and high estimates. "
               "Blue taller than gray = promise beaten.")

    fig2 = go.Figure()
    fig2.add_scatter(x=by["report_year"], y=by["cpi_flat"], name="No-merger path (CPI)",
                     line=dict(color=GRAY, width=2, dash="dash"), hovertemplate="$%{y:,.0f}M")
    fig2.add_scatter(x=by["report_year"], y=by["actual_nfom"], name="Actual non-fuel O&M",
                     line=dict(color=BLUE, width=2), mode="lines+markers", hovertemplate="$%{y:,.0f}M")
    st.plotly_chart(layout(fig2, "Non-fuel O&M, all four legacy utilities"), width="stretch")

    show = by[["report_year", "actual_nfom", "cpi_flat", "cpi_per_customer", "pre_trend",
               *(["peer_index"] if "peer_index" in by else []),
               "implied_low", "implied_mid", "implied_high", "target_nfom", "variance_mid_vs_target",
               "nfom_per_customer_usd"]]
    st.dataframe(show.style.format(precision=1, na_rep="-"), width="stretch", hide_index=True)
    st.caption("Counterfactuals: **cpi_flat** = 2016-17 baseline grown with CPI-U; **cpi_per_customer** = "
               "baseline cost per customer x actual customers x CPI; **pre_trend** = linear trend of "
               "pre-merger NFOM; **peer_index** = baseline cost per customer x the median cost-per-customer "
               "trend of utilities that didn't merge x actual customers. Implied savings = counterfactual - actual.")

    sens_file = choice / "exclusion_sensitivity.csv"
    if sens_file.exists():
        with st.expander("How much do the excluded accounts matter?"):
            sens = pd.read_csv(sens_file)
            st.dataframe(sens[["scenario", "implied_low", "implied_mid", "implied_high", "mid_beats_target"]]
                         .style.format({"implied_low": "${:,.0f}M", "implied_mid": "${:,.0f}M",
                                        "implied_high": "${:,.0f}M"}), width="stretch", hide_index=True)
            st.caption(f"Cumulative {min(ty)}-{max(ty)} implied savings (adjusted view) under alternative "
                       "exclusion sets. Putting accounts back mostly raises the estimate.")
    st.caption("A top-down estimate: these are cost reductions consistent with the merger plan, "
               "not proof the merger caused all of them.")

    bp = d["by_parent"]
    cols = [c for c in bp.columns if c.startswith("implied_")]
    bp = bp.assign(implied_mid=bp[cols].median(axis=1))
    fig3 = go.Figure()
    for i, (p, g) in enumerate(bp.groupby("legacy_parent")):
        fig3.add_scatter(x=g["report_year"], y=g["implied_mid"], name=f"{p} side", mode="lines+markers",
                         line=dict(color=[BLUE, "#f47230"][i % 2], width=2), hovertemplate="$%{y:,.0f}M")
    st.plotly_chart(layout(fig3, "Implied savings by legacy company (median method)"), width="stretch")

# ------------------------------------------------------- Peer comparison
with tabs[2]:
    pi_file, pl_file = choice / "peer_index.csv", choice / "peer_placebo.csv"
    if not pi_file.exists():
        st.info("No peer data yet. In your Codespace run `python -m synergy peers`, then `python -m synergy run`.")
    else:
        pi = pd.read_csv(pi_file).dropna(subset=["evergy_index"])
        pm = meta.get("peers") or {}
        tc = pm.get("trend_check") or {}
        k1, k2, k3 = st.columns(3)
        by_all = d["by_year"]
        tw = by_all[by_all["report_year"].isin(ty)]
        if "implied_peer_index" in tw:
            k1.metric(f"Savings vs. peer path, {min(ty)}-{max(ty)}", f"${tw['implied_peer_index'].sum():,.0f}M")
        k2.metric(f"Pre-merger fit ({tc.get('years', '')})", f"{tc.get('mean_abs_gap_pct', float('nan')):.1f}% avg gap")
        if pm.get("evergy_placebo_rank"):
            k3.metric("Placebo rank", f"{pm['evergy_placebo_rank']} of {pm.get('placebo_n')}")
        fig = go.Figure()
        fig.add_scatter(x=pi["report_year"], y=pi["peer_p75"] * 100, mode="lines", line=dict(width=0),
                        showlegend=False, hoverinfo="skip")
        fig.add_scatter(x=pi["report_year"], y=pi["peer_p25"] * 100, mode="lines", line=dict(width=0),
                        fill="tonexty", fillcolor="rgba(156,156,156,0.18)", name="Peers, middle 50%",
                        hoverinfo="skip")
        fig.add_scatter(x=pi["report_year"], y=pi["peer_median"] * 100, name="Peer median (no merger)",
                        line=dict(color=GRAY, width=2, dash="dash"), hovertemplate="%{y:.0f}")
        fig.add_scatter(x=pi["report_year"], y=pi["evergy_index"] * 100, name="Evergy (merged mid-2018)",
                        line=dict(color=BLUE, width=2), mode="lines+markers", hovertemplate="%{y:.0f}")
        fig.add_vline(x=max(settings["analysis"]["baseline_years"]) + 0.5, line_dash="dot", line_color="#666")
        st.plotly_chart(layout(fig, "Cost per customer: Evergy vs. utilities that didn't merge",
                               "Index, 2016-17 average = 100"), width="stretch")
        st.caption("Non-fuel O&M per retail customer (adjusted view). Each utility is indexed to its own "
                   "2016-17 average, so the chart compares trends, not cost levels. Before the merger, the "
                   "lines should move together; after it, the gap is the peer-based saving.")
        if pl_file.exists():
            pl = pd.read_csv(pl_file).dropna(subset=["implied_pct_of_baseline"]).sort_values("implied_pct_of_baseline")
            fig = go.Figure(go.Bar(
                x=pl["implied_pct_of_baseline"], y=pl["label"], orientation="h",
                marker_color=[BLUE if e else GRAY for e in pl["is_evergy"]],
                text=[f"{v:+.0f}%" for v in pl["implied_pct_of_baseline"]], textposition="outside",
                hovertemplate="%{y}: %{x:+.1f}%<extra></extra>"))
            fig = layout(fig, "Placebo test: is Evergy's result unusual?", ytitle="")
            fig.update_layout(hovermode="closest", height=420,
                              xaxis_title=f"Cumulative {min(ty)}-{max(ty)} savings vs. peer path, % of 2016-17 annual cost")
            st.plotly_chart(fig, width="stretch")
            st.caption("Each peer is treated as if it had merged and measured against the other peers. If "
                       "Evergy's bar is far beyond every gray bar, its cost drop is unlikely to be ordinary "
                       "utility-to-utility variation.")
        pp = choice / "peer_panel.csv"
        if pp.exists():
            with st.expander("Peer data"):
                st.dataframe(pd.read_csv(pp), width="stretch", hide_index=True)
                st.caption("Peer list and selection rules: config/settings.yaml (peers).")

# --------------------------------------------------------- Capital shift
with tabs[3]:
    cf_ = choice / "capital_shift.csv"
    if not cf_.exists():
        st.info("Run `python -m synergy run` to build this tab.")
    else:
        cap = pd.read_csv(cf_)
        cs = meta.get("capital") or {}
        g = cs.get("delivery_support") or {}
        st.caption("Question: did Evergy's O&M fall partly because it capitalized more work (labor and overheads "
                   "charged to construction instead of expense)? If so, its plant additions would grow faster "
                   "than its peers'.")
        k1, k2, k3 = st.columns(3)
        k1.metric(f"Additions, {min(ty)}-{max(ty)}", f"${g.get('cumulative_actual_musd', float('nan')):,.0f}M",
                  help="Distribution + general + intangible plant")
        if cs.get("has_peers") and pd.notna(g.get("cumulative_peer_path_musd")):
            k2.metric("On the peers' growth path", f"${g['cumulative_peer_path_musd']:,.0f}M")
            ex = g["cumulative_excess_musd"]
            k3.metric("vs. peer path", f"${abs(ex):,.0f}M " + ("above" if ex > 0 else "below"),
                      (f"{ex / meta['cumulative']['implied_mid_total']:.0%} of the O&M saving" if ex > 0
                       else "no sign of a shift to capital"), delta_color="off")
        else:
            st.info("Peer plant data not extracted yet. In your Codespace run `python -m synergy peers`, then "
                    "`python -m synergy run`.")
        grp = st.radio("Plant group", ["delivery_support", "transmission", "production", "total"], horizontal=True,
                       format_func=lambda x: cap.loc[cap["group"] == x, "label"].iloc[0])
        d_ = cap[cap["group"] == grp]
        fig = go.Figure()
        if d_["peer_median_index"].notna().any():
            fig.add_scatter(x=d_["report_year"], y=d_["peer_median_index"] * 100, name="Peer median (no merger)",
                            line=dict(color=GRAY, width=2, dash="dash"), hovertemplate="%{y:.0f}")
        fig.add_scatter(x=d_["report_year"], y=d_["evergy_index"] * 100, name="Evergy", mode="lines+markers",
                        line=dict(color=BLUE, width=2), hovertemplate="%{y:.0f}")
        fig.add_vline(x=max(settings["analysis"]["baseline_years"]) + 0.5, line_dash="dot", line_color="#666")
        b_ = settings.get("capital", {}).get("baseline_years", [2014, 2017])
        st.plotly_chart(layout(fig, "Plant additions per customer", f"Index, {min(b_)}-{max(b_)} average = 100"),
                        width="stretch")
        st.caption("Distribution, general and intangible plant is the test group: that's where capitalized "
                   "overhead and labor show up. Production and transmission additions are driven by large "
                   "projects, so they're shown for reference only. Excess additions are an upper bound on shifted "
                   "cost, since capital growth also reflects grid investment unrelated to the merger.")
        with st.expander("Data"):
            st.dataframe(d_.drop(columns=["group"]).style.format(precision=2, na_rep="-"), width="stretch",
                         hide_index=True)

# -------------------------------------------------------- Customer bills
with tabs[4]:
    bf_ = choice / "customer_bills.csv"
    if not bf_.exists():
        st.info("Run `python -m synergy run` to build this tab.")
    else:
        bt = pd.read_csv(bf_)
        bs = meta.get("bills") or {}
        st.caption("Question: did customers see the benefit? Non-fuel revenue per customer is total electric "
                   "revenue minus fuel and purchased power (which are passed through at cost), per retail "
                   "customer: the part of the bill that covers O&M, depreciation, return and taxes.")
        if bs.get("has_peers") and bs.get("placebo_rank"):
            k1, k2, k3 = st.columns(3)
            g = bs["nonfuel_gap_target_years_musd"]
            k1.metric(f"Less than peer path, {min(ty)}-{max(ty)}", f"${g:,.0f}M",
                      help="Non-fuel revenue Evergy's customers paid vs. the peers' trend")
            k2.metric(f"Pre-merger fit ({bs['pre_fit_years']})", f"{bs['pre_fit_mean_abs_gap_pts']:.1f} pts avg gap")
            k3.metric("Placebo rank", f"{bs['placebo_rank']} of {bs['placebo_n']}")
        metric = st.radio("Measure", ["nonfuel_per_customer", "cents_per_kwh"], horizontal=True,
                          format_func={"nonfuel_per_customer": "Non-fuel revenue per customer",
                                       "cents_per_kwh": "All-in retail price per kWh"}.get)
        fig = go.Figure()
        if bt[f"peer_{metric}_index"].notna().any():
            fig.add_scatter(x=bt["report_year"], y=bt[f"peer_{metric}_index"] * 100, name="Peer median (no merger)",
                            line=dict(color=GRAY, width=2, dash="dash"), hovertemplate="%{y:.0f}")
        fig.add_scatter(x=bt["report_year"], y=bt[f"evergy_{metric}_index"] * 100, name="Evergy",
                        mode="lines+markers", line=dict(color=BLUE, width=2), hovertemplate="%{y:.0f}")
        fig.add_vline(x=max(settings["analysis"]["baseline_years"]) + 0.5, line_dash="dot", line_color="#666")
        st.plotly_chart(layout(fig, "Evergy vs. utilities that didn't merge", "Index, 2016-17 average = 100"),
                        width="stretch")
        st.caption("Each utility is indexed to its own 2016-17 average. Below the peer line = Evergy's customers "
                   "saw smaller increases. The all-in price includes fuel, which swings with gas prices (2021-22). "
                   "The merger included bill credits and a five-year base-rate freeze; peers' rates also reflect "
                   "their own investment programs.")
        if bs.get("placebo"):
            pl = pd.DataFrame(bs["placebo"]).sort_values("cum_gap_pts")
            pl["label"] = pl["company"].map({**{k: v["label"] for k, v in settings.get("peers", {}).items()},
                                             "evergy_total": "Evergy (merged)"})
            fig = go.Figure(go.Bar(x=pl["cum_gap_pts"], y=pl["label"], orientation="h",
                                   marker_color=[BLUE if e else GRAY for e in pl["is_evergy"]],
                                   text=[f"{v:+.0f}" for v in pl["cum_gap_pts"]], textposition="outside",
                                   hovertemplate="%{y}: %{x:+.0f} pts<extra></extra>"))
            fig = layout(fig, "Placebo test: is Evergy's divergence unusual?", ytitle="")
            fig.update_layout(hovermode="closest", height=420,
                              xaxis_title=f"Cumulative {min(ty)}-{max(ty)} gap below peers, index points")
            st.plotly_chart(fig, width="stretch")
        with st.expander("Data"):
            st.dataframe(bt.style.format(precision=2, na_rep="-"), width="stretch", hide_index=True)

# ------------------------------------------------------------ By function
with tabs[5]:
    bf = d["by_fn"]
    years = sorted(bf["report_year"].unique())
    default = max(ty) if max(ty) in years else years[-1]
    yr = st.select_slider("Year", options=years, value=default)
    g = bf[(bf["report_year"] == yr) & ((bf["actual"].abs() + bf["counterfactual"].abs()) > 0.05)]
    g = g.sort_values("implied_savings")
    fig = go.Figure(go.Bar(
        x=g["implied_savings"], y=g["label"], orientation="h",
        marker_color=[BLUE if v >= 0 else RED for v in g["implied_savings"]],
        text=[f"{v:+,.0f}" for v in g["implied_savings"]], textposition="outside",
        hovertemplate="%{y}: $%{x:,.0f}M<extra></extra>"))
    fig = layout(fig, f"Implied savings by FERC function, {yr}", ytitle="")
    fig.update_layout(xaxis_title="$ millions vs CPI-adjusted 2016-17 baseline (blue = saving, red = growth)",
                      hovermode="closest")
    st.plotly_chart(fig, width="stretch")
    st.caption("Production (non-fuel) is the noisiest line: plant retirements announced in 2017 were "
               "outside the merger plan, so read savings there as an upper bound.")

# ---------------------------------------------------------- Data quality
with tabs[6]:
    dq = d["dq"]
    sev = st.multiselect("Severity", ["error", "warning", "info"], default=["error", "warning", "info"])
    dq = dq[dq["severity"].isin(sev)].assign(company=lambda x: x["company"].map(short).fillna(x["company"]))
    st.dataframe(dq, width="stretch", hide_index=True)
    late_file = choice / "data_quality_excluded_years.csv"
    if late_file.exists() and late_file.stat().st_size > 5:
        with st.expander("Why years after the analysis window are excluded"):
            st.dataframe(pd.read_csv(late_file).assign(company=lambda x: x["company"].map(short)),
                         width="stretch", hide_index=True)
    st.caption("Checks: duplicate keys, missing filing years, missing line items, totals that don't "
               "equal their parts, negative values, and year-over-year swings above "
               f"{settings['analysis']['yoy_flag_threshold']:.0%}.")

# -------------------------------------------------------------- RAID log
with tabs[7]:
    raid = pd.read_csv(ROOT / "raid" / "raid_log.csv")
    types = st.multiselect("Type", sorted(raid["type"].unique()), default=sorted(raid["type"].unique()))
    st.dataframe(raid[raid["type"].isin(types)], width="stretch", hide_index=True,
                 column_config={"source_url": st.column_config.LinkColumn("source")})
    st.caption("Rebuilt from Evergy's public integration updates to the Missouri PSC and other filings. "
               "'Fact' rows restate the filing; owner roles are illustrative, not named people.")

# --------------------------------------------------------------- Sources
with tabs[8]:
    st.markdown(f"- Data: [PUDL](https://catalyst.coop/pudl/) FERC Form 1 tables, release `{meta['pudl_release']}`")
    g = targets["gross_efficiencies"]
    st.markdown(f"- Targets: [{g['source'].strip()}]({g['source_url']})")
    for cl in targets["company_claims"]:
        st.markdown(f"- Company claim ({cl['as_of']}): {cl['claim']} [source]({cl['source_url']})")
    for cf in targets["confounders"]:
        st.markdown(f"- Confounder: {cf['item']} [source]({cf['source_url']})")
    if meta.get("utilities"):
        st.subheader("FERC respondents matched")
        st.dataframe(pd.DataFrame(meta["utilities"]), width="stretch", hide_index=True)
