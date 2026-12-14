import json
import os
import time
import urllib.request
from datetime import datetime, timezone

MODELS = [
    "gemini-4-hydrogen",
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-flash-latest",
]

def call_gemini(prompt, api_key, retries_per_model=2):
    payload = {
        "contents": [{"parts": [{"text": prompt}]}]
    }
    data = json.dumps(payload).encode("utf-8")
    last_error = None

    for model in MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        for attempt in range(1, retries_per_model + 1):
            try:
                with urllib.request.urlopen(req, timeout=180) as response:
                    result = json.loads(response.read().decode("utf-8"))
                print(f"Risposta ricevuta dal modello: {model}")
                return result["candidates"][0]["content"]["parts"][0]["text"]
            except Exception as e:
                last_error = e
                print(f"[{model}] Tentativo {attempt}/{retries_per_model} fallito ({e})")
                if attempt < retries_per_model:
                    time.sleep(15)
        print("Passo al modello di riserva successivo...")

    raise last_error

def main():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Manca la variabile GEMINI_API_KEY nei Secrets.")

    with open("data/raw/latest_macro.json", "r", encoding="utf-8") as f:
        macro_data = json.load(f)

    news_data = {"headlines": []}
    if os.path.exists("data/raw/latest_news.json"):
        with open("data/raw/latest_news.json", "r", encoding="utf-8") as f:
            news_data = json.load(f)

    prompt = f"""Sei un analista macroeconomico e di materie prime.
Analizza questi dati di mercato appena raccolti:
{json.dumps(macro_data, indent=2)}

Ecco i principali titoli di notizie macroeconomiche e sulle materie prime delle ultime ore:
{json.dumps(news_data.get("headlines", []), indent=2, ensure_ascii=False)}

Scrivi un report sintetico in italiano e in formato Markdown con esattamente queste 4 sezioni:
1. **Quadro attuale** (riassunto numerico ordinato di tutti gli asset e indicatori presenti nel JSON)
2. **Variazioni rilevanti e catalizzatori** (collega i movimenti giornalieri/mensili più significativi alle notizie reali presenti nei titoli)
3. **Lettura del ciclo** (cosa suggerisce la combinazione di energia, metalli, dollaro, volatilità, tassi e notizie su inflazione e rischio)
4. **Segnali da monitorare** (2-3 livelli o eventi concreti da tenere d'occhio nei prossimi giorni)

Sii oggettivo, concreto e non inventare dati o notizie non presenti nei JSON."""

    report_text = call_gemini(prompt, api_key)

    os.makedirs("reports", exist_ok=True)
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    header = f"# Macro Radar Report - {today_str}\n\n"

    with open("reports/latest_report.md", "w", encoding="utf-8") as f:
        f.write(header + report_text)

    with open(f"reports/report_{today_str}.md", "w", encoding="utf-8") as f:
        f.write(header + report_text)

    print(f"Report salvato in reports/latest_report.md e reports/report_{today_str}.md")

if __name__ == "__main__":
    main()
