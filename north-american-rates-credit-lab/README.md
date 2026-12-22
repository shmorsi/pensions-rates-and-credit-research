# North American Rates & Credit Lab

## Investment Conviction Summary

- **Investment question:** How do Canada–US sovereign yield curves decompose across level, slope, and curvature, how tightly does the 2Y sovereign spread anchor USD/CAD, and do strictly causal walk-forward rates and credit rules survive transaction costs?
- **Stated view:** Historic BoC–Fed policy divergence has pushed GoC–UST 2Y and 10Y discounts to deep levels tightly correlated with USD/CAD, while US 10Y nominal yield variance is driven predominantly by real TIPS yields. In strictly causal walk-forward tests net of costs, **GoC 2s10s steepening (Sharpe 0.42 vs. −0.16 static)** and **US HY drawdown overlays (max DD −3.08% vs. −6.38%, Sharpe 0.70 vs. 0.68 at lower total return +5.83% vs. +7.94%)** add risk-control value, whereas **UST 10Y duration timing (Sharpe 0.04)** and **US IG credit timing (Sharpe 0.23 vs. 0.55 B&H, +0.76% vs. +2.40%)** show that high turnover erodes excess carry in tight-spread regimes.
- **Evidence:** 17 live daily series from Bank of Canada Valet and FRED (2015–2026, 3,045 business days); Diebold–Li Nelson–Siegel fits (mean daily RMSE 2.87 bps GoC, 1.75 bps UST); PCA (>98.6% variance explained); 44/44 automated tests passing.
- **Key risks:** Transaction-cost drag on high-turnover overlays, short 2024–2026 credit OAS sample (741 days without a full recession), and BoC–Fed reaction-function shifts.
- **What would change the view (invalidation):** BoC–Fed spread convergence driven by Canadian productivity recovery, or a recessionary widening in HY/IG OAS >200 bps testing out-of-sample overlay resilience.


Quantitative fixed-income research pipeline modeling **Government of Canada (GoC)** and **US Treasury (UST)** sovereign yield curves, Canada–US central-bank divergence, real-yield vs. breakeven decomposition, and strictly out-of-sample walk-forward rates & credit strategies—powered 100% by live **Bank of Canada Valet API** and **FRED API** data.

> **Research Note PDF:** [`outputs/North_American_Rates_Credit_Research_Note.pdf`](outputs/North_American_Rates_Credit_Research_Note.pdf)

---

## For a rates or strats reader: decision, out-of-sample evidence, limitations

Signals use data through the prior close, trade the next day, and pay explicit transaction costs. Each rule is compared with the passive position it would replace.

| Decision | Out-of-sample walk-forward result, net of costs | Reading |
|---|---|---|
| Trade the GoC 2s10s curve actively instead of holding a static steepener? | Active DV01-neutral rule: +11.51% total, Sharpe 0.42, max drawdown -3.97%. Static steepener: -8.37%, Sharpe -0.16, max drawdown -19.11%. | The active rule added value and cut the drawdown. This is the strongest rates result in the lab. |
| Trade the UST 2s10s curve actively? | Active: +4.06%, Sharpe 0.14. Static: -13.77%, Sharpe -0.24. | Better than the static position, but the Sharpe ratio is low. |
| Time 10-year Treasury duration? | Timing: +30.28%, Sharpe 0.04, max drawdown -12.29%. Buy and hold: +10.83%, Sharpe -0.15, max drawdown -27.01%. | Higher total return and a smaller drawdown, but a Sharpe ratio near zero: not a reliable source of risk-adjusted return. |
| Overlay a credit regime rule on US high yield? | Overlay: +5.83%, Sharpe 0.70, max drawdown -3.08%. Buy and hold: +7.94%, Sharpe 0.68, max drawdown -6.38%. | Lower return for roughly half the drawdown and a similar Sharpe ratio: a risk-control choice, not extra return. |
| Overlay the same rule on US investment grade? | Overlay: +0.76%, Sharpe 0.23. Buy and hold: +2.40%, Sharpe 0.55. | The overlay lost to buy and hold. Do not use it for IG. |

**Limitations that bear on the decision.** The credit samples cover 2024-2026 only (741 days, no full recession); the backtests do not report significance tests for the Sharpe differences; and turnover costs weigh on the timing rules. Curve and FX relationships are associations, not causal estimates.

## Verified Headline Results (2015-01-02 to 2026-12-16)

- **Live Dataset:** `3,045` daily sovereign trading days across `17` live BoC Valet & FRED series (`2,536` USD/CAD days from `2017-01-03`; `762` US IG/HY OAS days from `2023-12-19`).
- **Nelson-Siegel Curve Fit:** GoC 6-tenor mean daily RMSE = **`2.87` bps** (pooled `3.28` bps, lambda* = `0.4262`); UST 4-tenor mean daily RMSE = **`1.75` bps** (pooled `2.10` bps, lambda* = `0.3445`).
- **PCA Factor Decomposition (Daily Yield Changes):**
  - **GoC (6 tenors, `2,923` obs):** PC1 Level **`90.02%`**, PC2 Slope **`7.36%`**, PC3 Curvature **`1.30%`** (cumulative **`98.68%`**).
  - **UST (4 tenors, `2,934` obs):** PC1 Level **`86.72%`**, PC2 Slope **`11.32%`**, PC3 Curvature **`1.55%`** (cumulative **`99.58%`**).
- **Canada–US Divergence (2026-12-16):** BoC–Fed policy spread = **`-139.0` bps**; GoC–UST 2Y spread = **`-158.0` bps** (min `-170.0` bps on `2025-02-03`); GoC–UST 10Y spread = **`-132.0` bps**.
- **FX & Real-Rate Transmission:** GoC–UST 2Y spread vs. USD/CAD level correlation **`r = -0.7405`** (R^2 = `54.84%`, t = `-55.47`); **`75.03%`** of daily US 10Y nominal yield variance is explained by 10Y TIPS real yields vs. **`24.97%`** by breakeven inflation.

---

## Out-of-Sample Walk-Forward Backtests (Zero Look-Ahead Bias)

Every signal is computed strictly through close t-1 and applied to day-t returns with explicit basis-point transaction costs and analytical par-bond carry, duration, and convexity.

| Strategy / Benchmark | Sample (Obs) | Total Return | CAGR | Ann. Vol | Sharpe | Max Drawdown | Calmar | Hit Rate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **S1: GoC DV01-Neutral 2s10s Active** (2 bps TC) | 2015–2026 (2,918) | **+11.51%** | +0.95% | 2.30% | **0.42** | **-3.97%** | 0.24 | 45.61% |
| *Benchmark: GoC Static 2s10s Steepener* | 2015–2026 (2,918) | -8.37% | -0.75% | 4.15% | -0.16 | -19.11% | -0.04 | 46.44% |
| **S1: UST DV01-Neutral 2s10s Active** (2 bps TC) | 2015–2026 (2,918) | **+4.06%** | +0.34% | 2.74% | **0.14** | **-7.39%** | 0.05 | 45.65% |
| *Benchmark: UST Static 2s10s Steepener* | 2015–2026 (2,918) | -13.77% | -1.27% | 4.85% | -0.24 | -18.87% | -0.07 | 47.91% |
| **S2: UST 10Y Duration Timing** (1.5 bps TC) | 2015–2026 (2,918) | **+30.28%** | +2.31% | 4.77% | **0.04** | **-12.29%** | 0.19 | 60.93% |
| *Benchmark: Buy & Hold UST 10Y* | 2015–2026 (2,918) | +10.83% | +0.89% | 7.14% | -0.15 | -27.01% | 0.03 | 54.97% |
| **S3: US HY Credit Regime Overlay** (5 bps TC) | 2024–2026 (741) | +5.83% | +1.95% | 2.80% | **0.70** | **-3.08%** | 0.63 | 56.41% |
| *Benchmark: US HY Buy & Hold Excess* | 2024–2026 (741) | +7.94% | +2.63% | 3.92% | 0.68 | -6.38% | 0.41 | 57.09% |
| **S3: US IG Credit Regime Overlay** (5 bps TC) | 2024–2026 (741) | +0.76% | +0.26% | 1.14% | 0.23 | -2.35% | 0.11 | 64.10% |
| *Benchmark: US IG Buy & Hold Excess* | 2024–2026 (741) | +2.40% | +0.81% | 1.49% | 0.55 | -2.70% | 0.30 | 71.66% |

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
