import os
import requests
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("WHATSAPP_TOKEN")
PHONE_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")

url = f"https://graph.facebook.com/v21.0/{PHONE_ID}/messages"
headers = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}

numbers = ["919805926090", "917807696132", "19513869108"]

MESSAGE_01 = (
    "Sat Sri Akal Sadh Sangat Ji\n"
    "Welcome to Naam Jap recorder.\n"
    "Jaap:\n"
    "ੴ ਸਤਿ ਨਾਮੁ ਕਰਤਾ ਪੁਰਖੁ ਨਿਰਭਉ ਨਿਰਵੈਰੁ ਅਕਾਲ ਮੂਰਤਿ ਅਜੂਨੀ ਸੈਭੰ ਗੁਰ ਪ੍ਰਸਾਦਿ ॥\n"
    "ਜਪੁ ॥\n"
    "ਆਦਿ ਸਚੁ ਜੁਗਾਦਿ ਸਚੁ ॥ ਹੈ ਭੀ ਸਚੁ ਨਾਨਕ ਹੋਸੀ ਭੀ ਸਚੁ ॥\n"
    "Ik Oangkar Sat Nam Karta Purakh Nirbhau Nirvair Akaal Moorat Ajooni Saibhang Gur Prasad ||\n"
    "Jap||\n"
    "Aad Sach Jugaad SachHai Bhee Sach Nanak Hosee Bhee Sach||"
)

MESSAGE_02_TEXT = (
    "Would you like to report\n"
    "• 1. Maala\n"
    "• 2. Counts"
)

MESSAGE_02_BUTTONS = [
    {"type": "reply", "reply": {"id": "btn_maala", "title": "Maala"}},
    {"type": "reply", "reply": {"id": "btn_counts", "title": "Counts"}}
]

print("Sending updated Naam Jap welcome messages...")
for TO in numbers:
    # 1. Send Message 01
    payload_01 = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": TO,
        "type": "text",
        "text": {
            "preview_url": False,
            "body": MESSAGE_01
        }
    }
    res1 = requests.post(url, headers=headers, json=payload_01)
    print(f"Msg 01 to {TO} -> Status Code: {res1.status_code}")

    # 2. Send Message 02 with Interactive Buttons
    payload_02 = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": TO,
        "type": "interactive",
        "interactive": {
            "type": "button",
            "body": {
                "text": MESSAGE_02_TEXT
            },
            "action": {
                "buttons": MESSAGE_02_BUTTONS
            }
        }
    }
    res2 = requests.post(url, headers=headers, json=payload_02)
    print(f"Msg 02 (Buttons) to {TO} -> Status Code: {res2.status_code}")

print("Done!")
