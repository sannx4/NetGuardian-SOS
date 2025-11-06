import os
import requests
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

def send_telegram_alert(message: str):
    """Send plain text alert to Telegram chat."""
    if not BOT_TOKEN or not CHAT_ID:
        print("[telegram_notify] ⚠️ Missing BOT_TOKEN or CHAT_ID")
        return
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": message,
        "parse_mode": "Markdown"
    }
    try:
        r = requests.post(url, json=payload, timeout=5)
        if r.ok:
            print(f"[telegram_notify] ✅ Sent Telegram alert")
        else:
            print(f"[telegram_notify] ⚠️ Telegram failed: {r.text}")
    except Exception as e:
        print(f"[telegram_notify] ❌ Error sending Telegram alert: {e}")
