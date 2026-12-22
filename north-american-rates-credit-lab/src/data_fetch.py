"""Live data ingestion pipeline for Bank of Canada Valet API and FRED API.

Fetches daily multi-year sovereign yield curves, policy rates, FX, inflation
expectations, real yields, and US corporate credit spreads (2015-present),
aligns onto a common business-day calendar without backfilling, and writes
CSV/Parquet + provenance metadata.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"

START_DATE = "2015-01-01"

BOC_SERIES: dict[str, str] = {
    "goc_2y": "BD.CDN.2YR.DQ.YLD",
    "goc_3y": "BD.CDN.3YR.DQ.YLD",
    "goc_5y": "BD.CDN.5YR.DQ.YLD",
    "goc_7y": "BD.CDN.7YR.DQ.YLD",
    "goc_10y": "BD.CDN.10YR.DQ.YLD",
    "goc_30y": "BD.CDN.LONG.DQ.YLD",
    "boc_target": "V39079",
    "usdcad": "FXUSDCAD",
}

FRED_SERIES: dict[str, str] = {
    "ust_2y": "DGS2",
    "ust_5y": "DGS5",
    "ust_10y": "DGS10",
    "ust_30y": "DGS30",
    "effr": "EFFR",
    "us_10y_breakeven": "T10YIE",
    "us_10y_real": "DFII10",
    "us_ig_oas": "BAMLC0A0CM",
    "us_hy_oas": "BAMLH0A0HYM2",
}

# Full-history sovereign & macro-rates columns (2015-present)
CORE_SOVEREIGN_COLS = [
    "goc_2y",
    "goc_3y",
    "goc_5y",
    "goc_7y",
    "goc_10y",
    "goc_30y",
    "boc_target",
    "ust_2y",
    "ust_5y",
    "ust_10y",
    "ust_30y",
    "effr",
    "us_10y_breakeven",
    "us_10y_real",
]

# Partial-history columns preserved from their true live inception (zero backfill)
PARTIAL_HISTORY_COLS = [
    "usdcad",      # BoC Valet FXUSDCAD starts 2017-01-03
    "us_ig_oas",   # FRED ICE BofA OAS rolling window
    "us_hy_oas",   # FRED ICE BofA OAS rolling window
]


def fetch_boc_series(series_id: str, start_date: str = START_DATE) -> pd.Series:
    """Fetch a single daily series from the Bank of Canada Valet API."""
    url = f"https://www.bankofcanada.ca/valet/observations/{series_id}/json"
    resp = requests.get(
        url,
        params={"start_date": start_date},
        headers={"User-Agent": "north-american-rates-credit-lab/1.0"},
        timeout=30,
    )
    resp.raise_for_status()
    payload = resp.json()
    records: list[tuple[str, float]] = []
    for obs in payload.get("observations", []):
        dt = obs.get("d")
        val_obj = obs.get(series_id)
        if not dt or not isinstance(val_obj, dict):
            continue
        raw = val_obj.get("v")
        if raw in (None, "", "."):
            continue
        try:
            records.append((dt, float(raw)))
        except ValueError:
            continue
    if not records:
        raise RuntimeError(f"No observations returned for BoC series {series_id}")
    idx = pd.to_datetime([r[0] for r in records])
    s = pd.Series([r[1] for r in records], index=idx, name=series_id, dtype="float64")
    return s[~s.index.duplicated(keep="last")].sort_index()


def fetch_fred_series(
    series_id: str,
    api_key: str,
    start_date: str = START_DATE,
) -> pd.Series:
    """Fetch a single daily series from the FRED API."""
    url = "https://api.stlouisfed.org/fred/series/observations"
    resp = requests.get(
        url,
        params={
            "series_id": series_id,
            "api_key": api_key,
            "file_type": "json",
            "observation_start": start_date,
        },
        headers={"User-Agent": "north-american-rates-credit-lab/1.0"},
        timeout=30,
    )
    resp.raise_for_status()
    payload = resp.json()
    records: list[tuple[str, float]] = []
    for obs in payload.get("observations", []):
        dt = obs.get("date")
        raw = obs.get("value")
        if not dt or raw in (None, "", "."):
            continue
        try:
            records.append((dt, float(raw)))
        except ValueError:
            continue
    if not records:
        raise RuntimeError(f"No observations returned for FRED series {series_id}")
    idx = pd.to_datetime([r[0] for r in records])
    s = pd.Series([r[1] for r in records], index=idx, name=series_id, dtype="float64")
    return s[~s.index.duplicated(keep="last")].sort_index()


def build_panel(start_date: str = START_DATE) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Fetch all BoC and FRED series and construct the aligned daily panel."""
    api_key = os.environ.get("FRED_API_KEY", "").strip()
    if not api_key:
        raise EnvironmentError("FRED_API_KEY environment variable is required.")

    raw_series: dict[str, pd.Series] = {}
    series_meta: dict[str, dict[str, Any]] = {}

    for col, sid in BOC_SERIES.items():
        s = fetch_boc_series(sid, start_date=start_date)
        raw_series[col] = s
        series_meta[col] = {
            "source": "Bank of Canada Valet API",
            "series_id": sid,
            "raw_observations": int(len(s)),
            "first_date": s.index.min().strftime("%Y-%m-%d"),
            "last_date": s.index.max().strftime("%Y-%m-%d"),
        }

    for col, sid in FRED_SERIES.items():
        s = fetch_fred_series(sid, api_key=api_key, start_date=start_date)
        raw_series[col] = s
        series_meta[col] = {
            "source": "FRED API",
            "series_id": sid,
            "raw_observations": int(len(s)),
            "first_date": s.index.min().strftime("%Y-%m-%d"),
            "last_date": s.index.max().strftime("%Y-%m-%d"),
        }

    core_start = max(raw_series[c].index.min() for c in CORE_SOVEREIGN_COLS)
    core_end = min(raw_series[c].index.max() for c in CORE_SOVEREIGN_COLS)

    all_dates = pd.DatetimeIndex(
        sorted(set().union(*(s.index for s in raw_series.values())))
    )
    all_dates = all_dates[(all_dates >= core_start) & (all_dates <= core_end)]
    all_dates = all_dates[all_dates.day_of_week < 5]

    raw_df = pd.DataFrame({col: s.reindex(all_dates) for col, s in raw_series.items()})
    raw_df = raw_df.dropna(subset=["goc_10y", "ust_10y"], how="all")

    panel = raw_df.copy()
    for col in CORE_SOVEREIGN_COLS:
        panel[col] = panel[col].ffill(limit=3)

    # Forward-fill partial-history series strictly from their true live start date (zero backfill)
    for col in PARTIAL_HISTORY_COLS:
        col_start = raw_series[col].index.min()
        mask = panel.index >= col_start
        panel.loc[mask, col] = panel.loc[mask, col].ffill(limit=3)

    panel = panel.dropna(subset=CORE_SOVEREIGN_COLS)
    panel.index.name = "date"

    panel["goc_observed"] = raw_df["goc_10y"].reindex(panel.index).notna().astype(int)
    panel["ust_observed"] = raw_df["ust_10y"].reindex(panel.index).notna().astype(int)

    usdcad_valid = panel["usdcad"].dropna()
    credit_valid = panel[["us_ig_oas", "us_hy_oas"]].dropna()

    provenance: dict[str, Any] = {
        "fetch_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "requested_start_date": start_date,
        "panel_start_date": panel.index.min().strftime("%Y-%m-%d"),
        "panel_end_date": panel.index.max().strftime("%Y-%m-%d"),
        "panel_observations": int(len(panel)),
        "usdcad_observations": int(len(usdcad_valid)),
        "usdcad_start_date": usdcad_valid.index.min().strftime("%Y-%m-%d"),
        "usdcad_end_date": usdcad_valid.index.max().strftime("%Y-%m-%d"),
        "credit_oas_observations": int(len(credit_valid)),
        "credit_oas_start_date": credit_valid.index.min().strftime("%Y-%m-%d"),
        "credit_oas_end_date": credit_valid.index.max().strftime("%Y-%m-%d"),
        "holiday_alignment_rule": (
            "Weekdays where at least one of GoC 10Y or UST 10Y is observed; "
            "max 3-business-day forward-fill for US/Canada holiday offsets; "
            "zero backfilling for partial-history series (FXUSDCAD, ICE BofA OAS)."
        ),
        "series": series_meta,
    }
    return panel, provenance


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    panel, provenance = build_panel()
    csv_path = DATA_DIR / "rates_panel.csv"
    parquet_path = DATA_DIR / "rates_panel.parquet"
    prov_path = DATA_DIR / "provenance.json"

    panel.to_csv(csv_path, float_format="%.6f")
    panel.to_parquet(parquet_path)
    prov_path.write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")

    print(
        f"Saved panel: {len(panel)} rows "
        f"({provenance['panel_start_date']} to {provenance['panel_end_date']}), "
        f"{len(panel.columns)} columns."
    )
    print(
        f"USD/CAD coverage: {provenance['usdcad_observations']} rows "
        f"({provenance['usdcad_start_date']} to {provenance['usdcad_end_date']})."
    )
    print(
        f"Credit OAS coverage: {provenance['credit_oas_observations']} rows "
        f"({provenance['credit_oas_start_date']} to {provenance['credit_oas_end_date']})."
    )


if __name__ == "__main__":
    main()
