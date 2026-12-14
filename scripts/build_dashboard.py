import html
import json
import os
from datetime import datetime, timezone

def read_json(path, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default

def read_text(path, default="Nessun dato disponibile ancora."):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return default

def main():
    macro = read_json("data/raw/latest_macro.json", {"timestamp_utc": "-", "assets": {}})
    portfolio = read_json("data/portfolio.json", {"initial_capital": 10000, "last_bias": "N/D", "history": []})
    committee_md = read_text("reports/latest_committee.md")
    review_md = read_text("reports/latest_review.md", "Nessuna revisione storica disponibile ancora (si attiva dopo 5 giorni).")

    # Costruisce le card dei prezzi macro
    cards_html = ""
    for name, info in macro.get("assets", {}).items():
        if "error" in info:
            cards_html += f"""
            <div class="card">
              <div class="asset-name">{html.escape(name)}</div>
              <div class="price">N/D</div>
              <div class="sub">Errore dati</div>
            </div>"""
            continue
        price = info.get("price", "-")
        day = info.get("daily_change_pct", 0.0)
        month = info.get("monthly_change_pct", 0.0)
        day_cls = "pos" if day >= 0 else "neg"
        month_cls = "pos" if month >= 0 else "neg"
        cards_html += f"""
        <div class="card">
          <div class="asset-name">{html.escape(name)}</div>
          <div class="price">{price}</div>
          <div class="sub">
            1G: <span class="{day_cls}">{day:+.2f}%</span> |
            1M: <span class="{month_cls}">{month:+.2f}%</span>
          </div>
        </div>"""

    # Dati per il grafico del portafoglio
    history = portfolio.get("history", [])
    dates = [h["date"] for h in history]
    values = [h["total_value"] for h in history]
    latest_val = values[-1] if values else portfolio.get("initial_capital", 10000)
    latest_pnl = history[-1]["pnl_pct"] if history else 0.0
    active_bias = portfolio.get("last_bias") or "N/D"
    pnl_cls = "pos" if latest_pnl >= 0 else "neg"

    updated_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    page_html = f"""<!DOCTYPE html>
<html lang="it">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Macro Radar Dashboard</title>
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  <style>
    :root {{ --bg: #0f172a; --card: #1e293b; --text: #f1f5f9; --muted: #94a3b8; --pos: #22c55e; --neg: #ef4444; --accent: #38bdf8; }}
    body {{ font-family: system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--text); margin: 0; padding: 24px; line-height: 1.5; }}
    .container {{ max-width: 1100px; margin: 0 auto; }}
    header {{ display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; border-bottom: 1px solid #334155; padding-bottom: 12px; margin-bottom: 24px; }}
    h1 {{ margin: 0; font-size: 1.6rem; color: var(--accent); }}
    h2 {{ margin-top: 32px; font-size: 1.2rem; color: var(--accent); }}
    .meta {{ color: var(--muted); font-size: 0.9rem; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 14px; }}
    .card {{ background: var(--card); border-radius: 10px; padding: 16px; border: 1px solid #334155; }}
    .asset-name {{ font-size: 0.9rem; color: var(--muted); margin-bottom: 6px; }}
    .price {{ font-size: 1.4rem; font-weight: 700; }}
    .sub {{ font-size: 0.85rem; color: var(--muted); margin-top: 6px; }}
    .pos {{ color: var(--pos); font-weight: 600; }}
    .neg {{ color: var(--neg); font-weight: 600; }}
    .panel {{ background: var(--card); border-radius: 10px; padding: 20px; border: 1px solid #334155; margin-top: 16px; }}
    pre {{ white-space: pre-wrap; font-family: inherit; margin: 0; color: #e2e8f0; }}
    .stats-bar {{ display: flex; gap: 24px; flex-wrap: wrap; margin-bottom: 16px; font-size: 1.05rem; }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <h1>Macro Radar Dashboard</h1>
      <div class="meta">Ultimo aggiornamento: {html.escape(updated_utc)}</div>
    </header>

    <h2>Mercati &amp; Materie Prime</h2>
    <div class="grid">
      {cards_html}
    </div>

    <h2>Portafoglio Virtuale (Paper Trading)</h2>
    <div class="panel">
      <div class="stats-bar">
        <div><strong>Valore:</strong> {latest_val:.2f} &euro; (<span class="{pnl_cls}">{latest_pnl:+.2f}%</span>)</div>
        <div><strong>Bias attivo:</strong> {html.escape(str(active_bias))}</div>
      </div>
      <canvas id="portfolioChart" height="90"></canvas>
    </div>

    <h2>Ultimo Verdetto del Comitato</h2>
    <div class="panel">
      <pre>{html.escape(committee_md)}</pre>
    </div>

    <h2>Ultima Revisione (Scorecard)</h2>
    <div class="panel">
      <pre>{html.escape(review_md)}</pre>
    </div>
  </div>

  <script>
    const labels = {json.dumps(dates)};
    const dataPoints = {json.dumps(values)};
    const ctx = document.getElementById('portfolioChart').getContext('2d');
    new Chart(ctx, {{
      type: 'line',
      data: {{
        labels: labels.length ? labels : ['Inizio'],
        datasets: [{{
          label: 'Valore Portafoglio (€)',
          data: dataPoints.length ? dataPoints : [10000],
          borderColor: '#38bdf8',
          backgroundColor: 'rgba(56, 189, 248, 0.15)',
          fill: true,
          tension: 0.25
        }}]
      }},
      options: {{
        responsive: true,
        plugins: {{ legend: {{ labels: {{ color: '#f1f5f9' }} }} }},
        scales: {{
          x: {{ ticks: {{ color: '#94a3b8' }}, grid: {{ color: '#334155' }} }},
          y: {{ ticks: {{ color: '#94a3b8' }}, grid: {{ color: '#334155' }} }}
        }}
      }}
    }});
  </script>
</body>
</html>
"""

    os.makedirs("docs", exist_ok=True)
    with open("docs/index.html", "w", encoding="utf-8") as f:
        f.write(page_html)

    print("Dashboard generata con successo in docs/index.html")

if __name__ == "__main__":
    main()
