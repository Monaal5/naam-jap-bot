import os
import requests
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("WHATSAPP_TOKEN")
PHONE_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")

url = f"https://graph.facebook.com/v17.0/{PHONE_ID}/messages"
headers = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}

numbers = ["919805926090", "917807696132", "19513869108"]

MESSAGE = (
    "🙏 *Jai Shree Ram! Namaste!*\n\n"
    "Welcome to *Naam Jap* — your divine companion on WhatsApp for spiritual guidance, "
    "daily motivation, and meaningful conversations.\n\n"
    "━━━━━━━━━━━━━━━━━━━━━\n"
    "✨ *What I can do for you:*\n"
    "• 🕉️  Share mantras & spiritual wisdom\n"
    "• 💬  Answer your questions (anything!)\n"
    "• 🌸  Offer daily motivation & positivity\n"
    "• 📖  Discuss scriptures & their meaning\n"
    "• 🤝  Just chat — I'm always here!\n"
    "━━━━━━━━━━━━━━━━━━━━━\n\n"
    "Simply type *hello* or any question and I'll respond with love. 💛\n\n"
    "_Type /reset anytime to start a fresh conversation._\n\n"
    "🙏 *Hare Krishna! Hare Ram!*"
)

print("Sending Naam Jap welcome messages...")
for TO in numbers:
    data = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": TO,
        "type": "text",
        "text": {
            "preview_url": False,
            "body": MESSAGE
        }
    }

    response = requests.post(url, headers=headers, json=data)
    print(f"Sent to {TO} -> Status Code: {response.status_code}")
    if response.status_code != 200:
        print(f"Error details: {response.text}")

print("Done!")

