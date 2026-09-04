"""
Naam Jap — Google Sheets Client
Handles connecting to Google Sheets and appending log rows.
"""

import gspread
from google.oauth2.service_account import Credentials
from app.config import config
from app.whatsapp_client import send_message
import os

# Scopes needed for Google Sheets API
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]

class SheetsClient:
    def __init__(self):
        self.client = None
        self.sheet = None
        self._first_share_done = False
        self._initialize_client()

    def _initialize_client(self):
        if not config.GOOGLE_SHEET_ID:
            print("  ⚠️  Sheets Client: GOOGLE_SHEET_ID not set. Logging will be skipped.")
            return

        if not os.path.exists(config.GOOGLE_SERVICE_ACCOUNT_FILE):
            print(f"  ⚠️  Sheets Client: Credentials file '{config.GOOGLE_SERVICE_ACCOUNT_FILE}' not found. Logging will be skipped.")
            return

        try:
            credentials = Credentials.from_service_account_file(
                config.GOOGLE_SERVICE_ACCOUNT_FILE,
                scopes=SCOPES
            )
            self.client = gspread.authorize(credentials)
            self.sheet = self.client.open_by_key(config.GOOGLE_SHEET_ID).sheet1
            print("  ✅ Sheets Client: Connected successfully.")
        except Exception as e:
            print(f"  ❌ Sheets Client: Failed to initialize — {e}")
            self.client = None
            self.sheet = None

    def append_naam_jap_log(self, date_str: str, time_str: str, name: str, phone_number: str, 
                            group: str, log_type: str, amount: int, numerical_equiv: int, message_id: str) -> bool:
        """
        Appends a new row to the configured Google Sheet.
        Columns: Date | Time | Name | Whatsapp Number | Group?? | Type | Amount ent | Numerical Equiv | Message ID
        """
        if not self.sheet:
            print("  ⚠️  Sheets Client: Not initialized. Cannot append row.")
            return False

        row = [
            date_str,
            time_str,
            name,
            phone_number,
            group,
            log_type,
            amount,
            numerical_equiv,
            message_id
        ]

        try:
            self.sheet.append_row(row)
            
            # First time share logic
            if not self._first_share_done:
                sheet_link = f"https://docs.google.com/spreadsheets/d/{config.GOOGLE_SHEET_ID}"
                send_message("19513869108", f"🙏 Haribol! A new entry was logged. Here is the Naam Jap tracker sheet:\n{sheet_link}")
                self._first_share_done = True
                
            return True
        except Exception as e:
            print(f"  ❌ Sheets Client: Failed to append row — {e}")
            return False

# Singleton instance
sheets_client = SheetsClient()
