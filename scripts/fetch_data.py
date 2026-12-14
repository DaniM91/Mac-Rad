import json
import os
import urllib.parse
import urllib.request
from datetime import datetime, timezone

TICKERS = {
    "WTI Crude Oil": "CL=F",
    "Natural Gas": "NG=F",
    "Gold": "GC=F",
    "US 10Y Treasury": "^TNX",
    "Brent Crude Oil": "BZ=F",
    "Copper": "HG=F",
    "US Dollar Index (DXY)": "DX-Y.NYB",
    "VIX Volatility": "^VIX",
}

def fetch_ticker_data(symbol):
    encoded = urllib.parse.quote(symbol, safe="")
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{encoded}?range=1mo&interval=1d"
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"}
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))

    result = data["chart"]["result"][0]
    closes = [c for c in result["indicators"]["quote"][0]["close"] if c is not None]

    if not closes:
        return {"error": "Nessun dato disponibile"}

    latest = closes[-1]
    prev_day = closes[-2] if len(closes) >= 2 else latest
    first_month = closes[0]

    daily_pct = ((latest - prev_day) / prev_day) * 100 if prev_day else 0.0
    monthly_pct = ((latest - first_month) / first_month) * 100 if first_month else 0.0

    return {
        "symbol": symbol,
        "price": round(latest, 3),
        "daily_change_pct": round(daily_pct, 2),
        "monthly_change_pct": round(monthly_pct, 2),
    }

def main():
    output = {
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "assets": {}
    }

    for name, symbol in TICKERS.items():
        try:
            output["assets"][name] = fetch_ticker_data(symbol)
            print(f"Scaricato: {name} ({symbol})")
        except Exception as e:
            output["assets"][name] = {"symbol": symbol, "error": str(e)}
            print(f"Errore su {name} ({symbol}): {e}")

    os.makedirs("data/raw", exist_ok=True)
    with open("data/raw/latest_macro.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

    print("Dati salvati in data/raw/latest_macro.json")

if __name__ == "__main__":
    main()
