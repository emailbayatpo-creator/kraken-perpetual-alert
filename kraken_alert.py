
import json
import os
import urllib.request

KRAKEN_URL = "https://futures.kraken.com/derivatives/api/v3/tickers"
TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
STATE_FILE = "alert_state.json"


def send_telegram(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    data = json.dumps({
        "chat_id": CHAT_ID,
        "text": message
    }).encode("utf-8")
    request = urllib.request.Request(
        url, data=data,
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        response.read()


def load_state():
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def main():
    request = urllib.request.Request(
        KRAKEN_URL, headers={"Accept": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.load(response)

    if data.get("result") != "success":
        raise RuntimeError("Réponse Kraken invalide")

    state = load_state()
    new_state = {}
    count = 0

    for ticker in data.get("tickers", []):
        if ticker.get("tag") != "perpetual":
            continue

        symbol = ticker.get("symbol", "")
        change = ticker.get("change24h")

        if not symbol or change is None:
            continue

        count += 1
        change = float(change)

        direction = "up" if change >= 50 else (
            "down" if change <= -50 else None
        )

        if direction:
            new_state[symbol] = direction

            if state.get(symbol) != direction:
                pair = ticker.get("pair", symbol).replace(":", "/")
                sign = "+" if change > 0 else ""
                emoji = "🚀" if direction == "up" else "🔻"
                send_telegram(
                    f"{emoji} ALERTE KRAKEN PERPETUAL\n"
                    f"{pair}\nVariation sur 24 h : {sign}{change:.2f} %"
                )

    with open(STATE_FILE, "w", encoding="utf-8") as file:
        json.dump(new_state, file, indent=2)

    print(f"Surveillance terminée : {count} contrats Perpetual.")


if __name__ == "__main__":
    send_telegram("✅ TEST KRAKEN : les alertes Telegram fonctionnent !")
    main()
