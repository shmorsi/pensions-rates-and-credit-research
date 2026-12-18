"""Comprehensive pytest suite for North American Rates & Credit Lab."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.backtest import (
    build_credit_regime_signal,
    build_duration_signal,
    build_steepener_signal,
    par_bond_duration_convexity,
    run_strategy1_steepener,
    run_strategy2_duration,
    run_strategy3_credit_overlay,
)
from src.curve_models import (
    GOC_COLS,
    GOC_TENORS,
    UST_COLS,
    UST_TENORS,
    fit_nelson_siegel_panel,
    nelson_siegel_loadings,
    run_pca_yield_changes,
)
from src.data_fetch import BOC_SERIES, CORE_SOVEREIGN_COLS, FRED_SERIES

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
OUTPUTS_DIR = REPO_ROOT / "outputs"
CHARTS_DIR = OUTPUTS_DIR / "charts"


@pytest.fixture(scope="module")
def panel() -> pd.DataFrame:
    return pd.read_parquet(DATA_DIR / "rates_panel.parquet")


@pytest.fixture(scope="module")
def provenance() -> dict:
    return json.loads((DATA_DIR / "provenance.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def metrics() -> dict:
    return json.loads((OUTPUTS_DIR / "metrics.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# 1. Data Schema & Provenance (8 tests)
# ---------------------------------------------------------------------------
def test_csv_and_parquet_match(panel: pd.DataFrame) -> None:
    csv_df = pd.read_csv(DATA_DIR / "rates_panel.csv", index_col=0, parse_dates=True)
    assert csv_df.shape == panel.shape
    assert list(csv_df.columns) == list(panel.columns)


def test_provenance_completeness(panel: pd.DataFrame, provenance: dict) -> None:
    expected_series = set(BOC_SERIES.keys()) | set(FRED_SERIES.keys())
    assert set(provenance["series"].keys()) == expected_series
    assert provenance["panel_observations"] == len(panel)
    for meta in provenance["series"].values():
        assert meta["raw_observations"] > 500
        assert meta["first_date"] < meta["last_date"]


def test_panel_index_monotonic_weekdays(panel: pd.DataFrame) -> None:
    assert panel.index.is_monotonic_increasing
    assert not panel.index.has_duplicates
    assert (panel.index.day_of_week < 5).all()


def test_core_sovereign_cols_no_nans(panel: pd.DataFrame) -> None:
    assert panel[CORE_SOVEREIGN_COLS].isna().sum().sum() == 0


def test_usdcad_no_backfill(panel: pd.DataFrame, provenance: dict) -> None:
    start = pd.Timestamp(provenance["usdcad_start_date"])
    assert panel.loc[panel.index < start, "usdcad"].isna().all()
    assert panel.loc[panel.index >= start, "usdcad"].notna().all()


def test_credit_oas_no_backfill(panel: pd.DataFrame, provenance: dict) -> None:
    start = pd.Timestamp(provenance["credit_oas_start_date"])
    for col in ["us_ig_oas", "us_hy_oas"]:
        assert panel.loc[panel.index < start, col].isna().all()
        assert panel.loc[panel.index >= start, col].notna().all()


def test_yields_within_economic_bounds(panel: pd.DataFrame) -> None:
    for col in GOC_COLS + UST_COLS:
        assert (panel[col] > -1.0).all()
        assert (panel[col] < 15.0).all()


def test_hy_oas_strictly_wider_than_ig_oas(panel: pd.DataFrame) -> None:
    valid = panel[["us_ig_oas", "us_hy_oas"]].dropna()
    assert len(valid) > 500
    assert (valid["us_hy_oas"] > valid["us_ig_oas"]).all()


# ---------------------------------------------------------------------------
# 2. Nelson-Siegel Yield Curve Model (6 tests)
# ---------------------------------------------------------------------------
def test_nelson_siegel_exact_synthetic_recovery() -> None:
    lam_true = 0.45
    betas_true = np.array([[4.2, -1.1, 0.8], [3.5, 0.4, -1.3], [5.0, -0.5, 0.2]])
    X = nelson_siegel_loadings(GOC_TENORS, lam_true)
    Y = (X @ betas_true.T).T
    idx = pd.date_range("2025-01-01", periods=3, freq="B")
    df = pd.DataFrame(Y, index=idx, columns=GOC_COLS)

    fit = fit_nelson_siegel_panel(df, GOC_TENORS, lam=lam_true)
    np.testing.assert_allclose(fit["factors"].to_numpy(), betas_true, atol=1e-8)
    assert fit["summary"]["pooled_rmse_bps"] < 1e-6


def test_goc_nelson_siegel_rmse_bounds(metrics: dict) -> None:
    ns = metrics["curve_analytics"]["nelson_siegel"]["goc"]
    assert 0.1 < ns["mean_daily_rmse_bps"] < 5.0
    assert 0.1 < ns["pooled_rmse_bps"] < 5.0


def test_ust_nelson_siegel_rmse_bounds(metrics: dict) -> None:
    ns = metrics["curve_analytics"]["nelson_siegel"]["ust"]
    assert 0.1 < ns["mean_daily_rmse_bps"] < 4.0
    assert 0.1 < ns["pooled_rmse_bps"] < 4.0


def test_nelson_siegel_lambda_interior(metrics: dict) -> None:
    for curve in ["goc", "ust"]:
        lam = metrics["curve_analytics"]["nelson_siegel"][curve]["lambda"]
        assert 0.05 < lam < 1.50


def test_nelson_siegel_factors_csv_aligned(panel: pd.DataFrame) -> None:
    ns_df = pd.read_csv(OUTPUTS_DIR / "nelson_siegel_factors.csv", index_col=0, parse_dates=True)
    assert len(ns_df) == len(panel)
    assert ns_df.isna().sum().sum() == 0


def test_nelson_siegel_latest_level_reasonable(metrics: dict) -> None:
    for curve in ["goc", "ust"]:
        b0 = metrics["curve_analytics"]["nelson_siegel"][curve]["latest_beta0_level"]
        assert 1.0 < b0 < 10.0


# ---------------------------------------------------------------------------
# 3. PCA Factor Decomposition (6 tests)
# ---------------------------------------------------------------------------
def test_goc_pca_variance_sums_to_100(metrics: dict) -> None:
    pcts = metrics["curve_analytics"]["pca"]["goc"]["variance_explained_pct"]
    assert len(pcts) == 6
    assert abs(sum(pcts) - 100.0) < 0.06


def test_ust_pca_variance_sums_to_100(metrics: dict) -> None:
    pcts = metrics["curve_analytics"]["pca"]["ust"]["variance_explained_pct"]
    assert len(pcts) == 4
    assert abs(sum(pcts) - 100.0) < 0.06


def test_pca_eigenvalues_strictly_descending(metrics: dict) -> None:
    for curve in ["goc", "ust"]:
        ev = metrics["curve_analytics"]["pca"][curve]["eigenvalues_bps2"]
        assert all(ev[i] > ev[i + 1] > 0 for i in range(len(ev) - 1))


def test_pca_pc1_to_pc3_exceeds_95_pct(metrics: dict) -> None:
    for curve in ["goc", "ust"]:
        cum = metrics["curve_analytics"]["pca"][curve]["pc1_to_pc3_cumulative_pct"]
        assert cum > 95.0


def test_pca_pc1_positive_level_loadings(metrics: dict) -> None:
    for curve in ["goc", "ust"]:
        pc1 = metrics["curve_analytics"]["pca"][curve]["loadings"]["PC1"]
        assert all(v > 0.0 for v in pc1.values())


def test_pca_pc2_slope_orientation(panel: pd.DataFrame) -> None:
    pca_goc = run_pca_yield_changes(panel[GOC_COLS], panel["goc_observed"])
    pca_ust = run_pca_yield_changes(panel[UST_COLS], panel["ust_observed"])
    assert pca_goc["loadings"]["PC2"]["goc_30y"] > pca_goc["loadings"]["PC2"]["goc_2y"]
    assert pca_ust["loadings"]["PC2"]["ust_30y"] > pca_ust["loadings"]["PC2"]["ust_2y"]


# ---------------------------------------------------------------------------
# 4. Canada-US Divergence & Macro Identities (5 tests)
# ---------------------------------------------------------------------------
def test_spread_identities(panel: pd.DataFrame) -> None:
    spreads = pd.read_csv(OUTPUTS_DIR / "macro_spreads.csv", index_col=0, parse_dates=True)
    np.testing.assert_allclose(
        spreads["goc_ust_2y_spread_bps"],
        (panel["goc_2y"] - panel["ust_2y"]) * 100.0,
        atol=1e-4,
    )
    np.testing.assert_allclose(
        spreads["goc_ust_10y_spread_bps"],
        (panel["goc_10y"] - panel["ust_10y"]) * 100.0,
        atol=1e-4,
    )
    np.testing.assert_allclose(
        spreads["boc_fed_spread_bps"],
        (panel["boc_target"] - panel["effr"]) * 100.0,
        atol=1e-4,
    )


def test_real_vs_breakeven_shares_sum_to_100(metrics: dict) -> None:
    rb = metrics["curve_analytics"]["divergence"]["real_vs_breakeven_10y"]
    total = rb["real_yield_variance_share_pct"] + rb["breakeven_variance_share_pct"]
    assert abs(total - 100.0) < 1.0


def test_real_plus_breakeven_identity_residual(metrics: dict) -> None:
    rb = metrics["curve_analytics"]["divergence"]["real_vs_breakeven_10y"]
    assert abs(rb["identity_residual_mean_bps"]) < 5.0


def test_usdcad_2y_spread_negative_significant_correlation(metrics: dict) -> None:
    fx = metrics["curve_analytics"]["divergence"]["usdcad_vs_2y_spread"]
    assert fx["level_corr"] < -0.50
    assert fx["level_tstat"] < -10.0
    assert fx["chg_20d_corr"] < -0.25


def test_curve_analytics_json_matches_metrics_json(metrics: dict) -> None:
    ca = json.loads((OUTPUTS_DIR / "curve_analytics.json").read_text(encoding="utf-8"))
    assert ca == metrics["curve_analytics"]


# ---------------------------------------------------------------------------
# 5. Backtests: Duration, DV01 Neutrality, Zero Look-Ahead & TC Monotonicity (10 tests)
# ---------------------------------------------------------------------------
def test_par_bond_duration_monotonic_and_convexity_positive(panel: pd.DataFrame) -> None:
    y = panel["ust_10y"].iloc[-50:]
    d2, c2 = par_bond_duration_convexity(2.0, y)
    d5, c5 = par_bond_duration_convexity(5.0, y)
    d10, c10 = par_bond_duration_convexity(10.0, y)
    d30, c30 = par_bond_duration_convexity(30.0, y)
    assert (d2 < d5).all() and (d5 < d10).all() and (d10 < d30).all()
    assert (c2 > 0).all() and (c10 > c2).all() and (c30 > c10).all()


def test_strategy1_ust_exact_dv01_neutrality(panel: pd.DataFrame) -> None:
    res = run_strategy1_steepener(panel, market="ust", tc_bps=2.0)
    assert res["max_abs_net_dv01"] < 1e-10


def test_strategy1_goc_exact_dv01_neutrality(panel: pd.DataFrame) -> None:
    res = run_strategy1_steepener(panel, market="goc", tc_bps=2.0)
    assert res["max_abs_net_dv01"] < 1e-10


@pytest.mark.parametrize("cutoff", ["2018-06-29", "2020-06-30", "2023-06-30"])
def test_strategy1_zero_lookahead_bias(panel: pd.DataFrame, cutoff: str) -> None:
    full_ust = build_steepener_signal(panel["ust_2y"], panel["ust_10y"], panel["effr"])
    full_goc = build_steepener_signal(panel["goc_2y"], panel["goc_10y"], panel["boc_target"])

    sub = panel.loc[:cutoff]
    sub_ust = build_steepener_signal(sub["ust_2y"], sub["ust_10y"], sub["effr"])
    sub_goc = build_steepener_signal(sub["goc_2y"], sub["goc_10y"], sub["boc_target"])

    pd.testing.assert_series_equal(full_ust.loc[:cutoff], sub_ust, check_exact=False, atol=1e-12)
    pd.testing.assert_series_equal(full_goc.loc[:cutoff], sub_goc, check_exact=False, atol=1e-12)


@pytest.mark.parametrize("cutoff", ["2018-06-29", "2020-06-30", "2023-06-30"])
def test_strategy2_zero_lookahead_bias(panel: pd.DataFrame, cutoff: str) -> None:
    full_sig = build_duration_signal(panel)
    sub_sig = build_duration_signal(panel.loc[:cutoff])
    pd.testing.assert_series_equal(full_sig.loc[:cutoff], sub_sig, check_exact=False, atol=1e-12)


@pytest.mark.parametrize("cutoff", ["2024-09-30", "2025-06-30"])
def test_strategy3_zero_lookahead_bias(panel: pd.DataFrame, cutoff: str) -> None:
    full_df = build_credit_regime_signal(panel)
    sub_df = build_credit_regime_signal(panel.loc[:cutoff])
    pd.testing.assert_frame_equal(full_df.loc[:cutoff], sub_df, check_exact=False, atol=1e-12)


def test_strategy1_tc_monotonicity(panel: pd.DataFrame) -> None:
    for mkt in ["ust", "goc"]:
        rets = [
            run_strategy1_steepener(panel, market=mkt, tc_bps=tc)["strategy_net"]["total_return_pct"]
            for tc in [0.0, 2.0, 5.0, 10.0]
        ]
        assert rets[0] > rets[1] > rets[2] > rets[3]


def test_strategy2_tc_monotonicity(panel: pd.DataFrame) -> None:
    rets = [
        run_strategy2_duration(panel, tc_bps=tc)["strategy_net"]["total_return_pct"]
        for tc in [0.0, 1.5, 5.0, 10.0]
    ]
    assert rets[0] > rets[1] > rets[2] > rets[3]


def test_strategy3_tc_monotonicity(panel: pd.DataFrame) -> None:
    for sub in ["ig", "hy"]:
        rets = [
            run_strategy3_credit_overlay(panel, tc_bps=tc)[sub]["strategy_net"]["total_return_pct"]
            for tc in [0.0, 5.0, 15.0]
        ]
        assert rets[0] > rets[1] > rets[2]


def test_strategy_position_bounds(panel: pd.DataFrame) -> None:
    s1 = run_strategy1_steepener(panel, market="goc")["series"]["position"]
    s2 = run_strategy2_duration(panel)["series"]["weight"]
    s3 = run_strategy3_credit_overlay(panel)["series"]
    assert (s1.abs() <= 1.0 + 1e-12).all()
    assert ((s2 >= -1e-12) & (s2 <= 1.0 + 1e-12)).all()
    assert ((s3["hy_weight"] >= 0.25 - 1e-12) & (s3["hy_weight"] <= 1.0 + 1e-12)).all()


# ---------------------------------------------------------------------------
# 6. Artifacts & Exact Numerical Agreement (4 tests)
# ---------------------------------------------------------------------------
def test_all_four_charts_exist_and_nonempty() -> None:
    expected = [
        "01_yield_curves_and_spreads.png",
        "02_nelson_siegel_and_pca.png",
        "03_backtest_equity_drawdowns.png",
        "04_credit_regimes_macro.png",
    ]
    for name in expected:
        p = CHARTS_DIR / name
        assert p.exists() and p.stat().st_size > 100_000


def test_research_note_pdf_exists_and_page_count() -> None:
    pdf_path = OUTPUTS_DIR / "North_American_Rates_Credit_Research_Note.pdf"
    assert pdf_path.exists() and pdf_path.stat().st_size > 200_000
    out = subprocess.check_output(["pdfinfo", str(pdf_path)], text=True)
    pages_line = [ln for ln in out.splitlines() if ln.startswith("Pages:")][0]
    pages = int(pages_line.split(":")[1].strip())
    assert 3 <= pages <= 4


def test_readme_exact_numerical_agreement_with_metrics_json(metrics: dict) -> None:
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    p = metrics["provenance"]
    ca = metrics["curve_analytics"]
    bt = metrics["backtests"]

    must_appear = [
        f"{p['panel_observations']:,}",
        p["panel_start_date"],
        p["panel_end_date"],
        f"{ca['nelson_siegel']['goc']['mean_daily_rmse_bps']:.2f}",
        f"{ca['nelson_siegel']['ust']['mean_daily_rmse_bps']:.2f}",
        f"{ca['pca']['goc']['pc1_level_pct']:.2f}%",
        f"{ca['pca']['goc']['pc2_slope_pct']:.2f}%",
        f"{ca['pca']['goc']['pc3_curvature_pct']:.2f}%",
        f"{ca['pca']['goc']['pc1_to_pc3_cumulative_pct']:.2f}%",
        f"{ca['pca']['ust']['pc1_level_pct']:.2f}%",
        f"{ca['pca']['ust']['pc1_to_pc3_cumulative_pct']:.2f}%",
        f"{ca['divergence']['goc_ust_2y_spread_bps']['latest']:.1f}",
        f"{ca['divergence']['goc_ust_10y_spread_bps']['latest']:.1f}",
        f"{ca['divergence']['usdcad_vs_2y_spread']['level_corr']:.4f}",
        f"{ca['divergence']['real_vs_breakeven_10y']['real_yield_variance_share_pct']:.2f}%",
        f"{bt['strategy_1_goc_2s10s_steepener']['strategy_net']['sharpe']:.2f}",
        f"{bt['strategy_1_goc_2s10s_steepener']['strategy_net']['max_drawdown_pct']:.2f}%",
        f"{bt['strategy_1_ust_2s10s_steepener']['strategy_net']['sharpe']:.2f}",
        f"{bt['strategy_2_ust_10y_duration']['strategy_net']['total_return_pct']:.2f}%",
        f"{bt['strategy_2_ust_10y_duration']['strategy_net']['max_drawdown_pct']:.2f}%",
        f"{bt['strategy_2_ust_10y_duration']['benchmark_buy_hold_10y']['max_drawdown_pct']:.2f}%",
        f"{bt['strategy_3_credit_regime_overlay']['hy']['strategy_net']['sharpe']:.2f}",
        f"{bt['strategy_3_credit_regime_overlay']['hy']['strategy_net']['max_drawdown_pct']:.2f}%",
    ]
    for token in must_appear:
        assert token in readme, f"Expected verified metric {token!r} missing from README.md"


def test_sole_author_no_ai_mentions() -> None:
    forbidden = ["claude", "openai", "chatgpt", "grok", "jarvis", "ai assistant", "llm", "copilot"]
    files = list((REPO_ROOT / "src").glob("*.py")) + [
        REPO_ROOT / "README.md",
        REPO_ROOT / "pyproject.toml",
    ]
    for fp in files:
        txt = fp.read_text(encoding="utf-8").lower()
        for word in forbidden:
            assert word not in txt, f"Forbidden token {word!r} found in {fp.name}"
