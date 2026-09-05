import os
from dotenv import load_dotenv
load_dotenv()

import sys
import io

# Fix Windows emoji encoding issues
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

from app.whatsapp_client import send_message
from app.config import config

sheet_link = f"https://docs.google.com/spreadsheets/d/{config.GOOGLE_SHEET_ID}"
response = send_message("19513869108", f"🙏 Haribol! Here is the permanent link to the Naam Jap tracker sheet:\n{sheet_link}")

if response:
    print("✅ Message sent successfully to the admin number!")
else:
    print("❌ Failed to send message.")
