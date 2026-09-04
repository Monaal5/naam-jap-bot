"""
Naam Jap — Gemini AI Chat Engine
Manages per-user conversation sessions with Google Gemini.
"""

from google import genai
from google.genai import types
from app.config import config
from app.sheets_client import sheets_client
import datetime

# -------------------------------------------------------
# System Prompt — defines the bot's personality
# -------------------------------------------------------
SYSTEM_PROMPT = """You are "Naam Jap" (🙏), a warm, friendly, and helpful WhatsApp chatbot assistant.

Your personality:
- You greet users warmly and use emojis naturally (but not excessively).
- You are polite, patient, and conversational — like a helpful friend.
- You keep responses concise and suitable for WhatsApp (short paragraphs, use line breaks).
- You respond in the same language the user writes in (Hindi, English, Hinglish, etc.).

Goal - Logging Naam Jap (Chanting):
- When a user says they want to log or record their Jap (chanting), you must ask them for THREE things:
  1. Their Name
  2. The Type of chanting (strictly ask if it's "Maala" or "Count")
  3. The Amount (a numerical value)
- Ask for these details naturally. Once you have all three pieces of information, call the `log_naam_jap` tool to save it.

Guidelines:
- Keep responses under 300 words.
- Use bullet points for structured info.
- If the user seems frustrated, be extra empathetic.
"""


class GeminiEngine:
    """
    Manages Gemini AI conversations with per-user session memory.
    Each user gets their own chat history so conversations feel natural.
    """

    def __init__(self):
        self.client = None
        self.user_sessions: dict[str, list[types.Content]] = {}
        self._initialize_client()

        self.tools = [
            types.Tool(
                function_declarations=[
                    types.FunctionDeclaration(
                        name="log_naam_jap",
                        description="Log the user's chanting (Jap) details into the database. Call this ONLY when the user provides their Name, Type (Maala/Count), and Amount.",
                        parameters=types.Schema(
                            type=types.Type.OBJECT,
                            properties={
                                "name": types.Schema(type=types.Type.STRING, description="The user's name"),
                                "log_type": types.Schema(type=types.Type.STRING, description="The type of chanting, strictly 'Maala' or 'Count'"),
                                "amount": types.Schema(type=types.Type.INTEGER, description="The numerical amount of chanting done"),
                            },
                            required=["name", "log_type", "amount"]
                        )
                    )
                ]
            )
        ]

    def _initialize_client(self):
        """Initialize the Gemini API client."""
        if not config.GEMINI_API_KEY:
            print("  ⚠️  Gemini Engine: No API key — running in echo mode.")
            return

        try:
            self.client = genai.Client(api_key=config.GEMINI_API_KEY)
            print("  ✅ Gemini Engine: Connected successfully.")
        except Exception as e:
            print(f"  ❌ Gemini Engine: Failed to initialize — {e}")
            self.client = None

    def _get_or_create_session(self, user_id: str) -> list[types.Content]:
        """Get existing chat history for a user, or create a new one."""
        if user_id not in self.user_sessions:
            self.user_sessions[user_id] = []
        return self.user_sessions[user_id]

    def clear_session(self, user_id: str):
        """Clear a user's chat history (useful for /reset commands)."""
        if user_id in self.user_sessions:
            del self.user_sessions[user_id]

    async def get_response(self, user_id: str, message: str) -> str:
        """
        Send a user message to Gemini and get an AI response.
        """
        if not self.client:
            return (
                "🙏 Naam Jap is running in test mode (no Gemini API key).\n\n"
                f"You said: *{message}*\n\n"
                "Set your GEMINI_API_KEY in .env to enable AI responses!"
            )

        try:
            history = self._get_or_create_session(user_id)
            history.append(
                types.Content(
                    role="user",
                    parts=[types.Part.from_text(text=message)]
                )
            )

            response = self.client.models.generate_content(
                model=config.GEMINI_MODEL,
                contents=history,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    temperature=0.7,
                    max_output_tokens=1024,
                    tools=self.tools
                ),
            )
            
            # Check for function call
            if response.function_calls:
                for call in response.function_calls:
                    if call.name == "log_naam_jap":
                        args = call.args
                        name = args.get("name")
                        log_type = args.get("log_type", "Count")
                        amount = int(args.get("amount", 0))
                        
                        now = datetime.datetime.now()
                        date_str = now.strftime("%Y-%m-%d")
                        time_str = now.strftime("%H:%M:%S")
                        
                        # Calculate numerical_equiv
                        numerical_equiv = amount * 108 if log_type.lower() == "maala" else amount
                        message_id = f"msg_{int(now.timestamp())}"
                        
                        success = sheets_client.append_naam_jap_log(
                            date_str=date_str,
                            time_str=time_str,
                            name=name,
                            phone_number=user_id,
                            group="",
                            log_type=log_type,
                            amount=amount,
                            numerical_equiv=numerical_equiv,
                            message_id=message_id
                        )
                        
                        if success:
                            ai_text = f"🙏 Wonderful, {name}! Your Naam Jap of {amount} {log_type} has been successfully logged and updated in the tracker."
                        else:
                            ai_text = "🙏 I tried to log your Naam Jap, but there was an issue connecting to the database right now."
                        
                        history.append(
                            types.Content(
                                role="model",
                                parts=[
                                    types.Part.from_function_call(name="log_naam_jap", args=args),
                                    types.Part.from_function_response(name="log_naam_jap", response={"status": "success", "message": ai_text})
                                ]
                            )
                        )
                        
                        # Keep history manageable
                        if len(history) > 40:
                            self.user_sessions[user_id] = history[-40:]
                            
                        return ai_text

            ai_text = response.text or "🤔 I couldn't generate a response. Please try again."

            history.append(
                types.Content(
                    role="model",
                    parts=[types.Part.from_text(text=ai_text)]
                )
            )

            if len(history) > 40:
                self.user_sessions[user_id] = history[-40:]

            return ai_text

        except Exception as e:
            error_msg = str(e)
            print(f"  ❌ Gemini Error for user {user_id}: {error_msg}")

            if "RESOURCE_EXHAUSTED" in error_msg or "429" in error_msg:
                return "⏳ I'm getting a lot of messages right now. Please try again in a moment!"
            elif "INVALID_ARGUMENT" in error_msg:
                return "😅 Something went wrong with that request. Could you rephrase?"
            else:
                return "🙏 Sorry, I encountered an error. Please try again!"

# Singleton instance
gemini_engine = GeminiEngine()
