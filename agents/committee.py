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

    with open("reports/latest_report.md", "r", encoding="utf-8") as f:
        analyst_report = f.read()

    memory_context = "Nessuna revisione storica disponibile ancora."
    if os.path.exists("reports/memory_log.md"):
        with open("reports/memory_log.md", "r", encoding="utf-8") as f:
            memory_context = f.read()[:2000]

    # Pausa di sicurezza dopo l'Analista per non saturare il limite al minuto
    time.sleep(10)

    committee_prompt = f"""Simula un comitato d'investimento composto da 3 ruoli distinti basandoti SOLO su questo report macro e materie prime:

{analyst_report}

MEMORIA STORICA (lezioni dalle revisioni passate, usale per calibrare meglio il giudizio):
{memory_context}

Scrivi in italiano e in formato Markdown esattamente queste 3 sezioni:

## Tesi Bull
(Massimo 120 parole, punti elenco: gli argomenti più forti a favore di uno scenario costruttivo/rialzista su energia e asset rischiosi.)

## Tesi Bear
(Massimo 120 parole, punti elenco: i rischi principali, le contraddizioni e gli argomenti a favore di uno scenario difensivo/ribassista.)

## Verdetto del Giudice
(Massimo 180 parole con:
1. **Sintesi del dibattito**: quale tesi è oggi più solida nei numeri
2. **Bias prevalente**: Costruttivo / Neutrale / Difensivo
3. **Condizioni di invalidazione**: 2 eventi o livelli concreti che farebbero cambiare idea)"""

    committee_text = call_gemini(committee_prompt, api_key)

    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    full_doc = f"# Comitato Macro Radar - {today_str}\n\n{committee_text}\n"

    with open("reports/latest_committee.md", "w", encoding="utf-8") as f:
        f.write(full_doc)

    with open(f"reports/committee_{today_str}.md", "w", encoding="utf-8") as f:
        f.write(full_doc)

    print("Comitato salvato in reports/latest_committee.md")

if __name__ == "__main__":
    main()
