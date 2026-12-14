import glob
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

def find_past_committee(min_days_old=5):
    today = datetime.now(timezone.utc).date()
    candidates = []

    for path in glob.glob("reports/committee_*.md"):
        filename = os.path.basename(path)
        date_str = filename.replace("committee_", "").replace(".md", "")
        try:
            file_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            age_days = (today - file_date).days
            if age_days >= min_days_old:
                candidates.append((abs(age_days - 7), file_date, path))
        except ValueError:
            continue

    if not candidates:
        return None, None

    # Sceglie il verdetto più vicino a 7 giorni fa
    candidates.sort(key=lambda x: x[0])
    _, chosen_date, chosen_path = candidates[0]
    return chosen_date.strftime("%Y-%m-%d"), chosen_path

def main():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Manca la variabile GEMINI_API_KEY nei Secrets.")

    past_date, past_path = find_past_committee(min_days_old=5)
    if not past_path:
        print("Nessun verdetto di almeno 5 giorni fa trovato. Salto la revisione per oggi.")
        return

    with open(past_path, "r", encoding="utf-8") as f:
        past_committee = f.read()

    with open("data/raw/latest_macro.json", "r", encoding="utf-8") as f:
        current_macro = json.load(f)

    # Pausa di sicurezza per non saturare il limite al minuto di Gemini
    time.sleep(15)

    prompt = f"""Sei l'Agente REVISORE (Auditor) di un comitato macro-finanziario.
Confronta il verdetto emesso il {past_date} con i prezzi reali di mercato di OGGI.

VERDETTO PASSATO ({past_date}):
{past_committee}

DATI DI MERCATO ATTUALI:
{json.dumps(current_macro, indent=2)}

Scrivi in italiano una pagella molto sintetica (massimo 150 parole) con esattamente queste 3 voci:
1. **Esito (Bull vs Bear):** chi ha avuto più ragione nei fatti e perché (cita i numeri).
2. **Voto al Giudice:** voto da 1 a 10 sul bias scelto allora.
3. **Lezione per la memoria:** 1 sola frase concreta da ricordare nelle prossime analisi."""

    review_text = call_gemini(prompt, api_key)
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    review_doc = f"# Revisione Macro Radar - {today_str} (su verdetto del {past_date})\n\n{review_text}\n"
    with open("reports/latest_review.md", "w", encoding="utf-8") as f:
        f.write(review_doc)

    # Aggiorna il diario della memoria storica (mantiene solo le ultime 5 revisioni)
    memory_entry = f"### Revisione del {today_str} (verdetto del {past_date})\n{review_text}\n\n---\n\n"
    existing_memory = ""
    if os.path.exists("reports/memory_log.md"):
        with open("reports/memory_log.md", "r", encoding="utf-8") as f:
            existing_memory = f.read()

    blocks = [b.strip() for b in existing_memory.split("---") if b.strip()]
    updated_blocks = [memory_entry.replace("---", "").strip()] + blocks[:4]
    with open("reports/memory_log.md", "w", encoding="utf-8") as f:
        f.write("\n\n---\n\n".join(updated_blocks) + "\n")

    print(f"Revisione completata sul verdetto del {past_date} e salvata in reports/memory_log.md")

if __name__ == "__main__":
    main()
