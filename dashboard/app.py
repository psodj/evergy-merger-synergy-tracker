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


MERGER_YEAR = 2018  # Westar and Great Plains closed the merger on June 4, 2018
MERGER_X = MERGER_YEAR + 154 / 365  # June 4 as a fraction of the year, so the line sits mid-2018


def merger_line(fig):
    """Solid line at the June 2018 merger close, plus a tick for every year and quarter-year notches."""
    fig.add_vline(x=MERGER_X, line_color="#191919", line_width=2, opacity=1)
    fig.add_annotation(x=MERGER_X, y=1, yref="paper", xanchor="left", yanchor="bottom", xshift=4,
                       text="Merger closed (June 2018)", showarrow=False, font=dict(size=11, color="#191919"))
    fig.update_xaxes(dtick=1, tickformat="d", ticks="outside",
                     minor=dict(dtick=0.25, ticks="outside", ticklen=3, showgrid=False))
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
    st.error("No results yet. Run `make all` for the real data or `make demo` for fake test data.")
    st.stop()
choice = st.sidebar.radio("Data", options, format_func=lambda p: "Real (PUDL FERC Form 1)"
                          if p == REAL else "Fake test data")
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
st.caption("Did the 2018 Westar and Great Plains merger actually deliver the savings it promised? "
           "I checked public FERC Form 1 filings against the public targets.")
if meta["synthetic"]:
    st.error("FAKE TEST DATA. These numbers are made up to test the code and don't say anything "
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
    st.caption(f"Range across the four methods: ${c['implied_low_total']:,.0f}M to "
               f"${c['implied_high_total']:,.0f}M. PUDL release `{meta['pudl_release']}`, built {meta['generated']}.")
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
    st.caption("Gray is what they promised regulators. Blue is what the FERC filings show (the middle of the "
               "four methods). The thin line on each blue bar goes from the low estimate to the high one. "
               "If blue is taller than gray, they beat the promise.")

    fig2 = go.Figure()
    fig2.add_scatter(x=by["report_year"], y=by["cpi_flat"], name="No-merger path (CPI)",
                     line=dict(color=GRAY, width=2, dash="dash"), hovertemplate="$%{y:,.0f}M")
    fig2.add_scatter(x=by["report_year"], y=by["actual_nfom"], name="Actual non-fuel O&M",
                     line=dict(color=BLUE, width=2), mode="lines+markers", hovertemplate="$%{y:,.0f}M")
    st.plotly_chart(merger_line(layout(fig2, "Non-fuel O&M, all four legacy utilities")), width="stretch")

    show = by[["report_year", "actual_nfom", "cpi_flat", "cpi_per_customer", "pre_trend",
               *(["peer_index"] if "peer_index" in by else []),
               "implied_low", "implied_mid", "implied_high", "target_nfom", "variance_mid_vs_target",
               "nfom_per_customer_usd"]]
    st.dataframe(show.style.format(precision=1, na_rep="-"), width="stretch", hide_index=True)
    st.caption("The four no-merger estimates: **cpi_flat** is the 2016-17 baseline grown with inflation. "
               "**cpi_per_customer** is the baseline cost per customer x actual customers x inflation. "
               "**pre_trend** is a straight line through the pre-merger years. **peer_index** is the baseline "
               "cost per customer x the cost trend of utilities that didn't merge x actual customers. "
               "Savings = estimate minus actual.")

    sens_file = choice / "exclusion_sensitivity.csv"
    if sens_file.exists():
        with st.expander("How much do the excluded accounts matter?"):
            sens = pd.read_csv(sens_file)
            st.dataframe(sens[["scenario", "implied_low", "implied_mid", "implied_high", "mid_beats_target"]]
                         .style.format({"implied_low": "${:,.0f}M", "implied_mid": "${:,.0f}M",
                                        "implied_high": "${:,.0f}M"}), width="stretch", hide_index=True)
            st.caption(f"Total {min(ty)}-{max(ty)} savings if you put the excluded accounts back. Most of them "
                       "raise the estimate when you put them back.")
    st.caption("This is a top-down estimate. The cost cuts line up with the merger plan, but it doesn't "
               "prove the merger caused all of them.")

    bp = d["by_parent"]
    cols = [c for c in bp.columns if c.startswith("implied_")]
    bp = bp.assign(implied_mid=bp[cols].median(axis=1))
    fig3 = go.Figure()
    for i, (p, g) in enumerate(bp.groupby("legacy_parent")):
        fig3.add_scatter(x=g["report_year"], y=g["implied_mid"], name=f"{p} side", mode="lines+markers",
                         line=dict(color=[BLUE, "#f47230"][i % 2], width=2), hovertemplate="$%{y:,.0f}M")
    st.plotly_chart(merger_line(layout(fig3, "Implied savings by legacy company (median method)")), width="stretch")

# ------------------------------------------------------- Peer comparison
with tabs[2]:
    pi_file, pl_file = choice / "peer_index.csv", choice / "peer_placebo.csv"
    if not pi_file.exists():
        st.info("No peer data yet. Run `python -m synergy peers` and then `python -m synergy run`.")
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
        merger_line(fig)
        st.plotly_chart(layout(fig, "Cost per customer: Evergy vs. utilities that didn't merge",
                               "Index, 2016-17 average = 100"), width="stretch")
        st.caption("Non-fuel O&M per retail customer (adjusted view). Each utility starts at 100 in 2016-17, "
                   "so this compares trends and not cost levels. The lines should move together before the "
                   "merger. After it, the gap is the savings compared to peers.")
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
            st.caption("I treated each peer as if it had merged and measured it against the other peers. If "
                       "Evergy's bar is way past every gray bar, its cost drop probably isn't just normal "
                       "differences between utilities.")
        pp = choice / "peer_panel.csv"
        if pp.exists():
            with st.expander("Peer data"):
                st.dataframe(pd.read_csv(pp), width="stretch", hide_index=True)
                st.caption("The peer list and how I picked them are in config/settings.yaml.")

# --------------------------------------------------------- Capital shift
with tabs[3]:
    cf_ = choice / "capital_shift.csv"
    if not cf_.exists():
        st.info("Run `python -m synergy run` to build this tab.")
    else:
        cap = pd.read_csv(cf_)
        cs = meta.get("capital") or {}
        g = cs.get("delivery_support") or {}
        st.caption("Did Evergy's O&M go down partly because it capitalized more work, meaning labor and "
                   "overhead charged to construction instead of expense? If it did, its plant additions would "
                   "grow faster than the peers'.")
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
            st.info("The peer plant data hasn't been pulled yet. Run `python -m synergy peers`, then "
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
        merger_line(fig)
        b_ = settings.get("capital", {}).get("baseline_years", [2014, 2017])
        st.plotly_chart(layout(fig, "Plant additions per customer", f"Index, {min(b_)}-{max(b_)} average = 100"),
                        width="stretch")
        st.caption("I focus on distribution, general and intangible plant since that's where capitalized labor "
                   "and overhead show up. Production and transmission are driven by big projects, so they're just "
                   "for reference. Any excess is the most that could have shifted, since capital also grows for "
                   "reasons that have nothing to do with the merger.")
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
        st.caption("Did customers see the benefit? Non-fuel revenue per customer is total electric revenue "
                   "minus fuel and purchased power, which get passed through at cost. It's the part of the bill "
                   "that pays for O&M, depreciation, return and taxes.")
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
        merger_line(fig)
        st.plotly_chart(layout(fig, "Evergy vs. utilities that didn't merge", "Index, 2016-17 average = 100"),
                        width="stretch")
        st.caption("Each utility starts at 100 in 2016-17. If Evergy is below the peer line, its customers saw "
                   "smaller increases. The all-in price includes fuel, which jumped with gas prices in 2021-22. "
                   "The merger came with bill credits and a five-year rate freeze, and the peers' rates also "
                   "went up for their own investments.")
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
    st.caption("Production is the least reliable line. Some plants retired in 2017 weren't part of the "
               "merger plan, so treat the production savings as an upper bound.")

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
    st.caption("What it checks: duplicates, missing years, missing line items, totals that don't add up, "
               "negative values, and swings bigger than "
               f"{settings['analysis']['yoy_flag_threshold']:.0%} in a year.")

# -------------------------------------------------------------- RAID log
with tabs[7]:
    raid = pd.read_csv(ROOT / "raid" / "raid_log.csv")
    types = st.multiselect("Type", sorted(raid["type"].unique()), default=sorted(raid["type"].unique()))
    st.dataframe(raid[raid["type"].isin(types)], width="stretch", hide_index=True,
                 column_config={"source_url": st.column_config.LinkColumn("source")})
    st.caption("I rebuilt this from Evergy's public integration updates to the Missouri PSC and other filings. "
               "'Fact' rows come straight from the filing. Owners are example roles, not real people.")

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
