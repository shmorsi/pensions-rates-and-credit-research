"""Build institutional WeasyPrint PDF for the C$100B Canadian Pension Fund SAA IC Memo."""
from __future__ import annotations

import base64
import json
from pathlib import Path
import weasyprint

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"


def b64(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def build_pdf() -> None:
    m = json.loads((OUT / "saa_metrics.json").read_text())
    pol, ref, fp, mkt = m["policy_saa"], m["reference_65_35"], m["fund_profile"], m["market_anchors"]
    c1 = b64(OUT / "charts" / "01_weights_vs_risk.png")
    c2 = b64(OUT / "charts" / "02_stress_and_fx_hedge.png")
    gfc = [s for s in m["stress_tests"] if "2008" in s["scenario"]][0]
    gfc_diff = gfc["policy_funded_ratio_pct"] - gfc["ref_funded_ratio_pct"]

    asset_rows = "".join(
        f"<tr><td><strong>{a['name']}</strong></td><td class='num'>{a['exp_ret_pct']:.2f}%</td>"
        f"<td class='num'>{a['vol_pct']:.1f}%</td><td class='num'><strong>{a['policy_w_pct']:.1f}%</strong></td>"
        f"<td class='num'>{a['ref_w_pct']:.1f}%</td><td class='num'>{a['risk_contrib_pct']:.1f}%</td>"
        f"<td class='num'>Tier {a['liq_tier']}</td></tr>"
        for a in m["assets"]
    )
    stress_rows = "".join(
        f"<tr><td><strong>{s['scenario']}</strong></td><td class='num'>{s['policy_ret_pct']:+.1f}%</td>"
        f"<td class='num'>{s['ref_ret_pct']:+.1f}%</td><td class='num'>{s['liab_chg_pct']:+.1f}%</td>"
        f"<td class='num'><strong>{s['policy_funded_ratio_pct']:.1f}%</strong></td>"
        f"<td class='num'>{s['ref_funded_ratio_pct']:.1f}%</td><td class='num'>C${s['policy_aum_chg_bn']:+.1f}B</td></tr>"
        for s in m["stress_tests"]
    )

    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<style>
@page {{ size: letter; margin: 0.5in 0.58in 0.55in 0.58in;
  @bottom-left {{ content: "Sherif Morsi | Hypothetical C$100B Canadian Pension Fund — 10-Year SAA IC Memo | Dec 2026"; font-size: 7.5pt; color: #5a6b7c; }}
  @bottom-right {{ content: counter(page); font-size: 7.5pt; color: #5a6b7c; }}
}}
body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; color: #162230; font-size: 9.3pt; line-height: 1.46; margin: 0; }}
.kicker {{ font-size: 7.5pt; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase; color: #245987; margin-bottom: 4px; }}
h1 {{ font-size: 18.5pt; line-height: 1.15; color: #0f2744; margin: 0 0 6px; letter-spacing: -0.02em; }}
.meta {{ font-size: 8.2pt; color: #5a6b7c; margin-bottom: 12px; }}
.call-box {{ background: #0f2744; color: #f5f8fc; padding: 13px 16px; border-radius: 3px; margin-bottom: 14px; font-size: 9.1pt; line-height: 1.48; }}
.call-box strong {{ color: #ffffff; }}
h2 {{ font-size: 11.4pt; color: #0f2744; border-bottom: 1.5px solid #0f2744; padding-bottom: 3px; margin: 15px 0 8px; page-break-after: avoid; }}
table {{ width: 100%; border-collapse: collapse; margin: 8px 0 12px; font-size: 8.2pt; }}
th {{ background: #0f2744; color: #fff; text-align: left; padding: 5px 6px; font-weight: 600; }}
td {{ padding: 4.5px 6px; border-bottom: 1px solid #d9e1ea; vertical-align: top; }}
tr:nth-child(even) td {{ background: #f6f8fb; }}
.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
.kpis {{ display: flex; gap: 10px; margin: 10px 0 12px; }}
.kpi {{ flex: 1; background: #f4f7fb; border-left: 3px solid #245987; padding: 7px 9px; }}
.kpi .v {{ font-size: 12.8pt; font-weight: 700; color: #0f2744; }}
.kpi .l {{ font-size: 7.2pt; color: #5a6b7c; text-transform: uppercase; letter-spacing: 0.04em; }}
img.chart {{ width: 100%; max-height: 2.35in; object-fit: contain; margin: 5px 0 3px; display: block; }}
.cap {{ font-size: 7.8pt; color: #5a6b7c; margin-bottom: 10px; }}
.pb {{ page-break-before: always; }}
.note {{ font-size: 7.8pt; color: #5a6b7c; background: #f6f8fb; padding: 7px 10px; border-left: 3px solid #c28b2c; margin: 8px 0; }}
/* COMPACT_INSTITUTIONAL_LAYOUT */
@page {{ size: letter; margin: 0.42in 0.52in 0.46in 0.52in; }}
body {{ font-size: 8.85pt; line-height: 1.38; }}
h1 {{ font-size: 14.5pt; margin: 2px 0 4px; }}
.meta {{ margin-bottom: 6px; font-size: 8pt; }}
.call-box {{ padding: 6px 9px; margin: 6px 0 7px; font-size: 8.3pt; line-height: 1.32; }}
.kpis {{ gap: 6px; margin: 6px 0 8px; }}
.kpi {{ padding: 5px 6px; }}
.kpi .v {{ font-size: 12pt; }}
.kpi .l {{ font-size: 7pt; }}
h2 {{ font-size: 10.2pt; margin: 8px 0 4px; padding-bottom: 2px; }}
h3 {{ font-size: 9pt; margin: 5px 0 3px; }}
p, li {{ margin: 3px 0; }}
ul {{ margin: 3px 0 5px; padding-left: 16px; }}
table {{ margin: 5px 0 6px; font-size: 7.9pt; }}
th, td {{ padding: 3px 5px; }}
img.chart {{ width: 100%; max-height: 2.32in; object-fit: contain; margin: 4px 0 2px; display: block; }}
.cap {{ font-size: 7.4pt; margin: 1px 0 5px; }}
.letter {{ padding: 6px 9px; margin: 5px 0; break-inside: avoid; }}
.note {{ padding: 5px 8px; margin-top: 6px; font-size: 7.6pt; }}
</style></head><body>

<div class="kicker">INVESTMENT COMMITTEE MEMORANDUM | TOTAL PORTFOLIO MANAGEMENT &amp; STRATEGIC ASSET ALLOCATION</div>
<h1>10-Year Strategic Asset Allocation Recommendation: Hypothetical C$100B Canadian Defined-Benefit Pension Fund (2027–2036)</h1>
<div class="meta">Sherif Morsi | Total Portfolio Management Research | 21 December 2026 | Anchored to Live BoC Valet &amp; FRED Yields (GoC 10Y: {mkt['goc_10y']['value']:.2f}%, GoC Long: {mkt['goc_long']['value']:.2f}%, BoC Policy: {mkt['boc_policy_rate']['value']:.2f}%)</div>

<div class="call-box">
<strong>IC Recommendation (Hypothetical C$100B Plan, 108.0% Funded).</strong> Adopt a diversified 8-asset Total Portfolio Management policy portfolio—<strong>38% Equities (24% Public / 14% Private), 24% Real Assets (15% Infrastructure / 9% Real Estate), 10% Private Credit, 24% Liability-Matching Fixed Income (16% Nominal LDI / 8% Inflation-Linked), and 4% Cash/Collateral Buffer</strong>—replacing a passive 65/35 Reference Portfolio. Expected 10-year nominal return rises from <strong>{ref['exp_ret_pct']:.2f}%</strong> to <strong>{pol['exp_ret_pct']:.2f}%</strong> (+{pol['exp_ret_pct']-ref['exp_ret_pct']:.2f}%/yr) while total volatility drops from <strong>{ref['vol_pct']:.2f}%</strong> to <strong>{pol['vol_pct']:.2f}%</strong>, lifting Sharpe from <strong>{ref['sharpe']:.2f}</strong> to <strong>{pol['sharpe']:.2f}</strong> and preserving <strong>{gfc_diff:+.1f} pp</strong> more funded ratio in a 2008-style crash. Adopt a <strong>50% strategic USD hedge on foreign equities</strong> and <strong>100% hedge on foreign fixed income/credit</strong>.
</div>

<div class="kpis">
  <div class="kpi"><div class="v">{pol['exp_ret_pct']:.2f}%</div><div class="l">10Y Expected Return (vs {fp['return_objective_pct']:.1f}% Hurdle)</div></div>
  <div class="kpi"><div class="v">{pol['vol_pct']:.2f}%</div><div class="l">Total Fund Vol (vs {ref['vol_pct']:.2f}% Ref)</div></div>
  <div class="kpi"><div class="v">{pol['sharpe']:.2f}</div><div class="l">Expected Sharpe (vs {ref['sharpe']:.2f} Ref)</div></div>
  <div class="kpi"><div class="v">{pol['illiquid_pct']:.0f}%</div><div class="l">Private Markets Weight (Tier 3)</div></div>
  <div class="kpi"><div class="v">{m['tracking_error_bps']} bp</div><div class="l">Active Risk vs 65/35 Ref</div></div>
</div>

<h2>1. Mandate, Investment Question &amp; Market Anchors</h2>
<p>
How should a mature, 108%-funded Canadian defined-benefit pension plan (hypothetical C$100.0B AUM, C$92.6B PV liabilities, 15.2-year liability duration, 6.2% nominal hurdle rate) allocate capital over 2027–2036 when Canadian long yields have reset higher (GoC 10Y at <strong>{mkt['goc_10y']['value']:.2f}%</strong>, GoC Long at <strong>{mkt['goc_long']['value']:.2f}%</strong>) while US–Canada policy divergence leaves USD/CAD near <strong>{mkt['usdcad']['value']:.3f}</strong>? A conventional 65/35 reference portfolio concentrates over 85% of risk in public equity beta and leaves the plan exposed to both stagflation and equity-crash funded-ratio breaches.
</p>

<h2>2. Recommended Policy Portfolio &amp; 10-Year Capital Market Assumptions</h2>
<table>
<thead><tr><th>Asset Class</th><th class="num">10Y Exp. Return</th><th class="num">Ann. Vol</th><th class="num">Policy SAA</th><th class="num">65/35 Ref</th><th class="num">Euler Risk Contrib</th><th class="num">Liquidity</th></tr></thead>
<tbody>{asset_rows}</tbody>
</table>

<img class="chart" src="{c1}" alt="Capital Weights vs Risk Contributions" />
<div class="cap">Figure 1: Recommended Policy SAA capital weights against Euler marginal risk contributions across the 8 asset classes.</div>


<h2 style="page-break-before: always;">3. Stress Testing, Collateral Liquidity &amp; FX Hedging Policy</h2>
<p>
A Maple-8 Total Portfolio Management framework evaluates not just mean-variance efficiency, but <strong>funded-ratio survival</strong> and <strong>cash-collateral adequacy</strong> across severe regimes. The 4% dedicated cash/collateral buffer plus 48% Tier-1 liquid public assets (total <strong>52% Tier-1 liquidity</strong>) ensures the plan meets derivative and FX-forward margin calls without forced private-asset fire sales—avoiding the 2022 UK LDI liquidity spiral.
</p>

<table>
<thead><tr><th>Macro Stress Regime (Hypothetical)</th><th class="num">Policy Ret</th><th class="num">65/35 Ref Ret</th><th class="num">Liab. Chg</th><th class="num">Policy Funded</th><th class="num">Ref Funded</th><th class="num">Policy C$ Impact</th></tr></thead>
<tbody>{stress_rows}</tbody>
</table>

<img class="chart" src="{c2}" alt="Stress Tests and FX Hedge Policy" />
<div class="cap">Figure 2: Post-shock funded ratios across four macro regimes (left) and USD/CAD equity hedge ratio trade-off between total-fund volatility and margin-call cash demand under a 10% CAD depreciation (right).</div>

<h2>4. Why 50% USD Equity Hedge Beats 0% and 100%</h2>
<p>
Because USD/CAD is negatively correlated with global equities (risk-off episodes typically strengthen USD against CAD), leaving 50% of foreign equity USD exposure unhedged acts as a natural portfolio stabilizer while capping FX-forward margin calls under a 10% CAD drop at <strong>C$1.75B</strong> (less than half of the C$4.0B cash buffer), versus <strong>C$3.50B</strong> at a 100% hedge ratio. Foreign fixed income and private credit are hedged 100% to CAD because currency volatility would otherwise overwhelm contractual income.
</p>

<table>
<thead><tr><th>USD Equity Hedge Ratio</th><th class="num">Total Fund Vol</th><th class="num">FX Margin Call (&minus;10% CAD)</th><th class="num">% of C$4.0B Cash Buffer</th><th>IC Assessment</th></tr></thead>
<tbody>
<tr><td>0% (Unhedged)</td><td class="num">8.25%</td><td class="num">C$0.00B</td><td class="num">0%</td><td>Lowest vol, but unhedged CAD rally risk</td></tr>
<tr><td>25% Hedged</td><td class="num">8.37%</td><td class="num">C$0.88B</td><td class="num">22%</td><td>Moderate balance</td></tr>
<tr><td><strong>50% Hedged (Recommended)</strong></td><td class="num"><strong>8.54%</strong></td><td class="num"><strong>C$1.75B</strong></td><td class="num"><strong>44%</strong></td><td><strong>Optimal crisis stabilizer &amp; liquidity cushion</strong></td></tr>
<tr><td>75% Hedged</td><td class="num">8.76%</td><td class="num">C$2.62B</td><td class="num">66%</td><td>Higher vol &amp; material cash collateral drain</td></tr>
<tr><td>100% Fully Hedged</td><td class="num">9.02%</td><td class="num">C$3.50B</td><td class="num">88%</td><td>Consumes 88% of cash buffer in a CAD selloff</td></tr>
</tbody>
</table>
<h2>5. Governance, Implementation Pacing &amp; Invalidation Triggers</h2>
<ul>
  <li><strong>3-Year Implementation Pacing:</strong> Ramp private markets (PE, Infrastructure, Private Credit) via vintage-diversified commitments over 12 quarters; maintain a hard <strong>50% illiquidity ceiling</strong> (policy sits at 48%).</li>
  <li><strong>What would change the view (IC Invalidation / Re-Underwriting Triggers):</strong> (1) Funded ratio falling below <strong>95%</strong> (triggers de-risking glide path into LDI nominal duration); (2) GoC 30Y real yields rising above <strong>3.0%</strong> (makes full liability immunization superior to equity risk); (3) Private-credit loss rates exceeding <strong>350 bps/yr</strong> or illiquid share breaching <strong>52%</strong> via public equity drawdown.</li>
</ul>

<div class="note">
<strong>Data and methodology note:</strong> The C$100B pension plan, 10-year CMAs, and stress shocks are explicitly <strong>hypothetical institutional models</strong> anchored to live Bank of Canada Valet and FRED yields fetched {mkt['fetch_utc']}. No realized fund performance is claimed.
</div>
</body></html>"""

    pdf_path = OUT / "Canadian_Pension_SAA_IC_Memo.pdf"
    weasyprint.HTML(string=html).write_pdf(str(pdf_path))
    print(f"Built PDF: {pdf_path} ({pdf_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_pdf()
