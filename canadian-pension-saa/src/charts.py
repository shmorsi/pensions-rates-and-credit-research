"""Generate 300-DPI institutional charts for Canadian Pension Fund SAA IC Memo."""
from __future__ import annotations

import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
CHARTS = OUT / "charts"
CHARTS.mkdir(parents=True, exist_ok=True)

NAVY, RED, GOLD = "#0f2744", "#b4322a", "#c28b2c"
plt.rcParams.update({
    "font.family": "sans-serif", "font.size": 9.2,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.25, "grid.linestyle": "--",
})


def build_charts() -> None:
    m = json.loads((OUT / "saa_metrics.json").read_text())
    assets = m["assets"]

    fig, ax = plt.subplots(figsize=(10.2, 3.8), dpi=300)
    x = np.arange(len(assets))
    w = 0.36
    ax.bar(x - w/2, [a["policy_w_pct"] for a in assets], width=w, color=NAVY, label="Capital Weight (%)")
    ax.bar(x + w/2, [a["risk_contrib_pct"] for a in assets], width=w, color=GOLD, label="Euler Risk Contribution (%)")
    ax.set_xticks(x)
    ax.set_xticklabels([a["name"].replace(" ", "\n", 1) for a in assets], fontsize=7.8)
    ax.set_ylabel("Percent of Total Fund (%)")
    ax.set_title("Recommended C$100B Policy SAA: Capital Allocation vs. Risk Contribution", fontweight="bold", color=NAVY)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(CHARTS / "01_weights_vs_risk.png", bbox_inches="tight")
    plt.close(fig)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 3.8), dpi=300)
    st = m["stress_tests"]
    s_names = ["2022 Rate\nSpike", "2008 GFC\nCrash", "1970s\nStagflation", "US–China\nSupply Shock"]
    sx = np.arange(len(s_names))
    ax1.bar(sx - 0.18, [s["policy_funded_ratio_pct"] for s in st], width=0.35, color=NAVY, label="Recommended Policy SAA")
    ax1.bar(sx + 0.18, [s["ref_funded_ratio_pct"] for s in st], width=0.35, color=RED, alpha=0.82, label="65/35 Reference Portfolio")
    ax1.axhline(100, color="black", lw=1.0, ls="--", label="100% Full-Funding Threshold")
    ax1.set_xticks(sx)
    ax1.set_xticklabels(s_names, fontsize=8)
    ax1.set_ylim(60, 125)
    ax1.set_ylabel("Post-Shock Funded Ratio (%)")
    ax1.set_title("Funded-Ratio Resilience Across Four Macro Regimes", fontweight="bold", color=NAVY)
    ax1.legend(frameon=False, fontsize=7.8)

    fx = m["fx_hedging"]
    hrs = [r["hedge_ratio_pct"] for r in fx]
    ax2.plot(hrs, [r["total_fund_vol_pct"] for r in fx], color=NAVY, marker="o", lw=2, label="Total Fund Vol (%)")
    ax2_r = ax2.twinx()
    ax2_r.spines["top"].set_visible(False)
    ax2_r.bar(hrs, [r["fx_margin_call_10pct_cad_drop_bn"] for r in fx], width=12, color=GOLD, alpha=0.45, label="FX Margin Call (-10% CAD, C$B)")
    ax2.set_xlabel("USD Equity Hedge Ratio (%)")
    ax2.set_ylabel("Total Fund Volatility (%)", color=NAVY)
    ax2_r.set_ylabel("FX Forward Margin Call (C$B)", color=GOLD)
    ax2.set_title("USD/CAD Hedge Policy: Volatility vs. Liquidity Risk", fontweight="bold", color=NAVY)
    l1, lb1 = ax2.get_legend_handles_labels()
    l2, lb2 = ax2_r.get_legend_handles_labels()
    ax2.legend(l1 + l2, lb1 + lb2, frameon=False, fontsize=7.8, loc="upper left")
    fig.tight_layout()
    fig.savefig(CHARTS / "02_stress_and_fx_hedge.png", bbox_inches="tight")
    plt.close(fig)
    print("Generated 2 SAA charts.")


if __name__ == "__main__":
    build_charts()
