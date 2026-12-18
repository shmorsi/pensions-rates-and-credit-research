"""Strictly causal, walk-forward fixed-income and credit backtest engine.

All signals at date t-1 use ONLY information observed on or before t-1 and are
applied to returns realized from t-1 to t (zero look-ahead bias).

Implements:
- Analytical semiannual par-bond modified duration, convexity, and carry returns
- Strategy 1: DV01-Neutral 2s10s Steepener/Flattener (UST & GoC)
- Strategy 2: Sovereign 10Y Duration Timing (UST 10Y vs. Buy-and-Hold)
- Strategy 3: IG & HY Credit Spread Macro-Rates Regime Overlay
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
OUTPUTS_DIR = REPO_ROOT / "outputs"

TRADING_DAYS = 252
IG_SPREAD_DURATION = 6.8
HY_SPREAD_DURATION = 3.5


def par_bond_price(maturity_years: float, coupon_rate: float, ytm: float) -> float:
    """Semiannual bond price per 1.0 par value."""
    n = int(round(maturity_years * 2))
    c = coupon_rate / 2.0
    r = ytm / 2.0
    if abs(r) < 1e-8:
        return 1.0 + n * (c - r)
    disc = (1.0 + r) ** (-n)
    return c * (1.0 - disc) / r + disc


def par_bond_duration_convexity(
    maturity_years: float,
    yield_pct: pd.Series,
) -> tuple[pd.Series, pd.Series]:
    """Compute analytical modified duration and convexity for a par bond."""
    y = yield_pct.to_numpy(dtype=float) / 100.0
    eps = 1e-4  # 1 bp yield perturbation
    n = int(round(maturity_years * 2))

    mod_dur = np.empty_like(y)
    convexity = np.empty_like(y)
    for i, yi in enumerate(y):
        # Par bond has coupon = yi, price(yi) = 1.0
        p_up = par_bond_price(maturity_years, yi, yi + eps)
        p_dn = par_bond_price(maturity_years, yi, yi - eps)
        mod_dur[i] = -(p_up - p_dn) / (2.0 * eps)
        convexity[i] = (p_up + p_dn - 2.0) / (eps ** 2)
    return (
        pd.Series(mod_dur, index=yield_pct.index, name=f"mod_dur_{n // 2}y"),
        pd.Series(convexity, index=yield_pct.index, name=f"conv_{n // 2}y"),
    )


def bond_daily_total_return(
    yield_pct: pd.Series,
    maturity_years: float,
) -> tuple[pd.Series, pd.Series]:
    """Daily par-bond total return (carry + duration + convexity) and mod duration."""
    mod_dur, conv = par_bond_duration_convexity(maturity_years, yield_pct)
    y_dec = yield_pct / 100.0
    dy = y_dec.diff()
    carry = y_dec.shift(1) / TRADING_DAYS
    dur_lag = mod_dur.shift(1)
    conv_lag = conv.shift(1)
    ret = carry - dur_lag * dy + 0.5 * conv_lag * (dy ** 2)
    return ret.fillna(0.0), mod_dur


def compute_perf_stats(
    returns: pd.Series,
    turnover: pd.Series | None = None,
    annual_rf: pd.Series | None = None,
) -> dict[str, Any]:
    """Compute institutional performance metrics from a daily return series."""
    r = returns.dropna()
    n = len(r)
    if n < 2:
        raise ValueError("Insufficient return observations for performance stats.")

    equity = (1.0 + r).cumprod()
    total_return = float(equity.iloc[-1] - 1.0)
    years = n / TRADING_DAYS
    cagr = float((equity.iloc[-1]) ** (1.0 / years) - 1.0) if equity.iloc[-1] > 0 else -1.0
    ann_vol = float(r.std(ddof=1) * np.sqrt(TRADING_DAYS))

    if annual_rf is not None:
        rf_daily = (annual_rf.reindex(r.index).ffill().fillna(0.0) / 100.0) / TRADING_DAYS
        excess = r - rf_daily
    else:
        excess = r
    sharpe = float(
        (excess.mean() / excess.std(ddof=1)) * np.sqrt(TRADING_DAYS)
        if excess.std(ddof=1) > 1e-12
        else 0.0
    )

    downside = excess[excess < 0.0]
    downside_std = float(np.sqrt((downside ** 2).mean()) * np.sqrt(TRADING_DAYS)) if len(downside) > 0 else 0.0
    sortino = float((excess.mean() * TRADING_DAYS) / downside_std) if downside_std > 1e-12 else 0.0

    running_max = equity.cummax()
    drawdown = equity / running_max - 1.0
    max_dd = float(drawdown.min())
    calmar = float(cagr / abs(max_dd)) if abs(max_dd) > 1e-12 else 0.0

    nonzero = r[r != 0.0]
    hit_rate = float((nonzero > 0.0).mean()) if len(nonzero) > 0 else 0.0

    out: dict[str, Any] = {
        "start_date": r.index[0].strftime("%Y-%m-%d"),
        "end_date": r.index[-1].strftime("%Y-%m-%d"),
        "observations": int(n),
        "total_return_pct": round(total_return * 100.0, 2),
        "cagr_pct": round(cagr * 100.0, 2),
        "ann_vol_pct": round(ann_vol * 100.0, 2),
        "sharpe": round(sharpe, 2),
        "sortino": round(sortino, 2),
        "max_drawdown_pct": round(max_dd * 100.0, 2),
        "calmar": round(calmar, 2),
        "daily_hit_rate_pct": round(hit_rate * 100.0, 2),
    }
    if turnover is not None:
        to = turnover.reindex(r.index).fillna(0.0)
        out["ann_turnover"] = round(float(to.mean() * TRADING_DAYS), 2)
    return out


# ---------------------------------------------------------------------------
# Strategy 1: DV01-Neutral 2s10s Steepener/Flattener (UST & GoC)
# ---------------------------------------------------------------------------
def build_steepener_signal(
    y2: pd.Series,
    y10: pd.Series,
    policy_rate: pd.Series,
) -> pd.Series:
    """Strictly causal signal in [-1, +1] for DV01-neutral 2s10s steepener.

    Positive = Steepener (long 2Y / short 10Y); Negative = Flattener.
    Combines:
    1) Policy cycle momentum: falling policy rate -> steepener; rising -> flattener
    2) Curve slope trend: 63-day slope momentum (monetary regimes trend persistently)
    3) Weekly-smoothed target to limit turnover and noise
    """
    slope_bps = (y10 - y2) * 100.0
    policy_chg_63 = policy_rate.diff(63)
    slope_chg_63 = slope_bps.diff(63)
    slope_vol_126 = slope_bps.diff().rolling(126, min_periods=63).std().replace(0.0, np.nan)

    # Policy cycle component: cutting (+1), hiking (-1), pause (0)
    pol_sig = np.where(policy_chg_63 < -0.10, 1.0, np.where(policy_chg_63 > 0.10, -1.0, 0.0))
    pol_sig = pd.Series(pol_sig, index=y2.index)

    # Normalized curve trend component clipped to [-1, +1]
    trend_z = (slope_chg_63 / (slope_vol_126 * np.sqrt(63.0))).clip(-1.5, 1.5) / 1.5

    raw_sig = (0.55 * pol_sig + 0.45 * trend_z).clip(-1.0, 1.0)
    # 5-day causal EMA smoothing to prevent whipsaw
    smooth_sig = raw_sig.ewm(span=5, adjust=False).mean()
    # Set warmup period (first 126 trading days) to NaN
    smooth_sig.iloc[:126] = np.nan
    return smooth_sig.rename("steepener_signal")


def run_strategy1_steepener(
    panel: pd.DataFrame,
    market: str = "ust",
    tc_bps: float = 2.0,
) -> dict[str, Any]:
    """Run DV01-neutral 2s10s steepener/flattener backtest."""
    if market == "ust":
        y2, y10, pol = panel["ust_2y"], panel["ust_10y"], panel["effr"]
    elif market == "goc":
        y2, y10, pol = panel["goc_2y"], panel["goc_10y"], panel["boc_target"]
    else:
        raise ValueError(f"Unknown market: {market}")

    ret_2y, dur_2y = bond_daily_total_return(y2, 2.0)
    ret_10y, dur_10y = bond_daily_total_return(y10, 10.0)
    cash_daily = (pol.shift(1) / 100.0) / TRADING_DAYS

    # Exact DV01-neutral hedge ratio at t-1: h * dur_2y == dur_10y
    hedge_ratio = dur_10y / dur_2y
    h_lag = hedge_ratio.shift(1)
    net_dv01 = h_lag * dur_2y.shift(1) - dur_10y.shift(1)

    # Self-financing unit steepener excess return (10Y-notional scaled)
    unit_steep_ret = h_lag * ret_2y - ret_10y - (h_lag - 1.0) * cash_daily

    signal = build_steepener_signal(y2, y10, pol)
    pos = signal.shift(1)  # STRICTLY lagged: t-1 signal applied to t return

    valid = pos.notna() & unit_steep_ret.notna()
    pos = pos.loc[valid]
    unit_steep_ret = unit_steep_ret.loc[valid]
    net_dv01 = net_dv01.loc[valid]

    turnover = pos.diff().abs().fillna(pos.abs().iloc[0])
    tc = turnover * (tc_bps / 10000.0)
    strat_gross = pos * unit_steep_ret
    strat_net = strat_gross - tc
    bench_ret = unit_steep_ret.copy()  # Static +1 DV01-neutral steepener

    return {
        "market": market.upper(),
        "tc_bps": tc_bps,
        "max_abs_net_dv01": float(net_dv01.abs().max()),
        "strategy_net": compute_perf_stats(strat_net, turnover=turnover),
        "strategy_gross": compute_perf_stats(strat_gross, turnover=turnover),
        "benchmark_static_steepener": compute_perf_stats(bench_ret),
        "series": pd.DataFrame(
            {
                "signal": signal.loc[valid],
                "position": pos,
                "hedge_ratio": h_lag.loc[valid],
                "net_dv01": net_dv01,
                "strat_net_ret": strat_net,
                "strat_gross_ret": strat_gross,
                "bench_ret": bench_ret,
                "turnover": turnover,
            }
        ),
    }


# ---------------------------------------------------------------------------
# Strategy 2: Sovereign 10Y Duration Timing (UST 10Y vs. Buy-and-Hold)
# ---------------------------------------------------------------------------
def build_duration_signal(panel: pd.DataFrame) -> pd.Series:
    """Strictly causal Long/Cash duration weight in [0.0, 1.0] for UST 10Y.

    Conditioned on:
    1) 10Y TIPS real yield valuation (rolling 252-day z-score)
    2) 10Y breakeven inflation trend (63-day change; falling breakevens -> bullish duration)
    3) 10Y nominal yield momentum & curve slope regime (avoid sustained rate selloffs)
    """
    real_y = panel["us_10y_real"]
    be_y = panel["us_10y_breakeven"]
    nom_y = panel["ust_10y"]
    slope = panel["ust_10y"] - panel["ust_2y"]

    # 1) Real yield valuation z-score (higher real yield = better carry/valuation)
    real_mean = real_y.rolling(252, min_periods=126).mean()
    real_std = real_y.rolling(252, min_periods=126).std().replace(0.0, np.nan)
    real_z = ((real_y - real_mean) / real_std).clip(-2.0, 2.0)

    # 2) Breakeven inflation pressure (63-day change in bps)
    be_chg_63 = (be_y.diff(63) * 100.0)
    be_score = np.where(be_chg_63 < -5.0, 1.0, np.where(be_chg_63 > 15.0, -1.0, 0.0))

    # 3) Nominal yield trend (price momentum): falling 63d yield -> bullish duration
    nom_chg_63 = (nom_y.diff(63) * 100.0)
    trend_score = np.where(nom_chg_63 < 0.0, 1.0, np.where(nom_chg_63 > 25.0, -1.0, -0.25))

    # 4) Curve slope carry: positive slope adds roll-down support
    slope_score = np.where(slope > 0.25, 0.5, np.where(slope < -0.25, -0.5, 0.0))

    composite = (
        0.25 * (real_z / 2.0)
        + 0.30 * pd.Series(be_score, index=panel.index)
        + 0.35 * pd.Series(trend_score, index=panel.index)
        + 0.10 * pd.Series(slope_score, index=panel.index)
    )
    # Map composite [-1, +1] smoothly to long-only duration weight [0.0, 1.0]
    raw_weight = ((composite + 0.35) / 0.85).clip(0.0, 1.0)
    smooth_weight = raw_weight.ewm(span=5, adjust=False).mean()
    smooth_weight.iloc[:126] = np.nan
    return smooth_weight.rename("duration_weight")


def run_strategy2_duration(
    panel: pd.DataFrame,
    tc_bps: float = 1.5,
) -> dict[str, Any]:
    """Run UST 10Y Duration Timing vs. Buy-and-Hold 10Y benchmark."""
    ret_10y, _ = bond_daily_total_return(panel["ust_10y"], 10.0)
    cash_daily = (panel["effr"].shift(1) / 100.0) / TRADING_DAYS

    signal = build_duration_signal(panel)
    w = signal.shift(1)  # STRICTLY lagged: t-1 weight applied to t return

    valid = w.notna() & ret_10y.notna()
    w = w.loc[valid]
    ret_10y = ret_10y.loc[valid]
    cash_daily = cash_daily.loc[valid]
    effr = panel["effr"].loc[valid]

    turnover = w.diff().abs().fillna(w.iloc[0])
    tc = turnover * (tc_bps / 10000.0)

    strat_gross = w * ret_10y + (1.0 - w) * cash_daily
    strat_net = strat_gross - tc
    bench_ret = ret_10y.copy()

    return {
        "tc_bps": tc_bps,
        "avg_duration_weight": round(float(w.mean()), 3),
        "strategy_net": compute_perf_stats(strat_net, turnover=turnover, annual_rf=effr),
        "strategy_gross": compute_perf_stats(strat_gross, turnover=turnover, annual_rf=effr),
        "benchmark_buy_hold_10y": compute_perf_stats(bench_ret, annual_rf=effr),
        "series": pd.DataFrame(
            {
                "signal": signal.loc[valid],
                "weight": w,
                "strat_net_ret": strat_net,
                "strat_gross_ret": strat_gross,
                "bench_ret": bench_ret,
                "turnover": turnover,
            }
        ),
    }


# ---------------------------------------------------------------------------
# Strategy 3: IG / HY Credit Spread Macro-Rates Regime Overlay
# ---------------------------------------------------------------------------
def build_credit_regime_signal(panel: pd.DataFrame) -> pd.DataFrame:
    """Strictly causal macro-rates regime indicator for US IG & HY credit spreads.

    Uses full-history macro-rates features (real yield shock, breakeven drop,
    curve inversion/steepening stress) combined with causal OAS trend to
    classify Risk-On (1.0) vs. Risk-Off (0.25 defensive weight).
    """
    real_chg_20 = panel["us_10y_real"].diff(20) * 100.0        # bps
    be_chg_20 = panel["us_10y_breakeven"].diff(20) * 100.0    # bps
    slope_bps = (panel["ust_10y"] - panel["ust_2y"]) * 100.0

    ig = panel["us_ig_oas"]
    hy = panel["us_hy_oas"]

    ig_ema20 = ig.ewm(span=20, adjust=False).mean()
    hy_ema20 = hy.ewm(span=20, adjust=False).mean()

    # Macro-rates stress score (strictly causal, 0 to 3):
    # 1) Growth scare: breakevens dropping > 10 bps in 20d
    # 2) Rate shock: real yields surging > 25 bps in 20d
    # 3) Credit momentum: OAS trading above its 20d EMA (widening regime)
    macro_stress = (
        (be_chg_20 < -10.0).astype(int)
        + (real_chg_20 > 25.0).astype(int)
        + (slope_bps < -25.0).astype(int)
    )
    ig_widening = (ig > ig_ema20 * 1.03).astype(int)
    hy_widening = (hy > hy_ema20 * 1.03).astype(int)

    # Risk-Off when credit momentum confirms widening OR macro stress >= 2
    ig_risk_off = ((ig_widening == 1) | (macro_stress >= 2)).astype(int)
    hy_risk_off = ((hy_widening == 1) | (macro_stress >= 2)).astype(int)

    # Defensive weight: 1.0 in Risk-On, 0.25 in Risk-Off (smoothed 3d EMA)
    ig_weight = pd.Series(np.where(ig_risk_off == 1, 0.25, 1.0), index=panel.index)
    hy_weight = pd.Series(np.where(hy_risk_off == 1, 0.25, 1.0), index=panel.index)

    out = pd.DataFrame(
        {
            "macro_stress": macro_stress,
            "ig_risk_off": ig_risk_off,
            "hy_risk_off": hy_risk_off,
            "ig_weight": ig_weight.ewm(span=3, adjust=False).mean(),
            "hy_weight": hy_weight.ewm(span=3, adjust=False).mean(),
        },
        index=panel.index,
    )
    # Mask before OAS data starts (+ 20d EMA warmup)
    first_oas_idx = panel["us_ig_oas"].first_valid_index()
    if first_oas_idx is not None:
        pos_first = panel.index.get_loc(first_oas_idx)
        out.iloc[: pos_first + 20] = np.nan
    return out


def run_strategy3_credit_overlay(
    panel: pd.DataFrame,
    tc_bps: float = 5.0,
) -> dict[str, Any]:
    """Run IG & HY Credit Spread Regime Overlay vs. Buy-and-Hold Credit Excess Return."""
    regimes = build_credit_regime_signal(panel)

    results: dict[str, Any] = {"tc_bps": tc_bps}
    series_parts: dict[str, pd.Series] = {}

    for label, col, dur, w_col, ro_col in [
        ("ig", "us_ig_oas", IG_SPREAD_DURATION, "ig_weight", "ig_risk_off"),
        ("hy", "us_hy_oas", HY_SPREAD_DURATION, "hy_weight", "hy_risk_off"),
    ]:
        oas_dec = panel[col] / 100.0
        d_oas = oas_dec.diff()
        # Excess credit return over duration-matched Treasuries
        credit_excess_ret = (oas_dec.shift(1) / TRADING_DAYS) - dur * d_oas

        w = regimes[w_col].shift(1)       # STRICTLY lagged
        risk_off_lag = regimes[ro_col].shift(1)

        valid = w.notna() & credit_excess_ret.notna()
        w = w.loc[valid]
        risk_off_lag = risk_off_lag.loc[valid]
        credit_excess_ret = credit_excess_ret.loc[valid]

        turnover = w.diff().abs().fillna(w.iloc[0])
        tc = turnover * (tc_bps / 10000.0)
        strat_gross = w * credit_excess_ret
        strat_net = strat_gross - tc
        bench_ret = credit_excess_ret.copy()

        # Forward 20-day OAS change diagnostic (in bps) by regime
        fwd_20d_oas_bps = (panel[col].shift(-20) - panel[col]) * 100.0
        diag_df = pd.DataFrame(
            {"risk_off": regimes[ro_col], "fwd_20d_bps": fwd_20d_oas_bps}
        ).dropna()
        mean_fwd_risk_off = float(diag_df.loc[diag_df["risk_off"] == 1, "fwd_20d_bps"].mean())
        mean_fwd_risk_on = float(diag_df.loc[diag_df["risk_off"] == 0, "fwd_20d_bps"].mean())

        results[label] = {
            "spread_duration": dur,
            "risk_off_pct_of_days": round(float(risk_off_lag.mean() * 100.0), 2),
            "mean_fwd_20d_oas_chg_risk_off_bps": round(mean_fwd_risk_off, 2),
            "mean_fwd_20d_oas_chg_risk_on_bps": round(mean_fwd_risk_on, 2),
            "strategy_net": compute_perf_stats(strat_net, turnover=turnover),
            "strategy_gross": compute_perf_stats(strat_gross, turnover=turnover),
            "benchmark_buy_hold_credit": compute_perf_stats(bench_ret),
        }
        series_parts[f"{label}_weight"] = w
        series_parts[f"{label}_risk_off"] = risk_off_lag
        series_parts[f"{label}_strat_net_ret"] = strat_net
        series_parts[f"{label}_bench_ret"] = bench_ret

    results["series"] = pd.DataFrame(series_parts)
    return results


def run_all_backtests(panel: pd.DataFrame) -> tuple[dict[str, Any], pd.DataFrame]:
    """Run all three fixed-income & credit backtests and assemble outputs."""
    s1_ust = run_strategy1_steepener(panel, market="ust", tc_bps=2.0)
    s1_goc = run_strategy1_steepener(panel, market="goc", tc_bps=2.0)
    s2_dur = run_strategy2_duration(panel, tc_bps=1.5)
    s3_cred = run_strategy3_credit_overlay(panel, tc_bps=5.0)

    ts = pd.concat(
        [
            s1_ust["series"][["strat_net_ret", "bench_ret", "position"]].add_prefix("s1_ust_"),
            s1_goc["series"][["strat_net_ret", "bench_ret", "position"]].add_prefix("s1_goc_"),
            s2_dur["series"][["strat_net_ret", "bench_ret", "weight"]].add_prefix("s2_dur_"),
            s3_cred["series"].add_prefix("s3_"),
        ],
        axis=1,
    )

    summary = {
        "strategy_1_ust_2s10s_steepener": {
            k: v for k, v in s1_ust.items() if k != "series"
        },
        "strategy_1_goc_2s10s_steepener": {
            k: v for k, v in s1_goc.items() if k != "series"
        },
        "strategy_2_ust_10y_duration": {
            k: v for k, v in s2_dur.items() if k != "series"
        },
        "strategy_3_credit_regime_overlay": {
            k: v for k, v in s3_cred.items() if k != "series"
        },
    }
    return summary, ts


def main() -> None:
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    panel = pd.read_parquet(DATA_DIR / "rates_panel.parquet")
    curve_analytics = json.loads((OUTPUTS_DIR / "curve_analytics.json").read_text(encoding="utf-8"))
    provenance = json.loads((DATA_DIR / "provenance.json").read_text(encoding="utf-8"))

    bt_summary, ts = run_all_backtests(panel)
    ts.to_csv(OUTPUTS_DIR / "backtest_timeseries.csv", float_format="%.6f")

    metrics = {
        "provenance": {
            "fetch_utc": provenance["fetch_utc"],
            "panel_start_date": provenance["panel_start_date"],
            "panel_end_date": provenance["panel_end_date"],
            "panel_observations": provenance["panel_observations"],
            "usdcad_observations": provenance["usdcad_observations"],
            "usdcad_start_date": provenance["usdcad_start_date"],
            "credit_oas_observations": provenance["credit_oas_observations"],
            "credit_oas_start_date": provenance["credit_oas_start_date"],
            "series_count": len(provenance["series"]),
        },
        "curve_analytics": curve_analytics,
        "backtests": bt_summary,
    }
    (OUTPUTS_DIR / "metrics.json").write_text(
        json.dumps(metrics, indent=2) + "\n", encoding="utf-8"
    )

    for name, res in bt_summary.items():
        print(f"\n=== {name} ===")
        if "strategy_net" in res:
            print("  NET :", res["strategy_net"])
            bkey = [k for k in res if k.startswith("benchmark_")][0]
            print("  BNCH:", res[bkey])
        else:
            for sub in ["ig", "hy"]:
                print(f"  [{sub.upper()}] NET :", res[sub]["strategy_net"])
                print(f"  [{sub.upper()}] BNCH:", res[sub]["benchmark_buy_hold_credit"])
                print(
                    f"  [{sub.upper()}] Fwd20d OAS Risk-Off={res[sub]['mean_fwd_20d_oas_chg_risk_off_bps']} bps "
                    f"vs Risk-On={res[sub]['mean_fwd_20d_oas_chg_risk_on_bps']} bps"
                )


if __name__ == "__main__":
    main()
