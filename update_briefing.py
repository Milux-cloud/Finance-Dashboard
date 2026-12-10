import json, os, subprocess, time
from datetime import datetime
from urllib import request

REPO_DIR = os.path.expanduser("~/finance-dashboard")
DATA_FILE = os.path.join(REPO_DIR, "data.json")
HERMES_BIN = "/home/Milux/.local/bin/hermes"

MACRO_TICKERS = [
    ("^GSPC", "S&P 500", "pts"),
    ("^IXIC", "Nasdaq 100", "pts"),
    ("^FCHI", "CAC 40", "pts"),
    ("^TNX", "US 10Y", "%"),
    ("^VIX", "VIX", "pts"),
    ("EURUSD=X", "EUR/USD", "$"),
    ("GC=F", "Or (XAU)", "$"),
]

ASSETS_CONFIG = [
    {"symbol": "SPY", "ticker": "SPY", "name": "S&P 500 ETF", "category": "ETF / Indices", "priority": True, "currency": "$"},
    {"symbol": "NVDA", "ticker": "NVDA", "name": "Nvidia", "category": "Actions US/EU", "priority": True, "currency": "$"},
    {"symbol": "IOS.DE", "ticker": "IOS.DE", "name": "IONOS Group", "category": "Actions US/EU", "priority": True, "currency": "€"},
    {"symbol": "ONON", "ticker": "ONON", "name": "On Holding AG", "category": "Actions US/EU", "priority": True, "currency": "$"},
    {"symbol": "BTC-USD", "ticker": "BTC", "name": "Bitcoin", "category": "Crypto", "priority": True, "currency": "$"},
    {"symbol": "ETH-USD", "ticker": "ETH", "name": "Ethereum", "category": "Crypto", "priority": True, "currency": "$"},
    {"symbol": "SOL-USD", "ticker": "SOL", "name": "Solana", "category": "Crypto", "priority": True, "currency": "$"},
    {"symbol": "MSFT", "ticker": "MSFT", "name": "Microsoft", "category": "Actions US/EU", "priority": False, "currency": "$"},
    {"symbol": "AAPL", "ticker": "AAPL", "name": "Apple", "category": "Actions US/EU", "priority": False, "currency": "$"},
    {"symbol": "AMD", "ticker": "AMD", "name": "AMD", "category": "Actions US/EU", "priority": False, "currency": "$"},
    {"symbol": "AVGO", "ticker": "AVGO", "name": "Broadcom", "category": "Actions US/EU", "priority": False, "currency": "$"},
    {"symbol": "ASML.AS", "ticker": "ASML.AS", "name": "ASML Holding", "category": "Actions US/EU", "priority": False, "currency": "€"},
    {"symbol": "MC.PA", "ticker": "MC.PA", "name": "LVMH", "category": "Actions US/EU", "priority": False, "currency": "€"},
    {"symbol": "XRP-USD", "ticker": "XRP", "name": "Ripple", "category": "Crypto", "priority": False, "currency": "$"},
    {"symbol": "SUI20947-USD", "ticker": "SUI", "name": "Sui Network", "category": "Crypto", "priority": False, "currency": "$"},
]

def fetch_yahoo_quote(symbol: str):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d&range=5d"
    req = request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with request.urlopen(req, timeout=12) as resp:
            payload = json.loads(resp.read().decode())
        meta = payload["chart"]["result"][0]["meta"]
        price = meta.get("regularMarketPrice")
        prev = meta.get("chartPreviousClose") or meta.get("previousClose")
        if price is None:
            return None
        pct = ((price - prev) / prev * 100.0) if prev else 0.0
        return {"price": float(price), "change_pct": float(pct)}
    except Exception:
        return None

def format_price(val: float, unit: str) -> str:
    if val >= 1000:
        s = f"{val:,.2f}".replace(",", " ")
    elif val >= 1:
        s = f"{val:.2f}"
    else:
        s = f"{val:.4f}"
    if unit == "$":
        return f"{s} $"
    if unit == "€":
        return f"{s} €"
    if unit == "%":
        return f"{val:.2f}%"
    return s

def format_pct(pct: float) -> str:
    sign = "+" if pct >= 0 else ""
    return f"{sign}{pct:.2f}%"

def collect_market_data():
    macro_live = []
    for sym, name, unit in MACRO_TICKERS:
        q = fetch_yahoo_quote(sym)
        if q:
            macro_live.append({
                "name": name,
                "value": format_price(q["price"], unit),
                "change": format_pct(q["change_pct"]),
            })
        time.sleep(0.15)

    assets_live = []
    for item in ASSETS_CONFIG:
        q = fetch_yahoo_quote(item["symbol"])
        assets_live.append({
            **item,
            "price": format_price(q["price"], item["currency"]) if q else "N/D",
            "change": format_pct(q["change_pct"]) if q else "0.00%",
        })
        time.sleep(0.15)
    return macro_live, assets_live

def build_prompt(macro_live, assets_live) -> str:
    macro_txt = "\n".join([f"- {m['name']} : {m['value']} ({m['change']})" for m in macro_live])
    assets_txt = "\n".join([
        f"- {a['ticker']} ({a['name']}) [{a['category']}] : {a['price']} ({a['change']})"
        for a in assets_live
    ])
    return f"""Tu es un analyste financier quantitatif et macro pour Milo.
RÈGLES STRICTES :
1. Rédige 100 % en FRANÇAIS (aucun mot ou phrase en anglais).
2. Réponds UNIQUEMENT avec un objet JSON valide (aucun texte autour, pas de balises markdown).
3. Utilise EXCLUSIVEMENT les données réelles ci-dessous sans modifier les prix ni les pourcentages.

DONNÉES MACRO RÉELLES DU JOUR :
{macro_txt}

ACTIFS PORTEFEUILLE & WATCHLIST RÉELS DU JOUR :
{assets_txt}

Structure JSON attendue :
{{
  "date": "Date complète en français",
  "regime": "Haussier | Neutre | Baissier",
  "summary": "Synthèse macro et marchés en 3 phrases claires et directes en français.",
  "macro_notes": {{
    "S&P 500": "4 mots max",
    "Nasdaq 100": "4 mots max",
    "CAC 40": "4 mots max",
    "US 10Y": "4 mots max",
    "VIX": "4 mots max",
    "EUR/USD": "4 mots max",
    "Or (XAU)": "4 mots max"
  }},
  "assets_analysis": {{
    "SPY": {{
      "action": "Renforcer | Conserver | Surveiller | Alléger | Prudence",
      "news": "Catalyseur récent en 1 phrase en français",
      "analysis": "Lecture technique et fondamentale concise en français",
      "levels": "Support : ... | Résistance : ..."
    }}
  }},
  "agenda": [
    {{"time": "14:30", "event": "Événement macro du jour", "expectation": "Consensus / enjeu en français"}}
  ],
  "plan": {{
    "do": "Action prioritaire en français",
    "watch": "Signal à surveiller en français",
    "avoid": "Piège à éviter en français"
  }}
}}
Remplis `assets_analysis` pour TOUS les tickers ({', '.join(a['ticker'] for a in assets_live)})."""

def call_hermes(prompt: str) -> str:
    env = os.environ.copy()
    env["HOME"] = "/home/Milux"
    clean_prompt = " ".join(prompt.split())
    res = subprocess.run(
        [HERMES_BIN, "--reasoning", "low", "-z", clean_prompt],
        capture_output=True, text=True, timeout=180, env=env, cwd=REPO_DIR,
    )
    if res.returncode != 0 or not res.stdout.strip():
        raise RuntimeError(f"Échec hermes (rc={res.returncode})\n{res.stdout}\n{res.stderr}")
    return res.stdout.strip()

def extract_json(raw: str) -> dict:
    txt = raw.strip()
    if "```" in txt:
        for part in txt.split("```"):
            p_clean = part.replace("json", "", 1).strip()
            if p_clean.startswith("{"):
                txt = p_clean
                break
    start, end = txt.find("{"), txt.rfind("}")
    if start != -1 and end != -1:
        txt = txt[start:end+1]
    return json.loads(txt)

def main():
    print("1/3 Récupération des cours en direct...")
    macro_live, assets_live = collect_market_data()
    print("2/3 Analyse qualitative via Hermes...")
    raw = call_hermes(build_prompt(macro_live, assets_live))
    ai = extract_json(raw)

    macro_notes = ai.get("macro_notes", {})
    indicators = [
        {
            "name": m["name"],
            "value": m["value"],
            "change": m["change"],
            "impact": macro_notes.get(m["name"], "Tendance du jour"),
        }
        for m in macro_live
    ]

    analyses = ai.get("assets_analysis", {})
    portfolio = []
    for a in assets_live:
        info = analyses.get(a["ticker"], {})
        portfolio.append({
            "ticker": a["ticker"],
            "name": a["name"],
            "category": a["category"],
            "priority": a["priority"],
            "price": a["price"],
            "change": a["change"],
            "action": info.get("action", "Surveiller"),
            "news": info.get("news", "Suivi de séance en cours."),
            "analysis": info.get("analysis", "Consolidation technique à surveiller."),
            "levels": info.get("levels", ""),
        })

    final_data = {
        "date": ai.get("date", datetime.now().strftime("%d/%m/%Y")),
        "updated_at": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "regime": ai.get("regime", "Neutre"),
        "summary": ai.get("summary", ""),
        "indicators": indicators,
        "portfolio": portfolio,
        "agenda": ai.get("agenda", []),
        "plan": ai.get("plan", {"do": "", "watch": "", "avoid": ""}),
    }

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(final_data, f, ensure_ascii=False, indent=2)

    print("3/3 Envoi sur GitHub...")
    subprocess.run(["git", "add", "data.json", "update_briefing.py"], cwd=REPO_DIR, check=True)
    msg = f"Briefing live {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    subprocess.run(["git", "commit", "-m", msg], cwd=REPO_DIR, check=False)
    subprocess.run(["git", "push", "origin", "main"], cwd=REPO_DIR, check=True)
    print("OK - Dashboard mis à jour avec les cours réels.")

if __name__ == "__main__":
    main()
