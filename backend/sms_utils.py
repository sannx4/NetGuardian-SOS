import os
import requests

def send_sms_fast2sms(phone, message):
    api_key = os.getenv("FAST2SMS_KEY")
    if not api_key:
        return {"ok": False, "error": "FAST2SMS_KEY not set"}

    url = "https://www.fast2sms.com/dev/bulkV2"
    payload = {
        "authorization": api_key,
        "route": "dlt",             # ✅ Correct route for your account
        "sender_id": "TXTIND",      # keep this or your approved sender ID
        "message": message,
        "language": "english",
        "numbers": phone,
        "flash": "0"
    }

    headers = {
        "cache-control": "no-cache",
        "content-type": "application/x-www-form-urlencoded"
    }

    try:
        r = requests.post(url, data=payload, headers=headers, timeout=10)
        return {
            "ok": r.status_code == 200,
            "status_code": r.status_code,
            "response": r.text
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}