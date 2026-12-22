"""Verification suite for Canadian Pension Fund SAA IC Memo."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_weights_and_risk_sum_to_100():
    m = json.loads((ROOT / "outputs" / "saa_metrics.json").read_text())
    assert abs(sum(a["policy_w_pct"] for a in m["assets"]) - 100.0) < 0.05
    assert abs(sum(a["ref_w_pct"] for a in m["assets"]) - 100.0) < 0.05
    assert abs(sum(a["risk_contrib_pct"] for a in m["assets"]) - 100.0) < 0.3


def test_policy_beats_reference_on_sharpe_and_vol():
    m = json.loads((ROOT / "outputs" / "saa_metrics.json").read_text())
    assert m["policy_saa"]["sharpe"] > m["reference_65_35"]["sharpe"]
    assert m["policy_saa"]["vol_pct"] < m["reference_65_35"]["vol_pct"]
    assert m["policy_saa"]["exp_ret_pct"] > m["fund_profile"]["return_objective_pct"]


def test_pdf_and_charts_exist():
    assert (ROOT / "outputs" / "Canadian_Pension_SAA_IC_Memo.pdf").stat().st_size > 50_000
    assert (ROOT / "outputs" / "charts" / "01_weights_vs_risk.png").exists()
    assert (ROOT / "outputs" / "charts" / "02_stress_and_fx_hedge.png").exists()
