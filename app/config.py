"""
Naam Jap — Configuration Module
Loads and validates environment variables from .env file.
"""

import os
import sys
from dotenv import load_dotenv

# Load .env file from the project root
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))


class Config:
    """Central configuration loaded from environment variables."""

    # --- Google Gemini ---
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")

    # --- Meta WhatsApp Cloud API ---
    WHATSAPP_TOKEN: str = os.getenv("WHATSAPP_TOKEN", "")
    WHATSAPP_PHONE_NUMBER_ID: str = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")

    # --- Webhook ---
    WEBHOOK_VERIFY_TOKEN: str = os.getenv("WEBHOOK_VERIFY_TOKEN", "naam_jap_verify_token")

    # --- Gemini Model ---
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    # --- Google Sheets Integration ---
    GOOGLE_SHEET_ID: str = os.getenv("GOOGLE_SHEET_ID", "")
    GOOGLE_SERVICE_ACCOUNT_FILE: str = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE", "credentials.json")

    @classmethod
    def validate(cls) -> list[str]:
        """
        Check which required variables are missing.
        Returns a list of warning messages (empty = all good).
        """
        warnings = []

        if not cls.GEMINI_API_KEY:
            warnings.append(
                "⚠️  GEMINI_API_KEY is not set. "
                "The chatbot will not be able to generate AI responses.\n"
                "   → Get your key at: https://aistudio.google.com/apikey"
            )

        if not cls.WHATSAPP_TOKEN:
            warnings.append(
                "ℹ️  WHATSAPP_TOKEN is not set. "
                "WhatsApp messaging is disabled (local testing still works)."
            )

        if not cls.WHATSAPP_PHONE_NUMBER_ID:
            warnings.append(
                "ℹ️  WHATSAPP_PHONE_NUMBER_ID is not set. "
                "WhatsApp messaging is disabled (local testing still works)."
            )

        return warnings

    @classmethod
    def print_status(cls):
        """Print configuration status on startup."""
        print("\n" + "=" * 50)
        print("  🙏 Naam Jap — WhatsApp Chatbot")
        print("=" * 50)

        warnings = cls.validate()
        if warnings:
            print()
            for w in warnings:
                print(f"  {w}")
        else:
            print("  ✅ All configuration looks good!")

        print()
        print(f"  Gemini Model : {cls.GEMINI_MODEL}")
        print(f"  Gemini API   : {'✅ Configured' if cls.GEMINI_API_KEY else '❌ Missing'}")
        print(f"  WhatsApp API : {'✅ Configured' if cls.WHATSAPP_TOKEN else '⏳ Not yet'}")
        print("=" * 50 + "\n")


# Run validation on import
config = Config()
