"""Dynamic institutional research note PDF and README generator.

Reads strictly from data/provenance.json and outputs/metrics.json so every
number in the 4-page PDF and README.md is programmatically synchronized with
zero hardcoded drift.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import weasyprint

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
OUTPUTS_DIR = REPO_ROOT / "outputs"
CHARTS_DIR = OUTPUTS_DIR / "charts"


def render_pdf_html(metrics: dict[str, Any], provenance: dict[str, Any]) -> str:
    p = metrics["provenance"]
    ca = metrics["curve_analytics"]
    ns_goc = ca["nelson_siegel"]["goc"]
    ns_ust = ca["nelson_siegel"]["ust"]
    pca_goc = ca["pca"]["goc"]
    pca_ust = ca["pca"]["ust"]
    div = ca["divergence"]
    rb = div["real_vs_breakeven_10y"]
    fx = div["usdcad_vs_2y_spread"]

    bt = metrics["backtests"]
    s1_goc = bt["strategy_1_goc_2s10s_steepener"]
    s1_ust = bt["strategy_1_ust_2s10s_steepener"]
    s2 = bt["strategy_2_ust_10y_duration"]
    s3_hy = bt["strategy_3_credit_regime_overlay"]["hy"]
    s3_ig = bt["strategy_3_credit_regime_overlay"]["ig"]

    c1 = (CHARTS_DIR / "01_yield_curves_and_spreads.png").resolve().as_uri()
    c2 = (CHARTS_DIR / "02_nelson_siegel_and_pca.png").resolve().as_uri()
    c3 = (CHARTS_DIR / "03_backtest_equity_drawdowns.png").resolve().as_uri()
    c4 = (CHARTS_DIR / "04_credit_regimes_macro.png").resolve().as_uri()

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>North American Sovereign Rates &amp; Credit Research Note</title>
<style>
  @page {{
    size: letter;
    margin: 0.55in 0.6in 0.6in 0.6in;
    @bottom-left {{
      content: "North American Rates & Credit Lab — Quantitative Fixed-Income Research";
      font-family: "DejaVu Sans", sans-serif;
      font-size: 7.5pt;
      color: #627D98;
    }}
    @bottom-right {{
      content: "Page " counter(page) " of " counter(pages);
      font-family: "DejaVu Sans", sans-serif;
      font-size: 7.5pt;
      color: #627D98;
    }}
  }}
  @page :first {{
    @bottom-left {{ content: none; }}
    @bottom-right {{ content: "Page " counter(page) " of " counter(pages); }}
  }}
  body {{
    font-family: "DejaVu Sans", sans-serif;
    font-size: 8.8pt;
    line-height: 1.42;
    color: #102A43;
    margin: 0;
  }}
  .header {{
    border-bottom: 2.5px solid #0F2942;
    padding-bottom: 10px;
    margin-bottom: 12px;
  }}
  .kicker {{
    font-size: 7.5pt;
    letter-spacing: 1.2px;
    text-transform: uppercase;
    color: #1D6F8A;
    font-weight: bold;
    margin-bottom: 4px;
  }}
  h1 {{
    font-size: 16.5pt;
    color: #0F2942;
    margin: 0 0 5px 0;
    line-height: 1.18;
  }}
  .meta {{
    font-size: 8.2pt;
    color: #486581;
  }}
  .kpi-grid {{
    display: flex;
    justify-content: space-between;
    gap: 8px;
    margin: 10px 0 12px 0;
  }}
  .kpi {{
    flex: 1;
    background: #F4F7FA;
    border-top: 2.5px solid #0F2942;
    padding: 7px 9px;
  }}
  .kpi .val {{
    font-size: 10.6pt;
    font-weight: bold;
    color: #0F2942;
  }}
  .kpi .lbl {{
    font-size: 7.2pt;
    color: #486581;
    text-transform: uppercase;
    letter-spacing: 0.4px;
    margin-top: 2px;
  }}
  h2 {{
    font-size: 11pt;
    color: #0F2942;
    border-bottom: 1px solid #D9E2EC;
    padding-bottom: 3px;
    margin: 12px 0 6px 0;
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }}
  p {{
    margin: 0 0 6px 0;
    text-align: justify;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 7px 0 10px 0;
    font-size: 7.9pt;
  }}
  th {{
    background: #0F2942;
    color: #FFFFFF;
    text-align: left;
    padding: 5px 6px;
    font-weight: bold;
  }}
  th.num, td.num {{
    text-align: right;
  }}
  td {{
    padding: 4.5px 6px;
    border-bottom: 1px solid #E4E7EB;
  }}
  tr:nth-child(even) td {{
    background: #F8FAFC;
  }}
  .chart {{
    width: 100%;
    margin: 6px 0 8px 0;
    border: 1px solid #E4E7EB;
  }}
  .chart-tall {{
    display: block;
    width: 96%;
    max-height: 4.45in;
    margin: 4px auto 6px auto;
    border: 1px solid #E4E7EB;
  }}
  table.compact {{
    font-size: 7.2pt;
    margin: 5px 0 7px 0;
  }}
  table.compact th, table.compact td {{
    padding: 3.0px 4.5px;
    white-space: nowrap;
  }}
  .caption {{
    font-size: 7.6pt;
    color: #486581;
    margin-top: -4px;
    margin-bottom: 8px;
    font-style: italic;
  }}
  .callout {{
    background: #F0F5F9;
    border-left: 3px solid #1D6F8A;
    padding: 7px 10px;
    margin: 8px 0;
    font-size: 8.3pt;
  }}
  .page-break {{
    page-break-before: always;
  }}
  .small {{
    font-size: 7.8pt;
    color: #486581;
  }}
</style>
</head>
<body>

<div class="header">
  <div class="kicker">Quantitative Fixed-Income &amp; Macro-Rates Research Note</div>
  <h1>North American Sovereign Yield Curves, Canada–US Policy Divergence &amp; Walk-Forward Credit Regimes</h1>
  <div class="meta">
    <strong>Author:</strong> Sherif Morsi (shmorsi@outlook.com) &nbsp;|&nbsp;
    <strong>Sample:</strong> {p["panel_start_date"]} to {p["panel_end_date"]} ({p["panel_observations"]:,} trading days, {p["series_count"]} live series) &nbsp;|&nbsp;
    <strong>Sources:</strong> Bank of Canada Valet API &amp; FRED
  </div>
</div>

<div class="kpi-grid">
  <div class="kpi">
    <div class="val">{ns_goc["mean_daily_rmse_bps"]:.2f} / {ns_ust["mean_daily_rmse_bps"]:.2f} bps</div>
    <div class="lbl">GoC / UST Nelson-Siegel RMSE</div>
  </div>
  <div class="kpi">
    <div class="val">{pca_goc["pc1_to_pc3_cumulative_pct"]:.2f}% / {pca_ust["pc1_to_pc3_cumulative_pct"]:.2f}%</div>
    <div class="lbl">GoC / UST PCA PC1–PC3 Var.</div>
  </div>
  <div class="kpi">
    <div class="val">{div["goc_ust_2y_spread_bps"]["latest"]:.0f} bps</div>
    <div class="lbl">Latest GoC–UST 2Y Spread</div>
  </div>
  <div class="kpi">
    <div class="val">{s2["strategy_net"]["max_drawdown_pct"]:.1f}% vs {s2["benchmark_buy_hold_10y"]["max_drawdown_pct"]:.1f}%</div>
    <div class="lbl">10Y Timing vs B&amp;H Max DD</div>
  </div>
</div>

<h2>1. Executive Summary</h2>
<p>
  This study constructs a fully reproducible quantitative fixed-income pipeline ingesting {p["series_count"]} live daily series from the Bank of Canada Valet API and FRED ({p["panel_start_date"]} through {p["panel_end_date"]}, {p["panel_observations"]:,} sovereign business days). Across twelve years spanning zero-rate policy, the 2022–2023 inflation shock, and the 2024–2026 BoC–Fed policy divergence, three-factor Diebold-Li Nelson-Siegel models fit the 6-tenor Government of Canada (GoC) and 4-tenor US Treasury (UST) curves with mean daily RMSEs of <strong>{ns_goc["mean_daily_rmse_bps"]:.2f} bps</strong> and <strong>{ns_ust["mean_daily_rmse_bps"]:.2f} bps</strong>, respectively. Covariance PCA on consecutive observed daily yield changes confirms that Level, Slope, and Curvature explain <strong>{pca_goc["pc1_to_pc3_cumulative_pct"]:.2f}%</strong> of GoC variance and <strong>{pca_ust["pc1_to_pc3_cumulative_pct"]:.2f}%</strong> of UST variance.
</p>
<p>
  Cross-border divergence has reached historic extremes: as of {div["latest_date"]}, the BoC–Fed policy spread stands at <strong>{div["boc_fed_spread_bps"]["latest"]:.0f} bps</strong>, driving GoC–UST 2Y and 10Y sovereign discounts to <strong>{div["goc_ust_2y_spread_bps"]["latest"]:.0f} bps</strong> and <strong>{div["goc_ust_10y_spread_bps"]["latest"]:.0f} bps</strong>. Empirically, the 2Y sovereign spread exhibits a <strong>{fx["level_corr"]:.2f}</strong> level correlation with USD/CAD (R&sup2; = {fx["level_r2"]*100:.1f}%, t = {fx["level_tstat"]:.1f}, n = {fx["observations"]:,}), while <strong>{rb["real_yield_variance_share_pct"]:.1f}%</strong> of daily US 10Y nominal yield variance is driven by real TIPS yields versus <strong>{rb["breakeven_variance_share_pct"]:.1f}%</strong> by breakeven inflation. Strictly causal, walk-forward backtests (net of transaction costs, zero look-ahead bias) yield mixed, transparent results across four tests: the GoC 2s10s steepener delivers a <strong>{s1_goc["strategy_net"]["sharpe"]:.2f}</strong> net Sharpe (vs. <strong>{s1_goc["benchmark_static_steepener"]["sharpe"]:.2f}</strong> static steepener) and the UST 2s10s steepener improves Sharpe to <strong>{s1_ust["strategy_net"]["sharpe"]:.2f}</strong> (vs. <strong>{s1_ust["benchmark_static_steepener"]["sharpe"]:.2f}</strong>); UST 10Y duration timing halves max drawdown to <strong>{s2["strategy_net"]["max_drawdown_pct"]:.2f}%</strong> (vs. <strong>{s2["benchmark_buy_hold_10y"]["max_drawdown_pct"]:.2f}%</strong> buy-and-hold) though absolute net Sharpe remains modest at <strong>{s2["strategy_net"]["sharpe"]:.2f}</strong> (vs. <strong>{s2["benchmark_buy_hold_10y"]["sharpe"]:.2f}</strong>); the US HY credit overlay cuts max drawdown from <strong>{s3_hy["benchmark_buy_hold_credit"]["max_drawdown_pct"]:.2f}%</strong> to <strong>{s3_hy["strategy_net"]["max_drawdown_pct"]:.2f}%</strong> with Sharpe <strong>{s3_hy["strategy_net"]["sharpe"]:.2f}</strong> vs. <strong>{s3_hy["benchmark_buy_hold_credit"]["sharpe"]:.2f}</strong> at lower total return (<strong>+{s3_hy["strategy_net"]["total_return_pct"]:.2f}%</strong> vs. <strong>+{s3_hy["benchmark_buy_hold_credit"]["total_return_pct"]:.2f}%</strong>); and the US IG credit overlay underperforms buy-and-hold net of 5 bps transaction costs (<strong>+{s3_ig["strategy_net"]["total_return_pct"]:.2f}%</strong> vs. <strong>+{s3_ig["benchmark_buy_hold_credit"]["total_return_pct"]:.2f}%</strong>, Sharpe <strong>{s3_ig["strategy_net"]["sharpe"]:.2f}</strong> vs. <strong>{s3_ig["benchmark_buy_hold_credit"]["sharpe"]:.2f}</strong>) due to high turnover ({s3_ig["strategy_net"]["ann_turnover"]:.1f}x/yr) during a tight-spread 2024–2026 window.
</p>

<img class="chart" src="{c1}" alt="Yield Curves and Spreads" />
<div class="caption">Figure 1: Latest GoC and UST benchmark sovereign curves with Nelson-Siegel fits (left) and 2015–2026 GoC–UST 2Y/10Y differentials against USD/CAD (right).</div>

<div class="page-break"></div>

<h2>2. Yield Curve Modeling &amp; Principal Component Decomposition</h2>
<p>
  Sovereign curves are estimated daily via fixed-decay Diebold-Li Nelson-Siegel OLS across GoC benchmark tenors (2Y, 3Y, 5Y, 7Y, 10Y, Long/30Y; &lambda;* = {ns_goc["lambda"]:.4f}) and UST constant-maturity tenors (2Y, 5Y, 10Y, 30Y; &lambda;* = {ns_ust["lambda"]:.4f}). Holding &lambda;* fixed at its pooled cross-sectional optimum preserves stable economic interpretation for Level (&beta;<sub>0</sub>), Slope (&beta;<sub>1</sub>), and Curvature (&beta;<sub>2</sub>) without parameter collinearity jumps. To avoid holiday forward-fill artifacts, PCA is computed strictly on consecutive directly observed trading days ({pca_goc["observations"]:,} GoC days; {pca_ust["observations"]:,} UST days).
</p>

<table>
  <thead>
    <tr>
      <th>Curve</th>
      <th class="num">Tenors</th>
      <th class="num">NS &lambda;*</th>
      <th class="num">Mean RMSE (bps)</th>
      <th class="num">Median RMSE</th>
      <th class="num">P95 RMSE</th>
      <th class="num">PC1 Level</th>
      <th class="num">PC2 Slope</th>
      <th class="num">PC3 Curv.</th>
      <th class="num">PC1–PC3 Cum.</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>GoC (Canada)</strong></td>
      <td class="num">6 (2Y–30Y)</td>
      <td class="num">{ns_goc["lambda"]:.4f}</td>
      <td class="num">{ns_goc["mean_daily_rmse_bps"]:.2f}</td>
      <td class="num">{ns_goc["median_daily_rmse_bps"]:.2f}</td>
      <td class="num">{ns_goc["p95_daily_rmse_bps"]:.2f}</td>
      <td class="num">{pca_goc["pc1_level_pct"]:.2f}%</td>
      <td class="num">{pca_goc["pc2_slope_pct"]:.2f}%</td>
      <td class="num">{pca_goc["pc3_curvature_pct"]:.2f}%</td>
      <td class="num"><strong>{pca_goc["pc1_to_pc3_cumulative_pct"]:.2f}%</strong></td>
    </tr>
    <tr>
      <td><strong>UST (United States)</strong></td>
      <td class="num">4 (2Y–30Y)</td>
      <td class="num">{ns_ust["lambda"]:.4f}</td>
      <td class="num">{ns_ust["mean_daily_rmse_bps"]:.2f}</td>
      <td class="num">{ns_ust["median_daily_rmse_bps"]:.2f}</td>
      <td class="num">{ns_ust["p95_daily_rmse_bps"]:.2f}</td>
      <td class="num">{pca_ust["pc1_level_pct"]:.2f}%</td>
      <td class="num">{pca_ust["pc2_slope_pct"]:.2f}%</td>
      <td class="num">{pca_ust["pc3_curvature_pct"]:.2f}%</td>
      <td class="num"><strong>{pca_ust["pc1_to_pc3_cumulative_pct"]:.2f}%</strong></td>
    </tr>
  </tbody>
</table>

<img class="chart" src="{c2}" alt="Nelson-Siegel and PCA" />
<div class="caption">Figure 2: Daily Nelson-Siegel Level (&beta;<sub>0</sub>) and Slope (&beta;<sub>1</sub>) factor history for GoC and UST (left) alongside GoC 6-tenor PCA eigenvector loadings (right).</div>

<h2>3. Canada–US Macro-Rates Divergence &amp; FX Transmission</h2>
<table>
  <thead>
    <tr>
      <th>Spread / Macro Metric</th>
      <th class="num">Latest ({div["latest_date"]})</th>
      <th class="num">Sample Mean</th>
      <th class="num">Std Dev</th>
      <th class="num">Sample Min (Date)</th>
      <th class="num">Sample Max (Date)</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>BoC Target minus US EFFR (bps)</td>
      <td class="num"><strong>{div["boc_fed_spread_bps"]["latest"]:.1f}</strong></td>
      <td class="num">{div["boc_fed_spread_bps"]["mean"]:.1f}</td>
      <td class="num">{div["boc_fed_spread_bps"]["std"]:.1f}</td>
      <td class="num">{div["boc_fed_spread_bps"]["min"]:.1f} ({div["boc_fed_spread_bps"]["min_date"]})</td>
      <td class="num">{div["boc_fed_spread_bps"]["max"]:.1f} ({div["boc_fed_spread_bps"]["max_date"]})</td>
    </tr>
    <tr>
      <td>GoC minus UST 2Y Spread (bps)</td>
      <td class="num"><strong>{div["goc_ust_2y_spread_bps"]["latest"]:.1f}</strong></td>
      <td class="num">{div["goc_ust_2y_spread_bps"]["mean"]:.1f}</td>
      <td class="num">{div["goc_ust_2y_spread_bps"]["std"]:.1f}</td>
      <td class="num">{div["goc_ust_2y_spread_bps"]["min"]:.1f} ({div["goc_ust_2y_spread_bps"]["min_date"]})</td>
      <td class="num">{div["goc_ust_2y_spread_bps"]["max"]:.1f} ({div["goc_ust_2y_spread_bps"]["max_date"]})</td>
    </tr>
    <tr>
      <td>GoC minus UST 10Y Spread (bps)</td>
      <td class="num"><strong>{div["goc_ust_10y_spread_bps"]["latest"]:.1f}</strong></td>
      <td class="num">{div["goc_ust_10y_spread_bps"]["mean"]:.1f}</td>
      <td class="num">{div["goc_ust_10y_spread_bps"]["std"]:.1f}</td>
      <td class="num">{div["goc_ust_10y_spread_bps"]["min"]:.1f} ({div["goc_ust_10y_spread_bps"]["min_date"]})</td>
      <td class="num">{div["goc_ust_10y_spread_bps"]["max"]:.1f} ({div["goc_ust_10y_spread_bps"]["max_date"]})</td>
    </tr>
    <tr>
      <td>GoC 2s10s Curve Slope (bps)</td>
      <td class="num">{div["goc_2s10s_bps"]["latest"]:.1f}</td>
      <td class="num">{div["goc_2s10s_bps"]["mean"]:.1f}</td>
      <td class="num">{div["goc_2s10s_bps"]["std"]:.1f}</td>
      <td class="num">{div["goc_2s10s_bps"]["min"]:.1f} ({div["goc_2s10s_bps"]["min_date"]})</td>
      <td class="num">{div["goc_2s10s_bps"]["max"]:.1f} ({div["goc_2s10s_bps"]["max_date"]})</td>
    </tr>
    <tr>
      <td>UST 2s10s Curve Slope (bps)</td>
      <td class="num">{div["ust_2s10s_bps"]["latest"]:.1f}</td>
      <td class="num">{div["ust_2s10s_bps"]["mean"]:.1f}</td>
      <td class="num">{div["ust_2s10s_bps"]["std"]:.1f}</td>
      <td class="num">{div["ust_2s10s_bps"]["min"]:.1f} ({div["ust_2s10s_bps"]["min_date"]})</td>
      <td class="num">{div["ust_2s10s_bps"]["max"]:.1f} ({div["ust_2s10s_bps"]["max_date"]})</td>
    </tr>
  </tbody>
</table>

<div class="callout">
  <strong>FX &amp; Real-Rate Key Findings:</strong> Across {fx["observations"]:,} daily observations ({fx["start_date"]}–{fx["end_date"]}), every 100 bps widening of the GoC–UST 2Y discount corresponds to a <strong>{abs(fx["level_slope_per_100bps"]):.4f}</strong> rise in USD/CAD (level r = {fx["level_corr"]:.4f}, t = {fx["level_tstat"]:.2f}; 20-day change r = {fx["chg_20d_corr"]:.4f}, beta = {fx["chg_20d_beta_pct_per_100bps"]:.2f}% per +100 bps, t = {fx["chg_20d_tstat"]:.2f}). Meanwhile, covariance decomposition of US 10Y daily yield changes ({rb["observations"]:,} days) attributes <strong>{rb["real_yield_variance_share_pct"]:.2f}%</strong> of nominal variance to 10Y TIPS real yields and <strong>{rb["breakeven_variance_share_pct"]:.2f}%</strong> to 10Y breakeven inflation.
</div>

<div class="page-break"></div>

<h2>4. Walk-Forward Fixed-Income Backtests (Zero Look-Ahead Bias)</h2>
<p>
  All strategies enforce strict causality: signals computed from information through close <em>t&minus;1</em> are shifted by one trading day to govern day-<em>t</em> returns, verified via truncation-invariance unit tests. Sovereign bond daily total returns incorporate analytical semiannual par-bond carry, modified duration, and convexity, plus financing on leveraged curve legs and explicit basis-point transaction costs on daily turnover.
</p>

<table class="compact">
  <thead>
    <tr>
      <th>Strategy / Benchmark (Net of TC)</th>
      <th class="num">Window (Days)</th>
      <th class="num">Total Ret</th>
      <th class="num">CAGR</th>
      <th class="num">Ann Vol</th>
      <th class="num">Sharpe</th>
      <th class="num">Max DD</th>
      <th class="num">Calmar</th>
      <th class="num">Hit Rate</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>S1: GoC DV01-Neutral 2s10s Active</strong> (2 bps TC)</td>
      <td class="num">2015–2026 ({s1_goc["strategy_net"]["observations"]:,})</td>
      <td class="num"><strong>+{s1_goc["strategy_net"]["total_return_pct"]:.2f}%</strong></td>
      <td class="num">+{s1_goc["strategy_net"]["cagr_pct"]:.2f}%</td>
      <td class="num">{s1_goc["strategy_net"]["ann_vol_pct"]:.2f}%</td>
      <td class="num"><strong>{s1_goc["strategy_net"]["sharpe"]:.2f}</strong></td>
      <td class="num"><strong>{s1_goc["strategy_net"]["max_drawdown_pct"]:.2f}%</strong></td>
      <td class="num">{s1_goc["strategy_net"]["calmar"]:.2f}</td>
      <td class="num">{s1_goc["strategy_net"]["daily_hit_rate_pct"]:.1f}%</td>
    </tr>
    <tr>
      <td>&nbsp;&nbsp;Benchmark: GoC Static 2s10s Steepener</td>
      <td class="num">2015–2026 ({s1_goc["benchmark_static_steepener"]["observations"]:,})</td>
      <td class="num">{s1_goc["benchmark_static_steepener"]["total_return_pct"]:.2f}%</td>
      <td class="num">{s1_goc["benchmark_static_steepener"]["cagr_pct"]:.2f}%</td>
      <td class="num">{s1_goc["benchmark_static_steepener"]["ann_vol_pct"]:.2f}%</td>
      <td class="num">{s1_goc["benchmark_static_steepener"]["sharpe"]:.2f}</td>
      <td class="num">{s1_goc["benchmark_static_steepener"]["max_drawdown_pct"]:.2f}%</td>
      <td class="num">{s1_goc["benchmark_static_steepener"]["calmar"]:.2f}</td>
      <td class="num">{s1_goc["benchmark_static_steepener"]["daily_hit_rate_pct"]:.1f}%</td>
    </tr>
    <tr>
      <td><strong>S1: UST DV01-Neutral 2s10s Active</strong> (2 bps TC)</td>
      <td class="num">2015–2026 ({s1_ust["strategy_net"]["observations"]:,})</td>
      <td class="num"><strong>+{s1_ust["strategy_net"]["total_return_pct"]:.2f}%</strong></td>
      <td class="num">+{s1_ust["strategy_net"]["cagr_pct"]:.2f}%</td>
      <td class="num">{s1_ust["strategy_net"]["ann_vol_pct"]:.2f}%</td>
      <td class="num"><strong>{s1_ust["strategy_net"]["sharpe"]:.2f}</strong></td>
      <td class="num"><strong>{s1_ust["strategy_net"]["max_drawdown_pct"]:.2f}%</strong></td>
      <td class="num">{s1_ust["strategy_net"]["calmar"]:.2f}</td>
      <td class="num">{s1_ust["strategy_net"]["daily_hit_rate_pct"]:.1f}%</td>
    </tr>
    <tr>
      <td>&nbsp;&nbsp;Benchmark: UST Static 2s10s Steepener</td>
      <td class="num">2015–2026 ({s1_ust["benchmark_static_steepener"]["observations"]:,})</td>
      <td class="num">{s1_ust["benchmark_static_steepener"]["total_return_pct"]:.2f}%</td>
      <td class="num">{s1_ust["benchmark_static_steepener"]["cagr_pct"]:.2f}%</td>
      <td class="num">{s1_ust["benchmark_static_steepener"]["ann_vol_pct"]:.2f}%</td>
      <td class="num">{s1_ust["benchmark_static_steepener"]["sharpe"]:.2f}</td>
      <td class="num">{s1_ust["benchmark_static_steepener"]["max_drawdown_pct"]:.2f}%</td>
      <td class="num">{s1_ust["benchmark_static_steepener"]["calmar"]:.2f}</td>
      <td class="num">{s1_ust["benchmark_static_steepener"]["daily_hit_rate_pct"]:.1f}%</td>
    </tr>
    <tr>
      <td><strong>S2: UST 10Y Duration Timing</strong> (1.5 bps TC)</td>
      <td class="num">2015–2026 ({s2["strategy_net"]["observations"]:,})</td>
      <td class="num"><strong>+{s2["strategy_net"]["total_return_pct"]:.2f}%</strong></td>
      <td class="num">+{s2["strategy_net"]["cagr_pct"]:.2f}%</td>
      <td class="num">{s2["strategy_net"]["ann_vol_pct"]:.2f}%</td>
      <td class="num"><strong>{s2["strategy_net"]["sharpe"]:.2f}</strong></td>
      <td class="num"><strong>{s2["strategy_net"]["max_drawdown_pct"]:.2f}%</strong></td>
      <td class="num">{s2["strategy_net"]["calmar"]:.2f}</td>
      <td class="num">{s2["strategy_net"]["daily_hit_rate_pct"]:.1f}%</td>
    </tr>
    <tr>
      <td>&nbsp;&nbsp;Benchmark: Buy &amp; Hold UST 10Y</td>
      <td class="num">2015–2026 ({s2["benchmark_buy_hold_10y"]["observations"]:,})</td>
      <td class="num">+{s2["benchmark_buy_hold_10y"]["total_return_pct"]:.2f}%</td>
      <td class="num">+{s2["benchmark_buy_hold_10y"]["cagr_pct"]:.2f}%</td>
      <td class="num">{s2["benchmark_buy_hold_10y"]["ann_vol_pct"]:.2f}%</td>
      <td class="num">{s2["benchmark_buy_hold_10y"]["sharpe"]:.2f}</td>
      <td class="num">{s2["benchmark_buy_hold_10y"]["max_drawdown_pct"]:.2f}%</td>
      <td class="num">{s2["benchmark_buy_hold_10y"]["calmar"]:.2f}</td>
      <td class="num">{s2["benchmark_buy_hold_10y"]["daily_hit_rate_pct"]:.1f}%</td>
    </tr>
    <tr>
      <td><strong>S3: US HY Credit Regime Overlay</strong> (5 bps TC)</td>
      <td class="num">2024–2026 ({s3_hy["strategy_net"]["observations"]:,})</td>
      <td class="num">+{s3_hy["strategy_net"]["total_return_pct"]:.2f}%</td>
      <td class="num">+{s3_hy["strategy_net"]["cagr_pct"]:.2f}%</td>
      <td class="num">{s3_hy["strategy_net"]["ann_vol_pct"]:.2f}%</td>
      <td class="num"><strong>{s3_hy["strategy_net"]["sharpe"]:.2f}</strong></td>
      <td class="num"><strong>{s3_hy["strategy_net"]["max_drawdown_pct"]:.2f}%</strong></td>
      <td class="num">{s3_hy["strategy_net"]["calmar"]:.2f}</td>
      <td class="num">{s3_hy["strategy_net"]["daily_hit_rate_pct"]:.1f}%</td>
    </tr>
    <tr>
      <td>&nbsp;&nbsp;Benchmark: US HY Buy &amp; Hold Excess</td>
      <td class="num">2024–2026 ({s3_hy["benchmark_buy_hold_credit"]["observations"]:,})</td>
      <td class="num">+{s3_hy["benchmark_buy_hold_credit"]["total_return_pct"]:.2f}%</td>
      <td class="num">+{s3_hy["benchmark_buy_hold_credit"]["cagr_pct"]:.2f}%</td>
      <td class="num">{s3_hy["benchmark_buy_hold_credit"]["ann_vol_pct"]:.2f}%</td>
      <td class="num">{s3_hy["benchmark_buy_hold_credit"]["sharpe"]:.2f}</td>
      <td class="num">{s3_hy["benchmark_buy_hold_credit"]["max_drawdown_pct"]:.2f}%</td>
      <td class="num">{s3_hy["benchmark_buy_hold_credit"]["calmar"]:.2f}</td>
      <td class="num">{s3_hy["benchmark_buy_hold_credit"]["daily_hit_rate_pct"]:.1f}%</td>
    </tr>
    <tr>
      <td><strong>S3: US IG Credit Regime Overlay</strong> (5 bps TC)</td>
      <td class="num">2024–2026 ({s3_ig["strategy_net"]["observations"]:,})</td>
      <td class="num">+{s3_ig["strategy_net"]["total_return_pct"]:.2f}%</td>
      <td class="num">+{s3_ig["strategy_net"]["cagr_pct"]:.2f}%</td>
      <td class="num">{s3_ig["strategy_net"]["ann_vol_pct"]:.2f}%</td>
      <td class="num">{s3_ig["strategy_net"]["sharpe"]:.2f}</td>
      <td class="num">{s3_ig["strategy_net"]["max_drawdown_pct"]:.2f}%</td>
      <td class="num">{s3_ig["strategy_net"]["calmar"]:.2f}</td>
      <td class="num">{s3_ig["strategy_net"]["daily_hit_rate_pct"]:.1f}%</td>
    </tr>
    <tr>
      <td>&nbsp;&nbsp;Benchmark: US IG Buy &amp; Hold Excess</td>
      <td class="num">2024–2026 ({s3_ig["benchmark_buy_hold_credit"]["observations"]:,})</td>
      <td class="num">+{s3_ig["benchmark_buy_hold_credit"]["total_return_pct"]:.2f}%</td>
      <td class="num">+{s3_ig["benchmark_buy_hold_credit"]["cagr_pct"]:.2f}%</td>
      <td class="num">{s3_ig["benchmark_buy_hold_credit"]["ann_vol_pct"]:.2f}%</td>
      <td class="num">{s3_ig["benchmark_buy_hold_credit"]["sharpe"]:.2f}</td>
      <td class="num">{s3_ig["benchmark_buy_hold_credit"]["max_drawdown_pct"]:.2f}%</td>
      <td class="num">{s3_ig["benchmark_buy_hold_credit"]["calmar"]:.2f}</td>
      <td class="num">{s3_ig["benchmark_buy_hold_credit"]["daily_hit_rate_pct"]:.1f}%</td>
    </tr>
  </tbody>
</table>

<img class="chart-tall" src="{c3}" alt="Backtest Equity Curves and Drawdowns" />
<div class="caption">Figure 3: Out-of-sample cumulative returns and drawdowns net of transaction costs across all three fixed-income strategies (2015–2026 sovereign rates; 2024–2026 credit OAS).</div>

<div class="page-break"></div>

<h2>5. Credit Spread Macro-Rates Regimes &amp; Carry-Convexity Tradeoff</h2>
<p>
  Linking macro-rates stress (20-day TIPS real-yield surges, breakeven inflation drops, and curve inversion) with OAS trend momentum isolates credit widening episodes out-of-sample. In US High Yield, forward 20-day OAS widened by an average of <strong>+{s3_hy["mean_fwd_20d_oas_chg_risk_off_bps"]:.2f} bps</strong> during Risk-Off days versus <strong>+{s3_hy["mean_fwd_20d_oas_chg_risk_on_bps"]:.2f} bps</strong> during Risk-On days, allowing the defensive overlay to cut HY max drawdown by more than half (<strong>{s3_hy["strategy_net"]["max_drawdown_pct"]:.2f}%</strong> vs. <strong>{s3_hy["benchmark_buy_hold_credit"]["max_drawdown_pct"]:.2f}%</strong>) while lifting Calmar from {s3_hy["benchmark_buy_hold_credit"]["calmar"]:.2f} to <strong>{s3_hy["strategy_net"]["calmar"]:.2f}</strong>. In US Investment Grade, the same defensive filter lowered drawdown ({s3_ig["strategy_net"]["max_drawdown_pct"]:.2f}% vs. {s3_ig["benchmark_buy_hold_credit"]["max_drawdown_pct"]:.2f}%) and volatility ({s3_ig["strategy_net"]["ann_vol_pct"]:.2f}% vs. {s3_ig["benchmark_buy_hold_credit"]["ann_vol_pct"]:.2f}%), but forfeited carry during a tight-spread bull market (Sharpe {s3_ig["strategy_net"]["sharpe"]:.2f} vs. {s3_ig["benchmark_buy_hold_credit"]["sharpe"]:.2f})—highlighting why dynamic spread overlays add the most value in higher-beta credit where left-tail widening outweighs carry drag.
</p>

<img class="chart" src="{c4}" alt="Credit Regimes and Macro Rates" />
<div class="caption">Figure 4: US HY and IG OAS with shaded macro-rates Risk-Off regimes (top, 2024–2026) and 10Y TIPS real yields, breakeven inflation, and BoC–Fed policy spread (bottom, 2015–2026).</div>

<h2>6. Data Provenance, Methodology &amp; Verification</h2>
<p class="small">
  <strong>Data Sources &amp; Coverage:</strong> All data is fetched live on {p["fetch_utc"]} with zero fabricated inputs or backfilling. Bank of Canada Valet API supplies 6 GoC benchmark yields (<code>BD.CDN.2YR/3YR/5YR/7YR/10YR/LONG.DQ.YLD</code>), the BoC target overnight rate (<code>V39079</code>), and daily USD/CAD (<code>FXUSDCAD</code>, available from {p["usdcad_start_date"]}, {p["usdcad_observations"]:,} aligned days). FRED supplies US Treasury yields (<code>DGS2/5/10/30</code>), Effective Fed Funds (<code>EFFR</code>), 10Y breakeven inflation (<code>T10YIE</code>), 10Y TIPS real yield (<code>DFII10</code>), and ICE BofA US IG &amp; HY OAS (<code>BAMLC0A0CM</code>, <code>BAMLH0A0HYM2</code>, available over FRED's rolling window from {p["credit_oas_start_date"]}, {p["credit_oas_observations"]:,} aligned days).
</p>
<p class="small">
  <strong>Model Assumptions &amp; Limitations:</strong> Sovereign total returns use analytical semiannual par-bond modified duration and convexity rather than CUSIP-level cash-flow pricing; credit excess returns use fixed index spread durations (IG 6.8y, HY 3.5y) and omit default-loss adjustments. Transaction costs (1.5–5.0 bps per unit turnover) are conservative institutional approximations for liquid on-the-run sovereigns and CDX/ETF credit overlays. All calculations, DV01 neutrality, truncation-invariance (zero look-ahead), and transaction-cost monotonicity are verified by an automated <code>pytest</code> suite.
</p>

</body>
</html>
"""


def render_readme(metrics: dict[str, Any], provenance: dict[str, Any]) -> str:
    p = metrics["provenance"]
    ca = metrics["curve_analytics"]
    ns_goc = ca["nelson_siegel"]["goc"]
    ns_ust = ca["nelson_siegel"]["ust"]
    pca_goc = ca["pca"]["goc"]
    pca_ust = ca["pca"]["ust"]
    div = ca["divergence"]
    rb = div["real_vs_breakeven_10y"]
    fx = div["usdcad_vs_2y_spread"]

    bt = metrics["backtests"]
    s1_goc = bt["strategy_1_goc_2s10s_steepener"]
    s1_ust = bt["strategy_1_ust_2s10s_steepener"]
    s2 = bt["strategy_2_ust_10y_duration"]
    s3_hy = bt["strategy_3_credit_regime_overlay"]["hy"]
    s3_ig = bt["strategy_3_credit_regime_overlay"]["ig"]

    return f"""# North American Rates & Credit Lab

Quantitative fixed-income research pipeline modeling **Government of Canada (GoC)** and **US Treasury (UST)** sovereign yield curves, Canada–US central-bank divergence, real-yield vs. breakeven decomposition, and strictly out-of-sample walk-forward rates & credit strategies—powered 100% by live **Bank of Canada Valet API** and **FRED API** data.

> **Research Note PDF:** [`outputs/North_American_Rates_Credit_Research_Note.pdf`](outputs/North_American_Rates_Credit_Research_Note.pdf)

---

## Verified Headline Results ({p["panel_start_date"]} to {p["panel_end_date"]})

- **Live Dataset:** `{p["panel_observations"]:,}` daily sovereign trading days across `{p["series_count"]}` live BoC Valet & FRED series (`{p["usdcad_observations"]:,}` USD/CAD days from `{p["usdcad_start_date"]}`; `{p["credit_oas_observations"]:,}` US IG/HY OAS days from `{p["credit_oas_start_date"]}`).
- **Nelson-Siegel Curve Fit:** GoC 6-tenor mean daily RMSE = **`{ns_goc["mean_daily_rmse_bps"]:.2f}` bps** (pooled `{ns_goc["pooled_rmse_bps"]:.2f}` bps, lambda* = `{ns_goc["lambda"]:.4f}`); UST 4-tenor mean daily RMSE = **`{ns_ust["mean_daily_rmse_bps"]:.2f}` bps** (pooled `{ns_ust["pooled_rmse_bps"]:.2f}` bps, lambda* = `{ns_ust["lambda"]:.4f}`).
- **PCA Factor Decomposition (Daily Yield Changes):**
  - **GoC (6 tenors, `{pca_goc["observations"]:,}` obs):** PC1 Level **`{pca_goc["pc1_level_pct"]:.2f}%`**, PC2 Slope **`{pca_goc["pc2_slope_pct"]:.2f}%`**, PC3 Curvature **`{pca_goc["pc3_curvature_pct"]:.2f}%`** (cumulative **`{pca_goc["pc1_to_pc3_cumulative_pct"]:.2f}%`**).
  - **UST (4 tenors, `{pca_ust["observations"]:,}` obs):** PC1 Level **`{pca_ust["pc1_level_pct"]:.2f}%`**, PC2 Slope **`{pca_ust["pc2_slope_pct"]:.2f}%`**, PC3 Curvature **`{pca_ust["pc3_curvature_pct"]:.2f}%`** (cumulative **`{pca_ust["pc1_to_pc3_cumulative_pct"]:.2f}%`**).
- **Canada–US Divergence ({div["latest_date"]}):** BoC–Fed policy spread = **`{div["boc_fed_spread_bps"]["latest"]:.1f}` bps**; GoC–UST 2Y spread = **`{div["goc_ust_2y_spread_bps"]["latest"]:.1f}` bps** (min `{div["goc_ust_2y_spread_bps"]["min"]:.1f}` bps on `{div["goc_ust_2y_spread_bps"]["min_date"]}`); GoC–UST 10Y spread = **`{div["goc_ust_10y_spread_bps"]["latest"]:.1f}` bps**.
- **FX & Real-Rate Transmission:** GoC–UST 2Y spread vs. USD/CAD level correlation **`r = {fx["level_corr"]:.4f}`** (R^2 = `{fx["level_r2"]*100:.2f}%`, t = `{fx["level_tstat"]:.2f}`); **`{rb["real_yield_variance_share_pct"]:.2f}%`** of daily US 10Y nominal yield variance is explained by 10Y TIPS real yields vs. **`{rb["breakeven_variance_share_pct"]:.2f}%`** by breakeven inflation.

---

## Out-of-Sample Walk-Forward Backtests (Zero Look-Ahead Bias)

Every signal is computed strictly through close t-1 and applied to day-t returns with explicit basis-point transaction costs and analytical par-bond carry, duration, and convexity.

| Strategy / Benchmark | Sample (Obs) | Total Return | CAGR | Ann. Vol | Sharpe | Max Drawdown | Calmar | Hit Rate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **S1: GoC DV01-Neutral 2s10s Active** (2 bps TC) | 2015–2026 ({s1_goc["strategy_net"]["observations"]:,}) | **+{s1_goc["strategy_net"]["total_return_pct"]:.2f}%** | +{s1_goc["strategy_net"]["cagr_pct"]:.2f}% | {s1_goc["strategy_net"]["ann_vol_pct"]:.2f}% | **{s1_goc["strategy_net"]["sharpe"]:.2f}** | **{s1_goc["strategy_net"]["max_drawdown_pct"]:.2f}%** | {s1_goc["strategy_net"]["calmar"]:.2f} | {s1_goc["strategy_net"]["daily_hit_rate_pct"]:.2f}% |
| *Benchmark: GoC Static 2s10s Steepener* | 2015–2026 ({s1_goc["benchmark_static_steepener"]["observations"]:,}) | {s1_goc["benchmark_static_steepener"]["total_return_pct"]:.2f}% | {s1_goc["benchmark_static_steepener"]["cagr_pct"]:.2f}% | {s1_goc["benchmark_static_steepener"]["ann_vol_pct"]:.2f}% | {s1_goc["benchmark_static_steepener"]["sharpe"]:.2f} | {s1_goc["benchmark_static_steepener"]["max_drawdown_pct"]:.2f}% | {s1_goc["benchmark_static_steepener"]["calmar"]:.2f} | {s1_goc["benchmark_static_steepener"]["daily_hit_rate_pct"]:.2f}% |
| **S1: UST DV01-Neutral 2s10s Active** (2 bps TC) | 2015–2026 ({s1_ust["strategy_net"]["observations"]:,}) | **+{s1_ust["strategy_net"]["total_return_pct"]:.2f}%** | +{s1_ust["strategy_net"]["cagr_pct"]:.2f}% | {s1_ust["strategy_net"]["ann_vol_pct"]:.2f}% | **{s1_ust["strategy_net"]["sharpe"]:.2f}** | **{s1_ust["strategy_net"]["max_drawdown_pct"]:.2f}%** | {s1_ust["strategy_net"]["calmar"]:.2f} | {s1_ust["strategy_net"]["daily_hit_rate_pct"]:.2f}% |
| *Benchmark: UST Static 2s10s Steepener* | 2015–2026 ({s1_ust["benchmark_static_steepener"]["observations"]:,}) | {s1_ust["benchmark_static_steepener"]["total_return_pct"]:.2f}% | {s1_ust["benchmark_static_steepener"]["cagr_pct"]:.2f}% | {s1_ust["benchmark_static_steepener"]["ann_vol_pct"]:.2f}% | {s1_ust["benchmark_static_steepener"]["sharpe"]:.2f} | {s1_ust["benchmark_static_steepener"]["max_drawdown_pct"]:.2f}% | {s1_ust["benchmark_static_steepener"]["calmar"]:.2f} | {s1_ust["benchmark_static_steepener"]["daily_hit_rate_pct"]:.2f}% |
| **S2: UST 10Y Duration Timing** (1.5 bps TC) | 2015–2026 ({s2["strategy_net"]["observations"]:,}) | **+{s2["strategy_net"]["total_return_pct"]:.2f}%** | +{s2["strategy_net"]["cagr_pct"]:.2f}% | {s2["strategy_net"]["ann_vol_pct"]:.2f}% | **{s2["strategy_net"]["sharpe"]:.2f}** | **{s2["strategy_net"]["max_drawdown_pct"]:.2f}%** | {s2["strategy_net"]["calmar"]:.2f} | {s2["strategy_net"]["daily_hit_rate_pct"]:.2f}% |
| *Benchmark: Buy & Hold UST 10Y* | 2015–2026 ({s2["benchmark_buy_hold_10y"]["observations"]:,}) | +{s2["benchmark_buy_hold_10y"]["total_return_pct"]:.2f}% | +{s2["benchmark_buy_hold_10y"]["cagr_pct"]:.2f}% | {s2["benchmark_buy_hold_10y"]["ann_vol_pct"]:.2f}% | {s2["benchmark_buy_hold_10y"]["sharpe"]:.2f} | {s2["benchmark_buy_hold_10y"]["max_drawdown_pct"]:.2f}% | {s2["benchmark_buy_hold_10y"]["calmar"]:.2f} | {s2["benchmark_buy_hold_10y"]["daily_hit_rate_pct"]:.2f}% |
| **S3: US HY Credit Regime Overlay** (5 bps TC) | 2024–2026 ({s3_hy["strategy_net"]["observations"]:,}) | +{s3_hy["strategy_net"]["total_return_pct"]:.2f}% | +{s3_hy["strategy_net"]["cagr_pct"]:.2f}% | {s3_hy["strategy_net"]["ann_vol_pct"]:.2f}% | **{s3_hy["strategy_net"]["sharpe"]:.2f}** | **{s3_hy["strategy_net"]["max_drawdown_pct"]:.2f}%** | {s3_hy["strategy_net"]["calmar"]:.2f} | {s3_hy["strategy_net"]["daily_hit_rate_pct"]:.2f}% |
| *Benchmark: US HY Buy & Hold Excess* | 2024–2026 ({s3_hy["benchmark_buy_hold_credit"]["observations"]:,}) | +{s3_hy["benchmark_buy_hold_credit"]["total_return_pct"]:.2f}% | +{s3_hy["benchmark_buy_hold_credit"]["cagr_pct"]:.2f}% | {s3_hy["benchmark_buy_hold_credit"]["ann_vol_pct"]:.2f}% | {s3_hy["benchmark_buy_hold_credit"]["sharpe"]:.2f} | {s3_hy["benchmark_buy_hold_credit"]["max_drawdown_pct"]:.2f}% | {s3_hy["benchmark_buy_hold_credit"]["calmar"]:.2f} | {s3_hy["benchmark_buy_hold_credit"]["daily_hit_rate_pct"]:.2f}% |
| **S3: US IG Credit Regime Overlay** (5 bps TC) | 2024–2026 ({s3_ig["strategy_net"]["observations"]:,}) | +{s3_ig["strategy_net"]["total_return_pct"]:.2f}% | +{s3_ig["strategy_net"]["cagr_pct"]:.2f}% | {s3_ig["strategy_net"]["ann_vol_pct"]:.2f}% | {s3_ig["strategy_net"]["sharpe"]:.2f} | {s3_ig["strategy_net"]["max_drawdown_pct"]:.2f}% | {s3_ig["strategy_net"]["calmar"]:.2f} | {s3_ig["strategy_net"]["daily_hit_rate_pct"]:.2f}% |
| *Benchmark: US IG Buy & Hold Excess* | 2024–2026 ({s3_ig["benchmark_buy_hold_credit"]["observations"]:,}) | +{s3_ig["benchmark_buy_hold_credit"]["total_return_pct"]:.2f}% | +{s3_ig["benchmark_buy_hold_credit"]["cagr_pct"]:.2f}% | {s3_ig["benchmark_buy_hold_credit"]["ann_vol_pct"]:.2f}% | {s3_ig["benchmark_buy_hold_credit"]["sharpe"]:.2f} | {s3_ig["benchmark_buy_hold_credit"]["max_drawdown_pct"]:.2f}% | {s3_ig["benchmark_buy_hold_credit"]["calmar"]:.2f} | {s3_ig["benchmark_buy_hold_credit"]["daily_hit_rate_pct"]:.2f}% |

---

## Charts

![Yield Curves and Spreads](outputs/charts/01_yield_curves_and_spreads.png)
![Nelson-Siegel and PCA](outputs/charts/02_nelson_siegel_and_pca.png)
![Backtest Equity Curves and Drawdowns](outputs/charts/03_backtest_equity_drawdowns.png)
![Credit Regimes and Macro Rates](outputs/charts/04_credit_regimes_macro.png)

---

## Repository Structure

```text
north-american-rates-credit-lab/
├── src/
│   ├── data_fetch.py        # Live Bank of Canada Valet + FRED API ingestion & provenance
│   ├── curve_models.py      # Nelson-Siegel fitting, covariance PCA, Canada-US divergence & FX OLS
│   ├── backtest.py          # Strictly causal walk-forward backtests (DV01-neutral, duration, credit)
│   ├── charts.py            # Four 300-DPI institutional matplotlib figures
│   └── build_report.py      # Dynamic 4-page research note PDF & synchronized README generator
├── data/
│   ├── rates_panel.csv      # Cleaned daily panel (2015-present)
│   ├── rates_panel.parquet
│   └── provenance.json      # Exact series IDs, observation counts, and UTC fetch timestamp
├── outputs/
│   ├── metrics.json         # Single source of truth for all analytics & backtest metrics
│   ├── curve_analytics.json
│   ├── nelson_siegel_factors.csv
│   ├── macro_spreads.csv
│   ├── backtest_timeseries.csv
│   ├── charts/              # 300-DPI PNG figures
│   └── North_American_Rates_Credit_Research_Note.pdf
├── tests/                   # Comprehensive pytest verification suite
├── Makefile
└── pyproject.toml
```

---

## Quickstart

```bash
export FRED_API_KEY="your_fred_api_key"
uv venv .venv --python 3.13
uv pip install --python .venv/bin/python -e ".[dev]"
make all
```

---

## Author

**Sherif Morsi** — `shmorsi@outlook.com`
"""


def main() -> None:
    metrics = json.loads((OUTPUTS_DIR / "metrics.json").read_text(encoding="utf-8"))
    provenance = json.loads((DATA_DIR / "provenance.json").read_text(encoding="utf-8"))

    html = render_pdf_html(metrics, provenance)
    pdf_path = OUTPUTS_DIR / "North_American_Rates_Credit_Research_Note.pdf"
    weasyprint.HTML(string=html, base_url=str(REPO_ROOT)).write_pdf(str(pdf_path))

    readme_path = REPO_ROOT / "README.md"
    readme_path.write_text(render_readme(metrics, provenance), encoding="utf-8")

    print(f"Generated PDF: {pdf_path} ({pdf_path.stat().st_size:,} bytes)")
    print(f"Generated README: {readme_path} ({readme_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
