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

    with open("reports/latest_report.md", "r", encoding="utf-8") as f:
        analyst_report = f.read()

    bull_prompt = f"""Sei l'analista BULL (rialzista/ottimista) di un comitato d'investimento.
Leggi questo report macro e materie prime:
{analyst_report}

Scrivi in italiano (massimo 150 parole, punti elenco) gli argomenti più forti a favore di uno scenario costruttivo/rialzista su energia e asset rischiosi basandoti SOLO sui dati presenti."""

    bull_view = call_gemini(bull_prompt, api_key)
    time.sleep(2)

    bear_prompt = f"""Sei l'analista BEAR (ribassista/difensivo) di un comitato d'investimento.
Leggi questo report macro e materie prime:
{analyst_report}

Scrivi in italiano (massimo 150 parole, punti elenco) i rischi principali, le contraddizioni e gli argomenti a favore di uno scenario difensivo/ribassista basandoti SOLO sui dati presenti."""

    bear_view = call_gemini(bear_prompt, api_key)
    time.sleep(2)

    judge_prompt = f"""Sei il GIUDICE (Chief Investment Officer) del comitato.
Hai davanti il report iniziale e le due tesi opposte:

REPORT:
{analyst_report}

TESI BULL:
{bull_view}

TESI BEAR:
{bear_view}

Scrivi in italiano un verdetto sintetico (massimo 200 parole) con:
1. **Sintesi del dibattito** (quale delle due tesi è oggi più solida nei numeri)
2. **Bias prevalente** (Costruttivo / Neutrale / Difensivo)
3. **Condizioni di invalidazione** (2 eventi o livelli concreti che ti farebbero cambiare idea)"""

    judge_verdict = call_gemini(judge_prompt, api_key)

    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    full_doc = (
        f"# Comitato Macro Radar - {today_str}\n\n"
        f"## Tesi Bull\n{bull_view}\n\n"
        f"## Tesi Bear\n{bear_view}\n\n"
        f"## Verdetto del Giudice\n{judge_verdict}\n"
    )

    with open("reports/latest_committee.md", "w", encoding="utf-8") as f:
        f.write(full_doc)

    with open(f"reports/committee_{today_str}.md", "w", encoding="utf-8") as f:
        f.write(full_doc)

    print("Comitato salvato in reports/latest_committee.md")

if __name__ == "__main__":
    main()
