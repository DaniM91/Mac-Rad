import json
import os
import urllib.request
from datetime import datetime, timezone

# Soglie personalizzabili
DAILY_MOVE_THRESHOLD_PCT = 3.0
VIX_THRESHOLD = 25.0
DASHBOARD_URL = "https://danim91.github.io/Mac-Rad/"

def send_telegram_message(token, chat_id, text):
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "disable_web_page_preview": True,
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        result = json.loads(response.read().decode("utf-8"))
        if not result.get("ok"):
            raise RuntimeError(f"Errore Telegram: {result}")

def main():
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    force_test = os.environ.get("FORCE_TEST", "false").lower() == "true"

    if not token or not chat_id:
        raise ValueError("Mancano TELEGRAM_BOT_TOKEN o TELEGRAM_CHAT_ID nei Secrets.")

    with open("data/raw/latest_macro.json", "r", encoding="utf-8") as f:
        macro = json.load(f)

    alerts = []
    for name, info in macro.get("assets", {}).items():
        if "error" in info:
            continue

        price = info.get("price")
        daily_pct = info.get("daily_change_pct", 0.0)

        if name == "VIX Volatility" and isinstance(price, (int, float)) and price >= VIX_THRESHOLD:
            alerts.append(f"⚠️ {name}: {price} (soglia {VIX_THRESHOLD})")

        if isinstance(daily_pct, (int, float)) and abs(daily_pct) >= DAILY_MOVE_THRESHOLD_PCT:
            direction = "📈" if daily_pct > 0 else "📉"
            alerts.append(f"{direction} {name}: {daily_pct:+.2f}% oggi (prezzo: {price})")

    if not alerts and not force_test:
        print("Nessuna soglia critica superata. Nessuna notifica inviata.")
        return

    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    if alerts:
        body = "\n".join(alerts)
        message = f"🚨 ALERT MACRO RADAR ({now_utc})\n\n{body}\n\n📊 Dashboard: {DASHBOARD_URL}"
    else:
        message = (
            f"✅ TEST ALERT MACRO RADAR ({now_utc})\n\n"
            f"Nessuna soglia critica superata al momento (soglie: ±{DAILY_MOVE_THRESHOLD_PCT}% o VIX a {VIX_THRESHOLD}).\n\n"
            f"📊 Dashboard: {DASHBOARD_URL}"
        )

    send_telegram_message(token, chat_id, message)
    print("Alert Telegram inviato con successo.")

if __name__ == "__main__":
    main()
