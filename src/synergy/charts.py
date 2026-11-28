"""Static PNG charts for the README and report (the dashboard has interactive versions)."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams["text.parse_math"] = False   # dollar signs are currency, not math


def _usd(v):
    return f"-${abs(v):,.0f}M" if v < 0 else f"${v:,.0f}M"

BLUE, BLUE_LIGHT, RED = "#257de0", "#b6d5f8", "#ec4647"
TARGET = "#9c9c9c"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"


def _style(ax, title, subtitle=None):
    ax.set_title(title, loc="left", fontsize=12, color=INK, fontweight="bold", pad=22 if subtitle else 8)
    if subtitle:
        ax.text(0, 1.02, subtitle, transform=ax.transAxes, fontsize=9, color=INK2)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=INK2, labelsize=9, length=0)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def _watermark(fig, synthetic):
    if synthetic:
        fig.text(0.5, 0.5, "SYNTHETIC TEST DATA - NOT REAL", ha="center", va="center",
                 fontsize=26, color=RED, alpha=0.25, rotation=20, fontweight="bold")


def target_vs_implied(by_year, settings, path, synthetic):
    """Promised vs. estimated savings, side by side for each target year."""
    ty = settings["analysis"]["target_years"]
    t = by_year[by_year["report_year"].isin(ty)].sort_values("report_year")
    x = list(range(len(t)))
    w = 0.36
    fig, ax = plt.subplots(figsize=(8, 4.4), dpi=150)
    ax.bar([i - w / 2 - 0.01 for i in x], t["target_nfom"], width=w, color=TARGET, label="Promised")
    ax.bar([i + w / 2 + 0.01 for i in x], t["implied_mid"], width=w, color=BLUE,
                 label="Estimated from FERC filings")
    ax.errorbar([i + w / 2 + 0.01 for i in x], t["implied_mid"],
                yerr=[t["implied_mid"] - t["implied_low"], t["implied_high"] - t["implied_mid"]],
                fmt="none", ecolor=INK, elinewidth=1, capsize=4, label="Range (low to high estimate)")
    top = max(t["implied_high"].max(), t["target_nfom"].max())
    for i, (tg, md, hi) in enumerate(zip(t["target_nfom"], t["implied_mid"], t["implied_high"])):
        ax.text(i - w / 2 - 0.01, max(tg, 0) + top * 0.015, _usd(tg), ha="center", va="bottom",
                fontsize=8, color=INK2)
        if md >= 0:
            ax.text(i + w / 2 + 0.01, hi + top * 0.015, _usd(md), ha="center", va="bottom",
                    fontsize=8, color=INK, fontweight="bold")
        else:
            lo = t["implied_low"].iloc[i]
            ax.text(i + w / 2 + 0.01, lo - top * 0.02, _usd(md), ha="center", va="top",
                    fontsize=8, color=INK, fontweight="bold")
    ax.axhline(0, color=INK2, linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(t["report_year"])
    ax.set_ylabel("$ millions saved per year", color=INK2, fontsize=9)
    ax.set_ylim(min(0, t["implied_low"].min()) * 1.6, top * 1.15)
    c_t, c_m = t["target_nfom"].sum(), t["implied_mid"].sum()
    _style(ax, "Did Evergy deliver the merger savings it promised?",
           f"Non-fuel O&M savings by year. {min(ty)}-{max(ty)} total: promised ${c_t:,.0f}M, "
           f"estimated ${c_m:,.0f}M (range ${t['implied_low'].sum():,.0f}M-${t['implied_high'].sum():,.0f}M).")
    ax.legend(frameon=False, fontsize=8, loc="upper left", labelcolor=INK)
    _watermark(fig, synthetic)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def savings_by_function(by_fn, settings, path, synthetic):
    y = max(settings["analysis"]["target_years"])
    if y not in set(by_fn["report_year"]):
        y = by_fn["report_year"].max()
    d = by_fn[by_fn["report_year"] == y].sort_values("implied_savings")
    d = d[d["actual"].abs() + d["counterfactual"].abs() > 0.05]
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    colors = [BLUE if v >= 0 else RED for v in d["implied_savings"]]
    ax.barh(d["label"], d["implied_savings"], color=colors, height=0.55)
    ax.axvline(0, color=INK2, linewidth=0.8)
    ax.margins(x=0.1)
    pad = 0.012 * (d["implied_savings"].abs().max() or 1)
    for i, v in enumerate(d["implied_savings"]):
        ax.text(v + (pad if v >= 0 else -pad), i, f"{v:+,.0f}", va="center",
                ha="left" if v >= 0 else "right", fontsize=8, color=INK)
    ax.set_xlabel("$ millions (positive = cost below inflation-adjusted baseline)", color=INK2, fontsize=9)
    _style(ax, f"Where the savings show up, {y}",
           "Implied savings by FERC function, CPI-adjusted 2016-17 baseline. Blue = saving, red = cost growth.")
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.grid(axis="y", visible=False)
    _watermark(fig, synthetic)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def nfom_actual_vs_counterfactual(by_year, path, synthetic):
    d = by_year
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    ax.plot(d["report_year"], d["cpi_flat"], color=TARGET, linewidth=2, linestyle="--",
            label="No-merger counterfactual (CPI-adjusted baseline)")
    ax.plot(d["report_year"], d["actual_nfom"], color=BLUE, linewidth=2, marker="o", markersize=5,
            label="Actual non-fuel O&M")
    ax.set_ylabel("$ millions", color=INK2, fontsize=9)
    _style(ax, "Non-fuel O&M: actual vs. no-merger path", "All four legacy Evergy utilities, FERC Form 1.")
    ax.legend(frameon=False, fontsize=8, loc="upper left", labelcolor=INK)
    ax.set_xticks(d["report_year"])
    ax.tick_params(axis="x", rotation=45)
    _watermark(fig, synthetic)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def peer_index_chart(idx, settings, path, synthetic):
    d = idx.dropna(subset=["evergy_index"]).sort_values("report_year")
    close = max(settings["analysis"]["baseline_years"])
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    ax.fill_between(d["report_year"], d["peer_p25"] * 100, d["peer_p75"] * 100, color="#e1e1e1",
                    linewidth=0, label="Peers, middle 50%")
    ax.plot(d["report_year"], d["peer_median"] * 100, color=TARGET, linewidth=2, linestyle="--",
            label="Peer median (no merger)")
    ax.plot(d["report_year"], d["evergy_index"] * 100, color=BLUE, linewidth=2, marker="o", markersize=5,
            label="Evergy (merged mid-2018)")
    ax.axvline(close + 0.5, color=INK2, linewidth=0.8, linestyle=":")
    ax.text(close + 0.6, ax.get_ylim()[1], "merger closes", fontsize=8, color=INK2, va="top")
    ax.set_ylabel("Cost per customer, 2016-17 = 100", color=INK2, fontsize=9)
    _style(ax, "Evergy vs. utilities that didn't merge",
           "Non-fuel O&M per retail customer (adjusted view), each utility indexed to its own 2016-17 average.")
    ax.legend(frameon=False, fontsize=8, loc="best", labelcolor=INK)
    ax.set_xticks(d["report_year"])
    ax.tick_params(axis="x", rotation=45)
    _watermark(fig, synthetic)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def placebo_chart(pl, settings, path, synthetic):
    d = pl.dropna(subset=["implied_pct_of_baseline"]).sort_values("implied_pct_of_baseline")
    ty = settings["analysis"]["target_years"]
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    colors = [BLUE if e else TARGET for e in d["is_evergy"]]
    ax.barh(d["label"], d["implied_pct_of_baseline"], color=colors, height=0.6)
    ax.axvline(0, color=INK2, linewidth=0.8)
    pad = 0.012 * (d["implied_pct_of_baseline"].abs().max() or 1)
    for i, v in enumerate(d["implied_pct_of_baseline"]):
        ax.text(v + (pad if v >= 0 else -pad), i, f"{v:+.0f}%", va="center",
                ha="left" if v >= 0 else "right", fontsize=8, color=INK)
    ax.margins(x=0.12)
    ax.set_xlabel(f"Cumulative {min(ty)}-{max(ty)} savings vs. peer path, % of 2016-17 annual cost",
                  color=INK2, fontsize=9)
    _style(ax, "Placebo test: is Evergy's result unusual?",
           "Each peer is treated as if it had merged and measured against the other peers. Blue = Evergy.")
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.grid(axis="y", visible=False)
    _watermark(fig, synthetic)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def capital_chart(cap, settings, path, synthetic):
    d = cap[cap["group"] == "delivery_support"].dropna(subset=["evergy_index"]).sort_values("report_year")
    close = max(settings["analysis"]["baseline_years"])
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    if d["peer_median_index"].notna().any():
        ax.plot(d["report_year"], d["peer_median_index"] * 100, color=TARGET, linewidth=2, linestyle="--",
                label="Peer median (no merger)")
    ax.plot(d["report_year"], d["evergy_index"] * 100, color=BLUE, linewidth=2, marker="o", markersize=5,
            label="Evergy")
    ax.axvline(close + 0.5, color=INK2, linewidth=0.8, linestyle=":")
    ax.text(close + 0.6, ax.get_ylim()[1], "merger closes", fontsize=8, color=INK2, va="top")
    b = settings.get("capital", {}).get("baseline_years", [2014, 2017])
    ax.set_ylabel(f"Additions per customer, {min(b)}-{max(b)} = 100", color=INK2, fontsize=9)
    _style(ax, "Did O&M savings move to capital?",
           "Distribution, general and intangible plant additions per retail customer, indexed.")
    ax.legend(frameon=False, fontsize=8, loc="best", labelcolor=INK)
    ax.set_xticks(d["report_year"])
    ax.tick_params(axis="x", rotation=45)
    _watermark(fig, synthetic)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def bills_chart(bt, settings, path, synthetic):
    d = bt.dropna(subset=["evergy_nonfuel_per_customer_index"]).sort_values("report_year")
    close = max(settings["analysis"]["baseline_years"])
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    if d["peer_nonfuel_per_customer_index"].notna().any():
        ax.plot(d["report_year"], d["peer_nonfuel_per_customer_index"] * 100, color=TARGET, linewidth=2,
                linestyle="--", label="Peer median (no merger)")
    ax.plot(d["report_year"], d["evergy_nonfuel_per_customer_index"] * 100, color=BLUE, linewidth=2, marker="o",
            markersize=5, label="Evergy")
    ax.axvline(close + 0.5, color=INK2, linewidth=0.8, linestyle=":")
    ax.text(close + 0.6, ax.get_ylim()[1], "merger closes", fontsize=8, color=INK2, va="top")
    ax.set_ylabel("Non-fuel revenue per customer, 2016-17 = 100", color=INK2, fontsize=9)
    _style(ax, "Did customers see the benefit?",
           "Electric revenue minus fuel and purchased power, per retail customer, indexed to 2016-17.")
    ax.legend(frameon=False, fontsize=8, loc="best", labelcolor=INK)
    ax.set_xticks(d["report_year"])
    ax.tick_params(axis="x", rotation=45)
    _watermark(fig, synthetic)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def render_all(out_dir, by_year, by_fn, settings, synthetic, peer_out=None, cap=None, bt=None):
    cdir = out_dir / "charts"
    cdir.mkdir(exist_ok=True)
    target_vs_implied(by_year, settings, cdir / "target_vs_implied.png", synthetic)
    savings_by_function(by_fn, settings, cdir / "savings_by_function.png", synthetic)
    nfom_actual_vs_counterfactual(by_year, cdir / "nfom_actual_vs_counterfactual.png", synthetic)
    if peer_out:
        peer_index_chart(peer_out["index"], settings, cdir / "peer_index.png", synthetic)
        placebo_chart(peer_out["placebo"], settings, cdir / "peer_placebo.png", synthetic)
    if cap is not None and not cap.empty:
        capital_chart(cap, settings, cdir / "capital_shift.png", synthetic)
    if bt is not None and not bt.empty:
        bills_chart(bt, settings, cdir / "customer_bills.png", synthetic)
