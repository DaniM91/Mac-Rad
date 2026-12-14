import json
import os
import time
import urllib.request
from datetime import datetime, timezone

def call_gemini(prompt, api_key, retries=3):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-4-hydrogen:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}]
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=180) as response:
                result = json.loads(response.read().decode("utf-8"))
            return result["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as e:
            if attempt == retries:
                raise e
            print(f"Tentativo {attempt} fallito ({e}), riprovo tra 15 secondi...")
            time.sleep(15)

def main():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Manca la variabile GEMINI_API_KEY nei Secrets.")

    with open("data/raw/latest_macro.json", "r", encoding="utf-8") as f:
        macro_data = json.load(f)

    prompt = f"""Sei un analista macroeconomico e di materie prime.
Analizza questi dati di mercato appena raccolti:
{json.dumps(macro_data, indent=2)}

Scrivi un report sintetico in italiano e in formato Markdown con esattamente queste 4 sezioni:
1. **Quadro attuale** (riassunto numerico ordinato di tutti gli asset e indicatori presenti nel JSON)
2. **Variazioni rilevanti** (evidenzia i movimenti giornalieri e mensili più significativi)
3. **Lettura del ciclo** (cosa suggerisce la combinazione di energia, metalli, dollaro, volatilità e tassi su inflazione e rischio)
4. **Segnali da monitorare** (2-3 livelli o eventi concreti da tenere d'occhio nei prossimi giorni)

Sii oggettivo, concreto e non inventare dati che non sono presenti nel JSON."""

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
