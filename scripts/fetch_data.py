import csv
import json
import os
import time
import urllib.request
from datetime import datetime, timezone

SERIES = {
    "wti_oil_usd": "DCOILWTICO",
    "natural_gas_usd": "DHHNGSP",
    "breakeven_inflation_10y_pct": "T10YIE",
}

def fetch_fred_series(series_id, retries=3):
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    req = urllib.request.Request(url, headers=headers)

    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=60) as response:
                lines = response.read().decode("utf-8").splitlines()
            break
        except Exception as e:
            if attempt == retries:
                raise e
            print(f"Tentativo {attempt} fallito per {series_id}, riprovo tra 5 secondi...")
            time.sleep(5)

    valid_rows = []
    for row in csv.reader(lines[1:]):
        if len(row) == 2 and row[1] not in ("", "."):
            valid_rows.append((row[0], float(row[1])))

    latest_date, latest_val = valid_rows[-1]
    prev_val = valid_rows[-2][1] if len(valid_rows) >= 2 else latest_val
    month_ago_val = valid_rows[-22][1] if len(valid_rows) >= 22 else latest_val

    return {
        "series_id": series_id,
        "date": latest_date,
        "value": latest_val,
        "daily_change": round(latest_val - prev_val, 4),
        "monthly_change": round(latest_val - month_ago_val, 4),
    }

def main():
    os.makedirs("data/raw", exist_ok=True)
    results = {
        "updated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
        "indicators": {},
    }

    for name, series_id in SERIES.items():
        results["indicators"][name] = fetch_fred_series(series_id)
        time.sleep(2)

    with open("data/raw/latest_macro.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print("Dati salvati correttamente in data/raw/latest_macro.json")

if __name__ == "__main__":
    main()
