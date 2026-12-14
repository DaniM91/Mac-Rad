import json
import os
import re
from datetime import datetime, timezone

INITIAL_CAPITAL = 10000.0
PORTFOLIO_PATH = "data/portfolio.json"

ALLOCATIONS = {
    "Costruttivo": {"Copper": 0.35, "WTI Crude Oil": 0.35, "Gold": 0.15, "Cash": 0.15},
    "Neutrale": {"Copper": 0.20, "WTI Crude Oil": 0.20, "Gold": 0.25, "Cash": 0.35},
    "Difensivo": {"Copper": 0.05, "WTI Crude Oil": 0.05, "Gold": 0.40, "Cash": 0.50},
}

def detect_bias(committee_text):
    lower = committee_text.lower()
    # Cerca vicino a "bias prevalente"
    match = re.search(r"bias prevalente[^\n]*", lower)
    snippet = match.group(0) if match else lower
    if "costruttivo" in snippet:
        return "Costruttivo"
    if "difensivo" in snippet:
        return "Difensivo"
    return "Neutrale"

def get_prices(macro_data):
    assets = macro_data.get("assets", {})
    prices = {}
    for asset in ["Copper", "WTI Crude Oil", "Gold"]:
        info = assets.get(asset, {})
        if "price" in info and isinstance(info["price"], (int, float)) and info["price"] > 0:
            prices[asset] = float(info["price"])
    return prices

def load_portfolio():
    if os.path.exists(PORTFOLIO_PATH):
        with open(PORTFOLIO_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "initial_capital": INITIAL_CAPITAL,
        "cash": INITIAL_CAPITAL,
        "positions": {"Copper": 0.0, "WTI Crude Oil": 0.0, "Gold": 0.0},
        "last_bias": None,
        "history": [],
    }

def main():
    with open("data/raw/latest_macro.json", "r", encoding="utf-8") as f:
        macro_data = json.load(f)

    committee_text = ""
    if os.path.exists("reports/latest_committee.md"):
        with open("reports/latest_committee.md", "r", encoding="utf-8") as f:
            committee_text = f.read()

    prices = get_prices(macro_data)
    if len(prices) < 3:
        print("Prezzi incompleti in latest_macro.json, salto l'aggiornamento del portafoglio.")
        return

    bias = detect_bias(committee_text)
    portfolio = load_portfolio()

    # 1. Calcola il valore attuale (Mark-to-Market)
    total_value = portfolio["cash"]
    for asset, qty in portfolio["positions"].items():
        total_value += qty * prices[asset]

    rebalanced = False
    # 2. Ribilancia solo se è il primo giorno o se il Bias è cambiato
    if portfolio["last_bias"] != bias:
        target = ALLOCATIONS[bias]
        portfolio["cash"] = round(total_value * target["Cash"], 2)
        for asset in ["Copper", "WTI Crude Oil", "Gold"]:
            target_eur = total_value * target[asset]
            portfolio["positions"][asset] = round(target_eur / prices[asset], 6)
        portfolio["last_bias"] = bias
        rebalanced = True

    # 3. Aggiorna lo storico giornaliero
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    pnl_pct = round(((total_value - portfolio["initial_capital"]) / portfolio["initial_capital"]) * 100, 2)

    entry = {
        "date": today_str,
        "total_value": round(total_value, 2),
        "pnl_pct": pnl_pct,
        "bias": bias,
        "rebalanced": rebalanced,
    }

    # Sovrascrive se eseguito più volte nello stesso giorno
    portfolio["history"] = [h for h in portfolio["history"] if h["date"] != today_str]
    portfolio["history"].append(entry)

    os.makedirs("data", exist_ok=True)
    with open(PORTFOLIO_PATH, "w", encoding="utf-8") as f:
        json.dump(portfolio, f, indent=2)

    # 4. Salva un riassunto leggibile in Markdown
    action_note = "Ribilanciato sul nuovo Bias" if rebalanced else "Nessun ribilanciamento (Bias invariato)"
    summary = (
        f"# Portafoglio Virtuale Macro Radar - {today_str}\n\n"
        f"- **Valore totale:** {entry['total_value']:.2f} € ({pnl_pct:+.2f}%)\n"
        f"- **Bias attivo:** {bias} ({action_note})\n"
        f"- **Cash:** {portfolio['cash']:.2f} €\n"
        f"- **Oro:** {portfolio['positions']['Gold']:.4f} quote (~{portfolio['positions']['Gold'] * prices['Gold']:.2f} €)\n"
        f"- **Petrolio WTI:** {portfolio['positions']['WTI Crude Oil']:.4f} quote (~{portfolio['positions']['WTI Crude Oil'] * prices['WTI Crude Oil']:.2f} €)\n"
        f"- **Rame:** {portfolio['positions']['Copper']:.4f} quote (~{portfolio['positions']['Copper'] * prices['Copper']:.2f} €)\n"
    )
    os.makedirs("reports", exist_ok=True)
    with open("reports/latest_portfolio.md", "w", encoding="utf-8") as f:
        f.write(summary)

    print(f"Portafoglio aggiornato: {entry['total_value']:.2f} € ({pnl_pct:+.2f}%) - Bias: {bias}")

if __name__ == "__main__":
    main()
