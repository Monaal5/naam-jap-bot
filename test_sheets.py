import traceback
from app.config import config
from google.oauth2.service_account import Credentials
import gspread

try:
    print(f"GOOGLE_SERVICE_ACCOUNT_FILE: {config.GOOGLE_SERVICE_ACCOUNT_FILE}")
    print(f"GOOGLE_SHEET_ID: {config.GOOGLE_SHEET_ID}")
    
    creds = Credentials.from_service_account_file(
        config.GOOGLE_SERVICE_ACCOUNT_FILE, 
        scopes=['https://www.googleapis.com/auth/spreadsheets','https://www.googleapis.com/auth/drive']
    )
    client = gspread.authorize(creds)
    sheet = client.open_by_key(config.GOOGLE_SHEET_ID).sheet1
    print("OK: Connected successfully.")
except Exception as e:
    print("FAILED")
    traceback.print_exc()
