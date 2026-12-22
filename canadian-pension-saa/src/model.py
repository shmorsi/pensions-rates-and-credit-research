"""10-Year Strategic Asset Allocation, FX Hedging & Liquidity Stress Model for a Hypothetical C$100B Canadian DB Pension Fund."""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "outputs"
OUT.mkdir(parents=True, exist_ok=True)


def run_saa() -> dict:
    mkt = json.loads((DATA / "market_anchors.json").read_text())
    goc10 = mkt["goc_10y"]["value"] / 100.0
    goc30 = mkt["goc_long"]["value"] / 100.0
    boc = mkt["boc_policy_rate"]["value"] / 100.0
    ust10_real = mkt["ust_10y_real"]["value"] / 100.0

    aum_bn = 100.0
    liab_bn = 92.6
    funded_ratio_0 = aum_bn / liab_bn
    liab_dur = 15.2
    hurdle_ret = 0.062

    assets = [
        {"name": "Global Public Equities", "code": "EQ", "exp_ret": goc10 + 0.043, "vol": 0.155, "dur": 0.0, "liq_tier": 1, "policy_w": 0.24, "ref_w": 0.65},
        {"name": "Private Equity", "code": "PE", "exp_ret": goc10 + 0.063, "vol": 0.195, "dur": 0.0, "liq_tier": 3, "policy_w": 0.14, "ref_w": 0.00},
        {"name": "Core Infrastructure", "code": "INFRA", "exp_ret": goc10 + 0.041, "vol": 0.110, "dur": 4.0, "liq_tier": 3, "policy_w": 0.15, "ref_w": 0.00},
        {"name": "Core Real Estate", "code": "RE", "exp_ret": goc10 + 0.032, "vol": 0.105, "dur": 3.0, "liq_tier": 3, "policy_w": 0.09, "ref_w": 0.00},
        {"name": "Private Credit", "code": "PC", "exp_ret": goc10 + 0.044, "vol": 0.095, "dur": 1.0, "liq_tier": 3, "policy_w": 0.10, "ref_w": 0.00},
        {"name": "Nominal Sovereign Bonds (LDI)", "code": "NOM", "exp_ret": goc30 + 0.002, "vol": 0.115, "dur": 16.5, "liq_tier": 1, "policy_w": 0.16, "ref_w": 0.35},
        {"name": "Inflation-Linked Bonds (RRB/TIPS)", "code": "ILB", "exp_ret": max(ust10_real, 0.015) + 0.022, "vol": 0.095, "dur": 13.0, "liq_tier": 1, "policy_w": 0.08, "ref_w": 0.00},
        {"name": "Cash & Collateral Buffer", "code": "CASH", "exp_ret": boc, "vol": 0.010, "dur": 0.2, "liq_tier": 1, "policy_w": 0.04, "ref_w": 0.00},
    ]

    corr = np.array([
        [1.00, 0.80, 0.45, 0.42, 0.62, 0.05, 0.15, 0.00],
        [0.80, 1.00, 0.48, 0.45, 0.65, 0.02, 0.12, 0.00],
        [0.45, 0.48, 1.00, 0.55, 0.45, 0.25, 0.42, 0.00],
        [0.42, 0.45, 0.55, 1.00, 0.42, 0.20, 0.38, 0.00],
        [0.62, 0.65, 0.45, 0.42, 1.00, 0.08, 0.15, 0.05],
        [0.05, 0.02, 0.25, 0.20, 0.08, 1.00, 0.72, 0.10],
        [0.15, 0.12, 0.42, 0.38, 0.15, 0.72, 1.00, 0.10],
        [0.00, 0.00, 0.00, 0.00, 0.05, 0.10, 0.10, 1.00],
    ])

    mu = np.array([a["exp_ret"] for a in assets])
    vols = np.array([a["vol"] for a in assets])
    cov = np.outer(vols, vols) * corr
    w_pol = np.array([a["policy_w"] for a in assets])
    w_ref = np.array([a["ref_w"] for a in assets])
    durs = np.array([a["dur"] for a in assets])

    def port_stats(w: np.ndarray) -> dict:
        ret = float(w @ mu)
        vol = float(np.sqrt(w @ cov @ w))
        sharpe = (ret - boc) / vol
        dur = float(w @ durs)
        mrc = (cov @ w) / vol
        rc_pct = (w * mrc) / vol * 100.0
        w_liab = np.array([0, 0, 0, 0, 0, 0.92, 0.08, 0.0])
        diff = w - (1.0 / funded_ratio_0) * w_liab
        surplus_vol = float(np.sqrt(diff @ cov @ diff))
        illiquid_pct = float(sum(w[i] for i, a in enumerate(assets) if a["liq_tier"] == 3) * 100.0)
        return {
            "exp_ret_pct": round(ret * 100, 2),
            "vol_pct": round(vol * 100, 2),
            "sharpe": round(sharpe, 2),
            "duration_yrs": round(dur, 2),
            "surplus_vol_pct": round(surplus_vol * 100, 2),
            "illiquid_pct": round(illiquid_pct, 1),
            "risk_contrib_pct": [round(float(x), 1) for x in rc_pct],
        }

    pol_stats = port_stats(w_pol)
    ref_stats = port_stats(w_ref)
    active_w = w_pol - w_ref
    te_bps = round(float(np.sqrt(active_w @ cov @ active_w)) * 10000, 0)

    fx_exp, fx_vol, fx_eq_corr = 0.35, 0.078, -0.42
    fx_grid = []
    for h_pct in [0, 25, 50, 75, 100]:
        unhedged = fx_exp * (1.0 - h_pct / 100.0)
        base_v = pol_stats["vol_pct"] / 100.0
        tot_v = np.sqrt(base_v**2 + (unhedged * fx_vol)**2 + 2 * base_v * (unhedged * fx_vol) * fx_eq_corr)
        fx_margin_bn = aum_bn * (fx_exp * (h_pct / 100.0)) * 0.10
        fx_grid.append({
            "hedge_ratio_pct": h_pct,
            "total_fund_vol_pct": round(float(tot_v * 100), 2),
            "fx_margin_call_10pct_cad_drop_bn": round(float(fx_margin_bn), 2),
        })

    stress_defs = [
        ("2022 LDI-Style Rapid Rate Spike (+200 bps)", np.array([-0.14, -0.10, -0.06, -0.09, -0.04, -0.25, -0.19, 0.04]), -0.22),
        ("2008 GFC Equity Crash (-40% EQ, -150 bps Rates)", np.array([-0.40, -0.28, -0.12, -0.18, -0.16, 0.22, 0.14, 0.02]), 0.20),
        ("1970s Stagflation (+300 bps CPI, +150 bps Rates)", np.array([-0.20, -0.15, 0.04, 0.02, -0.08, -0.19, 0.03, 0.05]), -0.08),
        ("US–China Geopolitical Supply Shock", np.array([-0.25, -0.18, -0.05, -0.10, -0.12, -0.08, 0.02, 0.04]), -0.06),
    ]
    stress_results = []
    for name, shocks, liab_shock in stress_defs:
        pol_ret = float(w_pol @ shocks)
        ref_ret = float(w_ref @ shocks)
        pol_fr = funded_ratio_0 * (1 + pol_ret) / (1 + liab_shock)
        ref_fr = funded_ratio_0 * (1 + ref_ret) / (1 + liab_shock)
        stress_results.append({
            "scenario": name,
            "policy_ret_pct": round(pol_ret * 100, 1),
            "ref_ret_pct": round(ref_ret * 100, 1),
            "liab_chg_pct": round(liab_shock * 100, 1),
            "policy_funded_ratio_pct": round(pol_fr * 100, 1),
            "ref_funded_ratio_pct": round(ref_fr * 100, 1),
            "policy_aum_chg_bn": round(aum_bn * pol_ret, 1),
        })

    out = {
        "market_anchors": mkt,
        "fund_profile": {
            "aum_cad_bn": aum_bn,
            "liabilities_cad_bn": liab_bn,
            "initial_funded_ratio_pct": round(funded_ratio_0 * 100, 1),
            "liability_duration_yrs": liab_dur,
            "return_objective_pct": round(hurdle_ret * 100, 2),
        },
        "assets": [
            {
                "name": a["name"],
                "code": a["code"],
                "exp_ret_pct": round(a["exp_ret"] * 100, 2),
                "vol_pct": round(a["vol"] * 100, 1),
                "policy_w_pct": round(a["policy_w"] * 100, 1),
                "ref_w_pct": round(a["ref_w"] * 100, 1),
                "risk_contrib_pct": pol_stats["risk_contrib_pct"][i],
                "liq_tier": a["liq_tier"],
            }
            for i, a in enumerate(assets)
        ],
        "policy_saa": pol_stats,
        "reference_65_35": ref_stats,
        "tracking_error_bps": int(te_bps),
        "fx_hedging": fx_grid,
        "stress_tests": stress_results,
    }
    (OUT / "saa_metrics.json").write_text(json.dumps(out, indent=2))
    print(f"SAA complete: Policy Ret={pol_stats['exp_ret_pct']}%, Vol={pol_stats['vol_pct']}%, Sharpe={pol_stats['sharpe']} (vs Ref {ref_stats['exp_ret_pct']}% / {ref_stats['vol_pct']}% / Sharpe {ref_stats['sharpe']})")
    return out


if __name__ == "__main__":
    run_saa()
