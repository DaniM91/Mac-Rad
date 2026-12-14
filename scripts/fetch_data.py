import json
import os
import urllib.request
from datetime import datetime, timezone

TICKERS = {
    "wti_oil_usd": "CL=F",
    "natural_gas_usd": "NG=F",
    "gold_usd": "GC=F",
    "us_10y_yield_pct": "^TNX",
}

def fetch_yahoo(symbol):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d&range=1mo"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as response:
        data = json.loads(response.read().decode("utf-8"))

    result = data["chart"]["result"][0]
    timestamps = result["timestamp"]
    closes = result["indicators"]["quote"][0]["close"]

    valid = [(t, c) for t, c in zip(timestamps, closes) if c is not None]
    latest_ts, latest_val = valid[-1]
    prev_val = valid[-2][1] if len(valid) >= 2 else latest_val
    first_val = valid[0][1]

    return {
        "symbol": symbol,
        "date": datetime.fromtimestamp(latest_ts, timezone.utc).strftime("%Y-%m-%d"),
        "value": round(latest_val, 4),
        "daily_change": round(latest_val - prev_val, 4),
        "monthly_change": round(latest_val - first_val, 4),
    }

def main():
    os.makedirs("data/raw", exist_ok=True)
    results = {
        "updated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
        "indicators": {},
    }

    for name, symbol in TICKERS.items():
        results["indicators"][name] = fetch_yahoo(symbol)

    with open("data/raw/latest_macro.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print("Dati salvati correttamente in data/raw/latest_macro.json")

if __name__ == "__main__":
    main()
