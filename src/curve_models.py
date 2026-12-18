"""Sovereign yield curve modeling and Canada-US macro-rates analytics.

Implements:
1. Diebold-Li / Nelson-Siegel yield curve fitting (GoC 6-tenor & UST 4-tenor)
2. Covariance PCA factor decomposition on daily yield changes (Level/Slope/Curvature)
3. Canada-US policy & sovereign divergence, real-vs-breakeven decomposition,
   and empirical USD/CAD vs. 2Y rate-differential analysis.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import optimize, stats

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
OUTPUTS_DIR = REPO_ROOT / "outputs"

GOC_COLS = ["goc_2y", "goc_3y", "goc_5y", "goc_7y", "goc_10y", "goc_30y"]
GOC_TENORS = np.array([2.0, 3.0, 5.0, 7.0, 10.0, 30.0], dtype=float)

UST_COLS = ["ust_2y", "ust_5y", "ust_10y", "ust_30y"]
UST_TENORS = np.array([2.0, 5.0, 10.0, 30.0], dtype=float)


def nelson_siegel_loadings(tenors: np.ndarray, lam: float) -> np.ndarray:
    """Return (M, 3) Nelson-Siegel design matrix [1, L1(tau), L2(tau)]."""
    tau = np.asarray(tenors, dtype=float)
    x = lam * tau
    l0 = np.ones_like(tau)
    l1 = (1.0 - np.exp(-x)) / x
    l2 = l1 - np.exp(-x)
    return np.column_stack([l0, l1, l2])


def fit_nelson_siegel_panel(
    yields_df: pd.DataFrame,
    tenors: np.ndarray,
    lam: float | None = None,
) -> dict[str, Any]:
    """Fit Nelson-Siegel factors across all dates in yields_df (yields in %)."""
    Y = yields_df.to_numpy(dtype=float)

    def pooled_mse(candidate_lam: float) -> float:
        X = nelson_siegel_loadings(tenors, candidate_lam)
        # Solve OLS across all dates simultaneously: B = (X^T X)^{-1} X^T Y^T
        B, *_ = np.linalg.lstsq(X, Y.T, rcond=None)
        resid = Y - (X @ B).T
        return float(np.mean(resid ** 2))

    if lam is None:
        opt = optimize.minimize_scalar(
            pooled_mse,
            bounds=(0.05, 1.50),
            method="bounded",
            options={"xatol": 1e-6},
        )
        lam_star = float(opt.x)
    else:
        lam_star = float(lam)

    X = nelson_siegel_loadings(tenors, lam_star)
    B, *_ = np.linalg.lstsq(X, Y.T, rcond=None)
    factors = pd.DataFrame(
        B.T,
        index=yields_df.index,
        columns=["beta0_level", "beta1_slope", "beta2_curvature"],
    )
    fitted = pd.DataFrame(
        (X @ B).T,
        index=yields_df.index,
        columns=yields_df.columns,
    )
    resid_bps = (yields_df - fitted) * 100.0
    daily_rmse_bps = np.sqrt((resid_bps ** 2).mean(axis=1))
    pooled_rmse_bps = float(np.sqrt(np.mean(resid_bps.to_numpy() ** 2)))

    return {
        "lambda": lam_star,
        "factors": factors,
        "fitted": fitted,
        "resid_bps": resid_bps,
        "daily_rmse_bps": daily_rmse_bps,
        "summary": {
            "lambda": round(lam_star, 6),
            "observations": int(len(yields_df)),
            "pooled_rmse_bps": round(pooled_rmse_bps, 2),
            "mean_daily_rmse_bps": round(float(daily_rmse_bps.mean()), 2),
            "median_daily_rmse_bps": round(float(daily_rmse_bps.median()), 2),
            "p95_daily_rmse_bps": round(float(daily_rmse_bps.quantile(0.95)), 2),
            "latest_date": yields_df.index[-1].strftime("%Y-%m-%d"),
            "latest_beta0_level": round(float(factors["beta0_level"].iloc[-1]), 3),
            "latest_beta1_slope": round(float(factors["beta1_slope"].iloc[-1]), 3),
            "latest_beta2_curvature": round(float(factors["beta2_curvature"].iloc[-1]), 3),
            "mean_abs_error_by_tenor_bps": {
                col: round(float(resid_bps[col].abs().mean()), 2)
                for col in yields_df.columns
            },
        },
    }


def run_pca_yield_changes(
    yields_df: pd.DataFrame,
    observed_mask: pd.Series | None = None,
) -> dict[str, Any]:
    """Run covariance PCA on daily yield changes (bps) for consecutive observed days."""
    dy_bps = yields_df.diff() * 100.0
    if observed_mask is not None:
        valid = (observed_mask == 1) & (observed_mask.shift(1) == 1)
        dy_bps = dy_bps.loc[valid]
    dy_bps = dy_bps.dropna()

    X = dy_bps.to_numpy(dtype=float)
    X_centered = X - X.mean(axis=0, keepdims=True)
    cov = np.cov(X_centered, rowvar=False, ddof=1)
    eigvals, eigvecs = np.linalg.eigh(cov)
    # Sort descending
    order = np.argsort(eigvals)[::-1]
    eigvals = eigvals[order]
    eigvecs = eigvecs[:, order]

    # Orient eigenvectors economically:
    # PC1 (Level): positive mean loading
    if eigvecs[:, 0].mean() < 0:
        eigvecs[:, 0] *= -1.0
    # PC2 (Slope): positive (long - short) loading
    if eigvecs.shape[1] >= 2 and (eigvecs[-1, 1] - eigvecs[0, 1]) < 0:
        eigvecs[:, 1] *= -1.0
    # PC3 (Curvature): positive belly minus average wing loading
    if eigvecs.shape[1] >= 3:
        mid_idx = eigvecs.shape[0] // 2
        wing_avg = 0.5 * (eigvecs[0, 2] + eigvecs[-1, 2])
        if (eigvecs[mid_idx, 2] - wing_avg) < 0:
            eigvecs[:, 2] *= -1.0

    var_ratio = eigvals / eigvals.sum()
    cols = list(yields_df.columns)
    loadings = {
        f"PC{i + 1}": {cols[j]: round(float(eigvecs[j, i]), 4) for j in range(len(cols))}
        for i in range(min(3, len(cols)))
    }
    return {
        "observations": int(len(dy_bps)),
        "variance_explained_pct": [round(float(v * 100.0), 2) for v in var_ratio],
        "pc1_level_pct": round(float(var_ratio[0] * 100.0), 2),
        "pc2_slope_pct": round(float(var_ratio[1] * 100.0), 2),
        "pc3_curvature_pct": round(float(var_ratio[2] * 100.0), 2),
        "pc1_to_pc3_cumulative_pct": round(float(var_ratio[:3].sum() * 100.0), 2),
        "loadings": loadings,
        "eigenvalues_bps2": [round(float(e), 4) for e in eigvals],
    }


def compute_divergence_analytics(panel: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Compute Canada-US sovereign spreads, real-vs-breakeven shares, and FX-rates link."""
    spreads = pd.DataFrame(index=panel.index)
    spreads["boc_fed_spread_bps"] = (panel["boc_target"] - panel["effr"]) * 100.0
    spreads["goc_ust_2y_spread_bps"] = (panel["goc_2y"] - panel["ust_2y"]) * 100.0
    spreads["goc_ust_10y_spread_bps"] = (panel["goc_10y"] - panel["ust_10y"]) * 100.0
    spreads["goc_2s10s_bps"] = (panel["goc_10y"] - panel["goc_2y"]) * 100.0
    spreads["ust_2s10s_bps"] = (panel["ust_10y"] - panel["ust_2y"]) * 100.0
    spreads["usdcad"] = panel["usdcad"]
    spreads["us_10y_real"] = panel["us_10y_real"]
    spreads["us_10y_breakeven"] = panel["us_10y_breakeven"]
    spreads["us_10y_nominal"] = panel["ust_10y"]

    # Real yield vs breakeven variance decomposition of daily UST 10Y changes
    ust_obs = (panel["ust_observed"] == 1) & (panel["ust_observed"].shift(1) == 1)
    d_nom = (panel["ust_10y"].diff() * 100.0).loc[ust_obs]
    d_real = (panel["us_10y_real"].diff() * 100.0).loc[ust_obs]
    d_be = (panel["us_10y_breakeven"].diff() * 100.0).loc[ust_obs]
    decomp_df = pd.DataFrame({"nom": d_nom, "real": d_real, "be": d_be}).dropna()
    var_nom = float(decomp_df["nom"].var(ddof=1))
    cov_real = float(decomp_df["nom"].cov(decomp_df["real"]))
    cov_be = float(decomp_df["nom"].cov(decomp_df["be"]))
    real_share_pct = 100.0 * cov_real / var_nom
    be_share_pct = 100.0 * cov_be / var_nom
    identity_gap_bps = (panel["ust_10y"] - (panel["us_10y_real"] + panel["us_10y_breakeven"])) * 100.0

    # Empirical USD/CAD vs GoC-UST 2Y sovereign rate differential (2017-present)
    fx_df = spreads[["usdcad", "goc_ust_2y_spread_bps"]].dropna()
    lvl_reg = stats.linregress(fx_df["goc_ust_2y_spread_bps"], fx_df["usdcad"])
    lvl_tstat = float(lvl_reg.slope / lvl_reg.stderr)

    # 20-day change regression: % change in USD/CAD vs 20-day change in 2Y spread (bps)
    fx_chg = pd.DataFrame(
        {
            "usdcad_pct_20d": fx_df["usdcad"].pct_change(20) * 100.0,
            "spread_chg_20d_bps": fx_df["goc_ust_2y_spread_bps"].diff(20),
        }
    ).dropna()
    chg_reg = stats.linregress(fx_chg["spread_chg_20d_bps"], fx_chg["usdcad_pct_20d"])
    chg_tstat = float(chg_reg.slope / chg_reg.stderr)

    def summarize_series(s: pd.Series) -> dict[str, Any]:
        return {
            "latest": round(float(s.iloc[-1]), 2),
            "mean": round(float(s.mean()), 2),
            "std": round(float(s.std(ddof=1)), 2),
            "min": round(float(s.min()), 2),
            "min_date": s.idxmin().strftime("%Y-%m-%d"),
            "max": round(float(s.max()), 2),
            "max_date": s.idxmax().strftime("%Y-%m-%d"),
        }

    summary: dict[str, Any] = {
        "latest_date": panel.index[-1].strftime("%Y-%m-%d"),
        "boc_fed_spread_bps": summarize_series(spreads["boc_fed_spread_bps"]),
        "goc_ust_2y_spread_bps": summarize_series(spreads["goc_ust_2y_spread_bps"]),
        "goc_ust_10y_spread_bps": summarize_series(spreads["goc_ust_10y_spread_bps"]),
        "goc_2s10s_bps": summarize_series(spreads["goc_2s10s_bps"]),
        "ust_2s10s_bps": summarize_series(spreads["ust_2s10s_bps"]),
        "real_vs_breakeven_10y": {
            "observations": int(len(decomp_df)),
            "real_yield_variance_share_pct": round(real_share_pct, 2),
            "breakeven_variance_share_pct": round(be_share_pct, 2),
            "identity_residual_mean_bps": round(float(identity_gap_bps.mean()), 2),
            "latest_real_yield_pct": round(float(panel["us_10y_real"].iloc[-1]), 2),
            "latest_breakeven_pct": round(float(panel["us_10y_breakeven"].iloc[-1]), 2),
            "latest_nominal_10y_pct": round(float(panel["ust_10y"].iloc[-1]), 2),
        },
        "usdcad_vs_2y_spread": {
            "start_date": fx_df.index.min().strftime("%Y-%m-%d"),
            "end_date": fx_df.index.max().strftime("%Y-%m-%d"),
            "observations": int(len(fx_df)),
            "level_corr": round(float(lvl_reg.rvalue), 4),
            "level_r2": round(float(lvl_reg.rvalue ** 2), 4),
            "level_slope_per_100bps": round(float(lvl_reg.slope * 100.0), 4),
            "level_tstat": round(lvl_tstat, 2),
            "chg_20d_observations": int(len(fx_chg)),
            "chg_20d_corr": round(float(chg_reg.rvalue), 4),
            "chg_20d_r2": round(float(chg_reg.rvalue ** 2), 4),
            "chg_20d_beta_pct_per_100bps": round(float(chg_reg.slope * 100.0), 2),
            "chg_20d_tstat": round(chg_tstat, 2),
        },
    }
    return spreads, summary


def run_all_curve_analytics(panel: pd.DataFrame) -> tuple[dict[str, Any], pd.DataFrame, pd.DataFrame]:
    """Run Nelson-Siegel, PCA, and Canada-US divergence analytics on the panel."""
    ns_goc = fit_nelson_siegel_panel(panel[GOC_COLS], GOC_TENORS)
    ns_ust = fit_nelson_siegel_panel(panel[UST_COLS], UST_TENORS)

    pca_goc = run_pca_yield_changes(panel[GOC_COLS], panel["goc_observed"])
    pca_ust = run_pca_yield_changes(panel[UST_COLS], panel["ust_observed"])

    spreads_df, div_summary = compute_divergence_analytics(panel)

    ns_factors = pd.concat(
        [
            ns_goc["factors"].add_prefix("goc_"),
            ns_goc["daily_rmse_bps"].rename("goc_rmse_bps"),
            ns_ust["factors"].add_prefix("ust_"),
            ns_ust["daily_rmse_bps"].rename("ust_rmse_bps"),
        ],
        axis=1,
    )

    analytics: dict[str, Any] = {
        "nelson_siegel": {
            "goc": ns_goc["summary"],
            "ust": ns_ust["summary"],
        },
        "pca": {
            "goc": pca_goc,
            "ust": pca_ust,
        },
        "divergence": div_summary,
    }
    return analytics, ns_factors, spreads_df


def main() -> None:
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    panel = pd.read_parquet(DATA_DIR / "rates_panel.parquet")
    analytics, ns_factors, spreads_df = run_all_curve_analytics(panel)

    (OUTPUTS_DIR / "curve_analytics.json").write_text(
        json.dumps(analytics, indent=2) + "\n", encoding="utf-8"
    )
    ns_factors.to_csv(OUTPUTS_DIR / "nelson_siegel_factors.csv", float_format="%.6f")
    spreads_df.to_csv(OUTPUTS_DIR / "macro_spreads.csv", float_format="%.6f")

    print("GoC Nelson-Siegel:", analytics["nelson_siegel"]["goc"])
    print("UST Nelson-Siegel:", analytics["nelson_siegel"]["ust"])
    print("GoC PCA:", {k: analytics["pca"]["goc"][k] for k in ["observations", "pc1_level_pct", "pc2_slope_pct", "pc3_curvature_pct", "pc1_to_pc3_cumulative_pct"]})
    print("UST PCA:", {k: analytics["pca"]["ust"][k] for k in ["observations", "pc1_level_pct", "pc2_slope_pct", "pc3_curvature_pct", "pc1_to_pc3_cumulative_pct"]})
    print("Divergence 2Y:", analytics["divergence"]["goc_ust_2y_spread_bps"])
    print("Divergence 10Y:", analytics["divergence"]["goc_ust_10y_spread_bps"])
    print("Real vs Breakeven:", analytics["divergence"]["real_vs_breakeven_10y"])
    print("USD/CAD vs 2Y spread:", analytics["divergence"]["usdcad_vs_2y_spread"])


if __name__ == "__main__":
    main()
