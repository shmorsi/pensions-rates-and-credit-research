"""Publication-grade institutional fixed-income & rates matplotlib figures.

Reads strictly from data/rates_panel.parquet and outputs/*.{json,csv} and saves
four 300-DPI charts under outputs/charts/.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.curve_models import (
    GOC_COLS,
    GOC_TENORS,
    UST_COLS,
    UST_TENORS,
    nelson_siegel_loadings,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
OUTPUTS_DIR = REPO_ROOT / "outputs"
CHARTS_DIR = OUTPUTS_DIR / "charts"

NAVY = "#0F2942"
TEAL = "#1D6F8A"
CRIMSON = "#B83227"
AMBER = "#C87D11"
SLATE = "#5C6B7A"
LIGHT_GRAY = "#E6EAEF"
SHADE_RED = "#F5D5D2"


def apply_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9.5,
            "axes.titlesize": 11,
            "axes.titleweight": "bold",
            "axes.labelsize": 9.5,
            "axes.edgecolor": "#CBD2D9",
            "axes.linewidth": 0.8,
            "axes.grid": True,
            "grid.color": LIGHT_GRAY,
            "grid.linewidth": 0.7,
            "grid.alpha": 0.9,
            "xtick.color": "#334E68",
            "ytick.color": "#334E68",
            "legend.frameon": True,
            "legend.facecolor": "white",
            "legend.edgecolor": "#D9E2EC",
            "legend.fontsize": 8.5,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
        }
    )


def style_ax(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.set_axisbelow(True)


def add_footer(fig: plt.Figure, text: str) -> None:
    fig.text(0.01, 0.008, text, fontsize=7.8, color=SLATE, style="italic")


def chart_01_yield_curves_and_spreads(
    panel: pd.DataFrame,
    spreads: pd.DataFrame,
    metrics: dict,
) -> Path:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.1), gridspec_kw={"width_ratios": [1.0, 1.35]})

    latest_dt = panel.index[-1].strftime("%Y-%m-%d")
    goc_latest = panel[GOC_COLS].iloc[-1].to_numpy(dtype=float)
    ust_latest = panel[UST_COLS].iloc[-1].to_numpy(dtype=float)

    ns_goc = metrics["curve_analytics"]["nelson_siegel"]["goc"]
    ns_ust = metrics["curve_analytics"]["nelson_siegel"]["ust"]

    tau_grid = np.linspace(1.5, 30.5, 160)
    b_goc = np.array([ns_goc["latest_beta0_level"], ns_goc["latest_beta1_slope"], ns_goc["latest_beta2_curvature"]])
    b_ust = np.array([ns_ust["latest_beta0_level"], ns_ust["latest_beta1_slope"], ns_ust["latest_beta2_curvature"]])
    fit_goc = nelson_siegel_loadings(tau_grid, ns_goc["lambda"]) @ b_goc
    fit_ust = nelson_siegel_loadings(tau_grid, ns_ust["lambda"]) @ b_ust

    ax1.plot(tau_grid, fit_ust, color=NAVY, lw=2.0, label=f"UST Nelson-Siegel Fit (RMSE {ns_ust['mean_daily_rmse_bps']:.2f} bps)")
    ax1.scatter(UST_TENORS, ust_latest, color=NAVY, s=48, zorder=5, label="UST Observed Yields")
    ax1.plot(tau_grid, fit_goc, color=CRIMSON, lw=2.0, label=f"GoC Nelson-Siegel Fit (RMSE {ns_goc['mean_daily_rmse_bps']:.2f} bps)")
    ax1.scatter(GOC_TENORS, goc_latest, color=CRIMSON, marker="D", s=42, zorder=5, label="GoC Observed Yields")

    ax1.set_title(f"Sovereign Yield Curves ({latest_dt})")
    ax1.set_xlabel("Maturity (Years)")
    ax1.set_ylabel("Yield (%)")
    ax1.set_xlim(0.5, 31.5)
    style_ax(ax1)
    ax1.legend(loc="lower right")

    # Right panel: GoC-UST 2Y & 10Y Spreads + USD/CAD overlay
    ax2.axhline(0.0, color="#9FB3C8", lw=1.0, ls="--")
    l1 = ax2.plot(spreads.index, spreads["goc_ust_2y_spread_bps"], color=NAVY, lw=1.5, label="GoC–UST 2Y Spread (bps)")
    l2 = ax2.plot(spreads.index, spreads["goc_ust_10y_spread_bps"], color=TEAL, lw=1.3, alpha=0.9, label="GoC–UST 10Y Spread (bps)")
    ax2.set_title("Canada–US Sovereign Rate Differentials & USD/CAD (2015–2026)")
    ax2.set_ylabel("GoC minus UST Spread (bps)")
    style_ax(ax2)

    ax2_r = ax2.twinx()
    ax2_r.spines["top"].set_visible(False)
    ax2_r.spines["right"].set_color("#CBD2D9")
    l3 = ax2_r.plot(spreads.index, spreads["usdcad"], color=AMBER, lw=1.3, alpha=0.85, label="USD/CAD (RHS, 2017–2026)")
    ax2_r.set_ylim(spreads["usdcad"].min() * 0.985, spreads["usdcad"].max() * 1.045)
    ax2_r.set_ylabel("USD/CAD Exchange Rate", color=AMBER)
    ax2_r.tick_params(axis="y", colors=AMBER)
    ax2_r.grid(False)

    fx_r = metrics["curve_analytics"]["divergence"]["usdcad_vs_2y_spread"]["level_corr"]
    ax2.text(
        0.02, 0.06,
        f"2Y Spread vs USD/CAD Level Corr: r = {fx_r:.2f}",
        transform=ax2.transAxes, fontsize=8.5, color=NAVY,
        bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="#D9E2EC", alpha=0.92),
    )

    lines = l1 + l2 + l3
    labels = [l.get_label() for l in lines]
    ax2.legend(lines, labels, loc="upper right")
    ax2.xaxis.set_major_locator(mdates.YearLocator(2))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

    fig.tight_layout(rect=[0, 0.03, 1, 1])
    add_footer(fig, f"Source: Bank of Canada Valet API & FRED API (daily data through {latest_dt}).")
    out = CHARTS_DIR / "01_yield_curves_and_spreads.png"
    fig.savefig(out, dpi=300)
    plt.close(fig)
    return out


def chart_02_nelson_siegel_and_pca(
    ns_factors: pd.DataFrame,
    metrics: dict,
) -> Path:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.1), gridspec_kw={"width_ratios": [1.3, 1.0]})

    # Left: Nelson-Siegel Level & Slope factors (GoC vs UST)
    ax1.plot(ns_factors.index, ns_factors["ust_beta0_level"], color=NAVY, lw=1.6, label="UST Level ($\\beta_0$)")
    ax1.plot(ns_factors.index, ns_factors["goc_beta0_level"], color=CRIMSON, lw=1.5, label="GoC Level ($\\beta_0$)")
    ax1.plot(ns_factors.index, ns_factors["ust_beta1_slope"], color=TEAL, lw=1.2, ls="--", label="UST Slope ($\\beta_1$)")
    ax1.plot(ns_factors.index, ns_factors["goc_beta1_slope"], color=AMBER, lw=1.2, ls="--", label="GoC Slope ($\\beta_1$)")
    ax1.axhline(0.0, color="#9FB3C8", lw=0.9, ls=":")
    ax1.set_title("Nelson-Siegel Level & Slope Factor Dynamics (2015–2026)")
    ax1.set_ylabel("Factor Value (%)")
    style_ax(ax1)
    ax1.legend(loc="upper left", ncol=2)
    ax1.xaxis.set_major_locator(mdates.YearLocator(2))
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

    # Right: GoC 6-Tenor PCA Loadings + Variance Explained box
    pca_goc = metrics["curve_analytics"]["pca"]["goc"]
    pca_ust = metrics["curve_analytics"]["pca"]["ust"]
    tenors_lbl = ["2Y", "3Y", "5Y", "7Y", "10Y", "30Y"]
    x = np.arange(len(tenors_lbl))

    pc1 = [pca_goc["loadings"]["PC1"][c] for c in GOC_COLS]
    pc2 = [pca_goc["loadings"]["PC2"][c] for c in GOC_COLS]
    pc3 = [pca_goc["loadings"]["PC3"][c] for c in GOC_COLS]

    ax2.plot(x, pc1, marker="o", lw=2.0, color=NAVY, label=f"PC1 Level ({pca_goc['pc1_level_pct']:.2f}%)")
    ax2.plot(x, pc2, marker="s", lw=2.0, color=TEAL, label=f"PC2 Slope ({pca_goc['pc2_slope_pct']:.2f}%)")
    ax2.plot(x, pc3, marker="^", lw=2.0, color=CRIMSON, label=f"PC3 Curvature ({pca_goc['pc3_curvature_pct']:.2f}%)")
    ax2.axhline(0.0, color="#9FB3C8", lw=0.9, ls="--")
    ax2.set_xticks(x)
    ax2.set_xticklabels(tenors_lbl)
    ax2.set_title("GoC Yield-Change PCA Factor Loadings")
    ax2.set_xlabel("Benchmark Tenor")
    ax2.set_ylabel("Eigenvector Loading")
    style_ax(ax2)
    ax2.legend(loc="lower right")

    ax2.text(
        0.03, 0.96,
        (
            f"PC1–PC3 Cumulative Variance:\n"
            f"• GoC (6 tenors): {pca_goc['pc1_to_pc3_cumulative_pct']:.2f}%\n"
            f"• UST (4 tenors): {pca_ust['pc1_to_pc3_cumulative_pct']:.2f}%"
        ),
        transform=ax2.transAxes, va="top", fontsize=8.4, color=NAVY,
        bbox=dict(boxstyle="round,pad=0.35", facecolor="white", edgecolor="#D9E2EC", alpha=0.94),
    )

    fig.tight_layout(rect=[0, 0.03, 1, 1])
    add_footer(fig, "Source: Bank of Canada Valet API & FRED API. PCA computed on consecutive observed daily yield changes (bps).")
    out = CHARTS_DIR / "02_nelson_siegel_and_pca.png"
    fig.savefig(out, dpi=300)
    plt.close(fig)
    return out


def chart_03_backtest_equity_drawdowns(
    ts: pd.DataFrame,
    metrics: dict,
) -> Path:
    fig, axes = plt.subplots(2, 2, figsize=(13.4, 8.2))
    (ax1, ax2), (ax3, ax4) = axes

    bt = metrics["backtests"]

    # Panel 1: Strategy 1 — DV01-Neutral 2s10s Steepener/Flattener (GoC & UST)
    s1_goc_eq = (1.0 + ts["s1_goc_strat_net_ret"].dropna()).cumprod() * 100.0
    s1_goc_bm = (1.0 + ts["s1_goc_bench_ret"].dropna()).cumprod() * 100.0
    s1_ust_eq = (1.0 + ts["s1_ust_strat_net_ret"].dropna()).cumprod() * 100.0
    s1_ust_bm = (1.0 + ts["s1_ust_bench_ret"].dropna()).cumprod() * 100.0

    ax1.plot(s1_goc_eq.index, s1_goc_eq, color=NAVY, lw=1.8,
             label=f"GoC 2s10s Active Net (SR {bt['strategy_1_goc_2s10s_steepener']['strategy_net']['sharpe']:.2f})")
    ax1.plot(s1_ust_eq.index, s1_ust_eq, color=TEAL, lw=1.6,
             label=f"UST 2s10s Active Net (SR {bt['strategy_1_ust_2s10s_steepener']['strategy_net']['sharpe']:.2f})")
    ax1.plot(s1_goc_bm.index, s1_goc_bm, color=SLATE, lw=1.1, ls="--",
             label=f"GoC Static Steepener (SR {bt['strategy_1_goc_2s10s_steepener']['benchmark_static_steepener']['sharpe']:.2f})")
    ax1.plot(s1_ust_bm.index, s1_ust_bm, color=CRIMSON, lw=1.1, ls=":",
             label=f"UST Static Steepener (SR {bt['strategy_1_ust_2s10s_steepener']['benchmark_static_steepener']['sharpe']:.2f})")
    ax1.axhline(100.0, color="#9FB3C8", lw=0.8)
    ax1.set_title("Strategy 1: DV01-Neutral 2s10s Steepener/Flattener (Net of 2 bps TC)")
    ax1.set_ylabel("Growth of $100")
    style_ax(ax1)
    ax1.legend(loc="lower left", fontsize=8.0)

    # Panel 2: Strategy 2 — UST 10Y Duration Timing Equity Curve
    s2_eq = (1.0 + ts["s2_dur_strat_net_ret"].dropna()).cumprod() * 100.0
    s2_bm = (1.0 + ts["s2_dur_bench_ret"].dropna()).cumprod() * 100.0
    ax2.plot(s2_eq.index, s2_eq, color=NAVY, lw=1.9,
             label=f"10Y Duration Timing Net (+{bt['strategy_2_ust_10y_duration']['strategy_net']['total_return_pct']:.1f}%)")
    ax2.plot(s2_bm.index, s2_bm, color=CRIMSON, lw=1.4, ls="--",
             label=f"Buy & Hold UST 10Y (+{bt['strategy_2_ust_10y_duration']['benchmark_buy_hold_10y']['total_return_pct']:.1f}%)")
    ax2.axhline(100.0, color="#9FB3C8", lw=0.8)
    ax2.set_title("Strategy 2: UST 10Y Duration Timing (Net of 1.5 bps TC)")
    ax2.set_ylabel("Growth of $100")
    style_ax(ax2)
    ax2.legend(loc="upper left")

    # Panel 3: Strategy 2 Drawdown Comparison
    s2_dd = (s2_eq / s2_eq.cummax() - 1.0) * 100.0
    s2_bm_dd = (s2_bm / s2_bm.cummax() - 1.0) * 100.0
    ax3.fill_between(s2_bm_dd.index, s2_bm_dd, 0.0, color=CRIMSON, alpha=0.18,
                     label=f"Buy & Hold 10Y DD (Max {bt['strategy_2_ust_10y_duration']['benchmark_buy_hold_10y']['max_drawdown_pct']:.1f}%)")
    ax3.plot(s2_bm_dd.index, s2_bm_dd, color=CRIMSON, lw=1.1, ls="--")
    ax3.fill_between(s2_dd.index, s2_dd, 0.0, color=NAVY, alpha=0.30,
                     label=f"Duration Timing DD (Max {bt['strategy_2_ust_10y_duration']['strategy_net']['max_drawdown_pct']:.1f}%)")
    ax3.plot(s2_dd.index, s2_dd, color=NAVY, lw=1.5)
    ax3.set_title("Strategy 2: Out-of-Sample Drawdown Profile (UST 10Y)")
    ax3.set_ylabel("Drawdown (%)")
    style_ax(ax3)
    ax3.legend(loc="lower left")

    # Panel 4: Strategy 3 — US HY Credit Spread Regime Overlay
    s3_hy_eq = (1.0 + ts["s3_hy_strat_net_ret"].dropna()).cumprod() * 100.0
    s3_hy_bm = (1.0 + ts["s3_hy_bench_ret"].dropna()).cumprod() * 100.0
    hy_m = bt["strategy_3_credit_regime_overlay"]["hy"]
    ax4.plot(s3_hy_eq.index, s3_hy_eq, color=NAVY, lw=1.9,
             label=f"HY Regime Overlay Net (SR {hy_m['strategy_net']['sharpe']:.2f}, MaxDD {hy_m['strategy_net']['max_drawdown_pct']:.1f}%)")
    ax4.plot(s3_hy_bm.index, s3_hy_bm, color=AMBER, lw=1.4, ls="--",
             label=f"HY Buy & Hold Excess (SR {hy_m['benchmark_buy_hold_credit']['sharpe']:.2f}, MaxDD {hy_m['benchmark_buy_hold_credit']['max_drawdown_pct']:.1f}%)")
    ax4.axhline(100.0, color="#9FB3C8", lw=0.8)
    ax4.set_title("Strategy 3: US HY Credit Regime Overlay (2024–2026, Net of 5 bps TC)")
    ax4.set_ylabel("Growth of $100 (Excess Return)")
    style_ax(ax4)
    ax4.legend(loc="upper left", fontsize=8.0)

    for ax in (ax1, ax2, ax3):
        ax.xaxis.set_major_locator(mdates.YearLocator(2))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax4.xaxis.set_major_locator(mdates.MonthLocator(interval=6))
    ax4.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))

    fig.tight_layout(rect=[0, 0.025, 1, 1])
    add_footer(fig, "All strategies use strictly lagged (t-1) causal signals applied to day-t returns with transaction costs; zero look-ahead bias.")
    out = CHARTS_DIR / "03_backtest_equity_drawdowns.png"
    fig.savefig(out, dpi=300)
    plt.close(fig)
    return out


def chart_04_credit_regimes_macro(
    panel: pd.DataFrame,
    spreads: pd.DataFrame,
    ts: pd.DataFrame,
) -> Path:
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12.6, 7.2), sharex=False)

    # Top panel: US HY & IG OAS with shaded Risk-Off regimes (2024-2026)
    cred_idx = ts["s3_hy_risk_off"].dropna().index
    hy_oas = panel.loc[cred_idx, "us_hy_oas"] * 100.0
    ig_oas = panel.loc[cred_idx, "us_ig_oas"] * 100.0
    risk_off = ts.loc[cred_idx, "s3_hy_risk_off"]

    ax1.fill_between(
        cred_idx, 0, hy_oas.max() * 1.08,
        where=(risk_off >= 0.5),
        color=SHADE_RED, alpha=0.55, label="Macro-Rates Risk-Off Regime (Shaded)"
    )
    l1 = ax1.plot(cred_idx, hy_oas, color=CRIMSON, lw=1.7, label="US HY OAS (bps, LHS)")
    ax1.set_ylabel("US HY OAS (bps)", color=CRIMSON)
    ax1.tick_params(axis="y", colors=CRIMSON)
    ax1.set_ylim(hy_oas.min() * 0.85, hy_oas.max() * 1.18)
    ax1.set_title("US Corporate Credit Spreads (IG & HY OAS) & Macro-Rates Risk-Off Regimes (2024–2026)")
    style_ax(ax1)

    ax1_r = ax1.twinx()
    ax1_r.spines["top"].set_visible(False)
    ax1_r.spines["right"].set_color("#CBD2D9")
    l2 = ax1_r.plot(cred_idx, ig_oas, color=NAVY, lw=1.5, label="US IG OAS (bps, RHS)")
    ax1_r.set_ylabel("US IG OAS (bps)", color=NAVY)
    ax1_r.tick_params(axis="y", colors=NAVY)
    ax1_r.grid(False)

    handles1, labels1 = ax1.get_legend_handles_labels()
    handles2, labels2 = ax1_r.get_legend_handles_labels()
    ax1.legend(handles1 + handles2, labels1 + labels2, loc="upper left", ncol=3)
    ax1.xaxis.set_major_locator(mdates.MonthLocator(interval=4))
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))

    # Bottom panel: US 10Y Real Yield, Breakeven Inflation & BoC-Fed Policy Spread (2015-2026)
    l3 = ax2.plot(panel.index, panel["us_10y_real"], color=NAVY, lw=1.6, label="US 10Y TIPS Real Yield (%, LHS)")
    l4 = ax2.plot(panel.index, panel["us_10y_breakeven"], color=TEAL, lw=1.5, label="US 10Y Breakeven Inflation (%, LHS)")
    ax2.axhline(0.0, color="#9FB3C8", lw=0.8, ls=":")
    ax2.set_ylabel("Yield / Breakeven (%)")
    ax2.set_title("Real Yields, Inflation Expectations & BoC–Fed Policy Divergence (2015–2026)")
    style_ax(ax2)

    ax2_r = ax2.twinx()
    ax2_r.spines["top"].set_visible(False)
    ax2_r.spines["right"].set_color("#CBD2D9")
    l5 = ax2_r.plot(spreads.index, spreads["boc_fed_spread_bps"], color=AMBER, lw=1.3, alpha=0.9, label="BoC–Fed Policy Spread (bps, RHS)")
    ax2_r.set_ylabel("BoC minus EFFR (bps)", color=AMBER)
    ax2_r.tick_params(axis="y", colors=AMBER)
    ax2_r.grid(False)

    lines_b = l3 + l4 + l5
    labels_b = [l.get_label() for l in lines_b]
    ax2.legend(lines_b, labels_b, loc="lower left", ncol=3)
    ax2.xaxis.set_major_locator(mdates.YearLocator(2))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

    fig.tight_layout(rect=[0, 0.025, 1, 1])
    add_footer(fig, "Source: Bank of Canada Valet API (V39079) & FRED API (DFII10, T10YIE, EFFR, BAMLC0A0CM, BAMLH0A0HYM2).")
    out = CHARTS_DIR / "04_credit_regimes_macro.png"
    fig.savefig(out, dpi=300)
    plt.close(fig)
    return out


def main() -> None:
    apply_style()
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    panel = pd.read_parquet(DATA_DIR / "rates_panel.parquet")
    spreads = pd.read_csv(OUTPUTS_DIR / "macro_spreads.csv", index_col=0, parse_dates=True)
    ns_factors = pd.read_csv(OUTPUTS_DIR / "nelson_siegel_factors.csv", index_col=0, parse_dates=True)
    ts = pd.read_csv(OUTPUTS_DIR / "backtest_timeseries.csv", index_col=0, parse_dates=True)
    metrics = json.loads((OUTPUTS_DIR / "metrics.json").read_text(encoding="utf-8"))

    paths = [
        chart_01_yield_curves_and_spreads(panel, spreads, metrics),
        chart_02_nelson_siegel_and_pca(ns_factors, metrics),
        chart_03_backtest_equity_drawdowns(ts, metrics),
        chart_04_credit_regimes_macro(panel, spreads, ts),
    ]
    for p in paths:
        print(f"Generated chart: {p} ({p.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
