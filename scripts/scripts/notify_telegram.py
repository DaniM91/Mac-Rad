import json
import os
import urllib.request

def send_telegram_message(token, chat_id, text):
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    if len(text) > 4000:
        text = text[:3990] + "\n...[tagliato]"

    payload = {
        "chat_id": chat_id,
        "text": text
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
    if not token or not chat_id:
        raise ValueError("Mancano TELEGRAM_BOT_TOKEN o TELEGRAM_CHAT_ID nei Secrets.")

    with open("reports/latest_committee.md", "r", encoding="utf-8") as f:
        committee_text = f.read()

    send_telegram_message(token, chat_id, committee_text)
    print("Notifica Telegram inviata con successo.")

if __name__ == "__main__":
    main()
