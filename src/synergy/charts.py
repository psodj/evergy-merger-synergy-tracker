"""Static PNG charts for the README and report (the dashboard has interactive versions)."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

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
    ty = settings["analysis"]["target_years"]
    d = by_year[by_year["report_year"] >= min(ty) - 3]
    t = d[d["report_year"].isin(ty)]
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    ax.bar(t["report_year"], t["target_nfom"], width=0.55, color=TARGET, label="Public NFOM savings target")
    ax.fill_between(d["report_year"], d["implied_low"], d["implied_high"], color=BLUE_LIGHT,
                    alpha=0.7, linewidth=0, label="Implied savings, range of 3 methods")
    ax.plot(d["report_year"], d["implied_mid"], color=BLUE, linewidth=2, marker="o", markersize=5,
            label="Implied savings, median")
    ax.axhline(0, color=INK2, linewidth=0.8)
    ax.set_ylabel("$ millions per year", color=INK2, fontsize=9)
    _style(ax, "Merger savings: public target vs. what FERC filings imply",
           "Non-fuel O&M, all four legacy Evergy utilities. Implied = no-merger counterfactual minus actual.")
    ax.legend(frameon=False, fontsize=8, loc="upper left", labelcolor=INK)
    ax.set_xticks(d["report_year"])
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


def render_all(out_dir, by_year, by_fn, rates, settings, synthetic):
    cdir = out_dir / "charts"
    cdir.mkdir(exist_ok=True)
    target_vs_implied(by_year, settings, cdir / "target_vs_implied.png", synthetic)
    savings_by_function(by_fn, settings, cdir / "savings_by_function.png", synthetic)
    nfom_actual_vs_counterfactual(by_year, cdir / "nfom_actual_vs_counterfactual.png", synthetic)
