# Canadian Pension Fund Strategic Asset Allocation (Hypothetical C$100B IC Memo)

*10-year Total Portfolio Management & Strategic Asset Allocation recommendation for a hypothetical C$100B Canadian defined-benefit pension fund (2027–2036), anchored to live Bank of Canada Valet and FRED yields.*

## Investment Conviction Summary

- **Investment question:** How should a mature, 108%-funded C$100B Canadian DB pension fund (15.2-year liability duration, 6.2% return hurdle) allocate across public equities, private markets, real assets, and LDI fixed income over 2027–2036?
- **Stated view:** Replace a passive 65/35 Reference Portfolio with an 8-asset Maple-8 Total Portfolio Management allocation (**24% Public Equities, 14% Private Equity, 15% Core Infrastructure, 9% Core Real Estate, 10% Private Credit, 16% Nominal LDI Bonds, 8% Inflation-Linked Bonds, 4% Cash/Collateral Buffer**) paired with a **50% USD equity hedge** and **100% foreign fixed-income hedge**. Expected 10-year return rises while total volatility drops sharply, improving funded-ratio resilience across both 2008-style equity crashes and 1970s-style stagflation.
- **Evidence:** Live Bank of Canada Valet (`V39079`, `BD.CDN.10YR.DQ.YLD`, `BD.CDN.LONG.DQ.YLD`) and FRED (`DGS10`, `DFII10`, `DEXCAUS`, `BAMLH0A0HYM2`) yield anchors; Euler marginal risk-contribution decomposition; USD/CAD hedge-ratio vs. margin-call liquidity analysis; and 4 institutional stress regimes (2022 LDI rate spike, 2008 GFC, 1970s stagflation, US–China geopolitical supply shock).
- **Key risks:** Denominator effect pushing private markets above the 50% illiquidity cap during equity drawdowns, private-credit default cycle, and FX-forward collateral calls during sharp CAD sell-offs.
- **What would change the view (invalidation):** Funded ratio falling below **95%** (triggers LDI de-risking glide path), GoC 30Y real yields exceeding **3.0%** (makes full liability immunization superior), or private-credit losses exceeding **350 bps/yr**.

> **Disclosure:** Explicitly a **hypothetical** C$100B pension portfolio and scenario analysis built on live public yield anchors; no realized fund performance is claimed.

## Charts

![Capital Weights vs Risk Contributions](outputs/charts/01_weights_vs_risk.png)
![Stress Tests and FX Hedge Policy](outputs/charts/02_stress_and_fx_hedge.png)

## Artifacts

| File | Description |
|---|---|
| [`outputs/Canadian_Pension_SAA_IC_Memo.pdf`](outputs/Canadian_Pension_SAA_IC_Memo.pdf) | Institutional Investment Committee Memorandum PDF |
| `src/fetch_data.py` | Live Bank of Canada Valet & FRED yield-anchor ingestion |
| `src/model.py` | 8-asset SAA, Euler risk decomposition, FX hedging & 4-regime stress engine |
| `src/charts.py` | 300-DPI institutional charts |
| `src/build_report.py` | WeasyPrint IC Memo PDF builder |
| `tests/test_saa.py` | Pytest verification suite |

## Author

**Sherif Morsi** · [Portfolio](https://shmorsi.github.io/) · [GitHub](https://github.com/shmorsi) · [LinkedIn](https://www.linkedin.com/in/sherifmorsi-ai/)
