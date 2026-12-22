"""Fetch live Canadian & US sovereign yields and FX benchmarks from Bank of Canada Valet and FRED."""
from __future__ import annotations

import json
import os
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DATA.mkdir(parents=True, exist_ok=True)


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "SherifMorsiResearch/1.0 (shmorsi@outlook.com)"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_boc(series: str) -> dict:
    url = f"https://www.bankofcanada.ca/valet/observations/{series}/json?recent=10"
    d = fetch_json(url)
    obs = [o for o in d.get("observations", []) if o.get(series, {}).get("v") is not None]
    last = obs[-1]
    return {"series": series, "date": last["d"], "value": float(last[series]["v"])}


def fetch_fred(series: str, api_key: str) -> dict:
    url = (
        f"https://api.stlouisfed.org/fred/series/observations?"
        f"series_id={series}&api_key={api_key}&file_type=json&limit=10&sort_order=desc"
    )
    d = fetch_json(url)
    obs = [o for o in d.get("observations", []) if o.get("value") not in (None, ".")]
    last = obs[0]
    return {"series": series, "date": last["date"], "value": float(last["value"])}


def main() -> None:
    api_key = os.environ.get("FRED_API_KEY", "")
    market = {
        "fetch_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "boc_policy_rate": fetch_boc("V39079"),
        "goc_10y": fetch_boc("BD.CDN.10YR.DQ.YLD"),
        "goc_long": fetch_boc("BD.CDN.LONG.DQ.YLD"),
        "ust_10y": fetch_fred("DGS10", api_key),
        "ust_10y_real": fetch_fred("DFII10", api_key),
        "usdcad": fetch_fred("DEXCAUS", api_key),
        "us_hy_oas": fetch_fred("BAMLH0A0HYM2", api_key),
    }
    (DATA / "market_anchors.json").write_text(json.dumps(market, indent=2))
    print("Fetched live BoC Valet + FRED anchors:", {k: v["value"] for k, v in market.items() if isinstance(v, dict)})


if __name__ == "__main__":
    main()
