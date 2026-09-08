"""
Naam Jap — FastAPI Main Server
Handles WhatsApp webhook verification and incoming messages.
Also provides a local /chat endpoint for testing without WhatsApp.
"""

from fastapi import FastAPI, Request, Query, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse, PlainTextResponse, JSONResponse
from pydantic import BaseModel
import asyncio
import re
import datetime

from app.config import config
from app.gemini_engine import gemini_engine
from app.whatsapp_client import send_message, send_interactive_buttons, mark_as_read
from app.sheets_client import sheets_client

# Keep track of processed message IDs to prevent duplicate processing from Meta retries
processed_message_ids = set()

# User conversation session states
# Structure: { phone_or_id: {"log_type": "Maala"|"Counts", "awaiting_count": bool, "user_name": str} }
user_states = {}

# -------------------------------------------------------
# Message Templates from Specifications
# -------------------------------------------------------

MESSAGE_01_TEXT = (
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
    {"id": "btn_maala", "title": "Maala"},
    {"id": "btn_counts", "title": "Counts"}
]

MESSAGE_03_TEXT = (
    "• Thank you. Your Jaap has been recorded.\n\n"
    "• If you (the jap member) made a mistake, please choose an option below:"
)

MESSAGE_03_BUTTONS = [
    {"id": "btn_undo", "title": "Undo Last Entry"},
    {"id": "btn_reenter", "title": "Re-enter Jaap"},
    {"id": "btn_new_jaap", "title": "Report New Jaap"}
]


# -------------------------------------------------------
# App Initialization
# -------------------------------------------------------
app = FastAPI(
    title="Naam Jap 🙏",
    description="WhatsApp Chatbot powered by Google Gemini AI & Sheets",
    version="1.1.0",
)


@app.on_event("startup")
async def startup():
    """Print configuration status when the server starts."""
    config.print_status()
    print("  🚀 Server is running! Open http://localhost:8000 in your browser.\n")


# -------------------------------------------------------
# Home Page — Interactive Web Chat Tester
# -------------------------------------------------------
@app.get("/", response_class=HTMLResponse)
async def home():
    """Landing page with bot info and built-in interactive chat tester."""
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Naam Jap 🙏 — WhatsApp Chatbot</title>
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            
            body {
                font-family: 'Inter', sans-serif;
                background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
                min-height: 100vh;
                color: #e0e0e0;
                display: flex;
                flex-direction: column;
                align-items: center;
            }
            
            .header {
                text-align: center;
                padding: 30px 20px 15px;
                animation: fadeInDown 0.6s ease;
            }
            
            .header h1 {
                font-size: 2.3rem;
                font-weight: 700;
                background: linear-gradient(135deg, #25D366, #128C7E, #075E54);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
                background-clip: text;
                margin-bottom: 6px;
            }
            
            .header p {
                color: #a0a0b0;
                font-size: 0.95rem;
                font-weight: 300;
            }
            
            .status-bar {
                display: flex;
                gap: 12px;
                justify-content: center;
                margin: 15px 0;
                flex-wrap: wrap;
            }
            
            .status-pill {
                display: flex;
                align-items: center;
                gap: 6px;
                padding: 6px 14px;
                border-radius: 20px;
                background: rgba(255,255,255,0.06);
                border: 1px solid rgba(255,255,255,0.1);
                font-size: 0.8rem;
                backdrop-filter: blur(10px);
            }
            
            .dot { width: 8px; height: 8px; border-radius: 50%; }
            .dot.green { background: #25D366; box-shadow: 0 0 8px #25D36680; }
            .dot.yellow { background: #FFC107; box-shadow: 0 0 8px #FFC10780; }
            .dot.red { background: #FF5252; box-shadow: 0 0 8px #FF525280; }
            
            /* Chat Container */
            .chat-container {
                width: 100%;
                max-width: 480px;
                margin: 10px 20px 30px;
                background: rgba(255,255,255,0.04);
                border-radius: 20px;
                border: 1px solid rgba(255,255,255,0.08);
                backdrop-filter: blur(20px);
                overflow: hidden;
                display: flex;
                flex-direction: column;
                height: 540px;
                box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            }
            
            .chat-header {
                padding: 14px 20px;
                background: rgba(37, 211, 102, 0.1);
                border-bottom: 1px solid rgba(255,255,255,0.06);
                display: flex;
                align-items: center;
                gap: 12px;
            }
            
            .chat-avatar {
                width: 40px; height: 40px;
                border-radius: 50%;
                background: linear-gradient(135deg, #25D366, #128C7E);
                display: flex;
                align-items: center;
                justify-content: center;
                font-size: 1.2rem;
            }
            
            .chat-title { font-weight: 600; font-size: 0.95rem; }
            .chat-subtitle { font-size: 0.75rem; color: #25D366; }
            
            .messages {
                flex: 1;
                overflow-y: auto;
                padding: 16px;
                display: flex;
                flex-direction: column;
                gap: 12px;
                scrollbar-width: thin;
                scrollbar-color: rgba(255,255,255,0.1) transparent;
            }
            
            .message {
                max-width: 85%;
                padding: 10px 14px;
                border-radius: 16px;
                font-size: 0.88rem;
                line-height: 1.5;
                animation: msgPop 0.3s ease;
                white-space: pre-wrap;
            }
            
            .message.bot {
                align-self: flex-start;
                background: rgba(255,255,255,0.08);
                border-bottom-left-radius: 4px;
            }
            
            .message.user {
                align-self: flex-end;
                background: linear-gradient(135deg, #25D366, #128C7E);
                color: white;
                border-bottom-right-radius: 4px;
            }
            
            .button-row {
                display: flex;
                gap: 8px;
                margin-top: 10px;
                flex-wrap: wrap;
            }

            .opt-btn {
                background: #48bb78;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 20px;
                font-size: 0.85rem;
                font-weight: 600;
                cursor: pointer;
                transition: all 0.2s ease;
                box-shadow: 0 4px 10px rgba(72, 187, 120, 0.25);
            }

            .opt-btn:hover {
                background: #38a169;
                transform: translateY(-2px);
                box-shadow: 0 6px 14px rgba(72, 187, 120, 0.35);
            }
            
            .chat-input-area {
                padding: 12px 16px;
                border-top: 1px solid rgba(255,255,255,0.06);
                display: flex;
                gap: 10px;
            }
            
            .chat-input-area input {
                flex: 1;
                padding: 10px 16px;
                border-radius: 24px;
                border: 1px solid rgba(255,255,255,0.1);
                background: rgba(255,255,255,0.06);
                color: #e0e0e0;
                font-family: 'Inter', sans-serif;
                font-size: 0.9rem;
                outline: none;
            }
            
            .chat-input-area input:focus { border-color: #25D366; }
            
            .send-btn {
                width: 42px; height: 42px;
                border-radius: 50%;
                border: none;
                background: linear-gradient(135deg, #25D366, #128C7E);
                color: white;
                font-size: 1.1rem;
                cursor: pointer;
                display: flex;
                align-items: center;
                justify-content: center;
            }
            
            @keyframes msgPop {
                from { opacity: 0; transform: scale(0.95); }
                to { opacity: 1; transform: scale(1); }
            }
        </style>
    </head>
    <body>
        <div class="header">
            <h1>🙏 Naam Jap</h1>
            <p>WhatsApp Interactive Chatbot</p>
        </div>
        
        <div class="status-bar">
            <div class="status-pill"><span class="dot green"></span> Server Online</div>
            <div class="status-pill" id="gemini-status"><span class="dot yellow"></span> Checking...</div>
            <div class="status-pill" id="whatsapp-status"><span class="dot yellow"></span> WhatsApp</div>
        </div>
        
        <div class="chat-container">
            <div class="chat-header">
                <div class="chat-avatar">🙏</div>
                <div>
                    <div class="chat-title">Naam Jap Bot</div>
                    <div class="chat-subtitle">● Online — Clickable Options Supported</div>
                </div>
            </div>
            
            <div class="messages" id="messages"></div>
            
            <div class="chat-input-area">
                <input type="text" id="chatInput" placeholder="Type a message or click an option..." autocomplete="off" />
                <button class="send-btn" id="sendBtn" title="Send">➤</button>
            </div>
        </div>
        
        <script>
            const messagesEl = document.getElementById('messages');
            const input = document.getElementById('chatInput');
            const sendBtn = document.getElementById('sendBtn');
            
            fetch('/health').then(r => r.json()).then(data => {
                document.getElementById('gemini-status').innerHTML = data.gemini === 'connected' ? 
                    '<span class="dot green"></span> Gemini Ready' : '<span class="dot yellow"></span> Gemini Standby';
                document.getElementById('whatsapp-status').innerHTML = data.whatsapp === 'configured' ? 
                    '<span class="dot green"></span> WhatsApp Ready' : '<span class="dot yellow"></span> Local Mode';
            });
            
            function addMessage(text, type, buttons) {
                const div = document.createElement('div');
                div.className = 'message ' + type;
                div.textContent = text;
                
                if (buttons && buttons.length > 0) {
                    const btnRow = document.createElement('div');
                    btnRow.className = 'button-row';
                    buttons.forEach(btn => {
                        const b = document.createElement('button');
                        b.className = 'opt-btn';
                        b.textContent = btn.title;
                        b.onclick = () => handleSend(btn.id, btn.title);
                        btnRow.appendChild(b);
                    });
                    div.appendChild(btnRow);
                }
                
                messagesEl.appendChild(div);
                messagesEl.scrollTop = messagesEl.scrollHeight;
            }
            
            async function handleSend(payloadText, displayText) {
                const sendVal = payloadText || input.value.trim();
                const showVal = displayText || sendVal;
                if (!sendVal) return;
                
                addMessage(showVal, 'user');
                input.value = '';
                
                try {
                    const res = await fetch('/chat', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ message: sendVal, user_id: 'local_tester' })
                    });
                    const data = await res.json();
                    
                    if (data.reply_01) {
                        addMessage(data.reply_01, 'bot');
                    }
                    addMessage(data.reply, 'bot', data.buttons);
                } catch (err) {
                    addMessage('❌ Error connecting to server', 'bot');
                }
            }
            
            sendBtn.onclick = () => handleSend();
            input.onkeydown = (e) => { if (e.key === 'Enter') handleSend(); };
            
            // Auto start session on load
            handleSend('hi', 'hi');
        </script>
    </body>
    </html>
    """


# -------------------------------------------------------
# Health Check
# -------------------------------------------------------
@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "running",
        "bot": "Naam Jap 🙏",
        "gemini": "connected" if gemini_engine.client else "not_configured",
        "whatsapp": "configured" if config.WHATSAPP_TOKEN else "not_configured",
    }


# -------------------------------------------------------
# Core Bot Dialogue & Logic Engine
# -------------------------------------------------------
def process_user_logic(user_id: str, message: str) -> dict:
    """
    Process incoming user text or button payload.
    Returns dict:
      {
        "reply": str,
        "reply_01": str (optional extra preceding message),
        "buttons": list[dict] (optional interactive buttons)
      }
    """
    msg_lower = message.strip().lower()
    state = user_states.get(user_id, {})

    # 1. Check for Initial Greetings / Reset / Start
    GREETINGS = [
        "hi", "hello", "hey", "namaste", "namaskar", "sat sri akal",
        "start", "/start", "/reset", "satsriakal", "sadh sangat ji"
    ]
    if msg_lower in GREETINGS or not state:
        user_states[user_id] = {"awaiting_count": False}
        return {
            "reply_01": MESSAGE_01_TEXT,
            "reply": MESSAGE_02_TEXT,
            "buttons": MESSAGE_02_BUTTONS
        }

    # 2. Check for Button 02 Selections: Maala vs Counts
    if msg_lower in ["btn_maala", "maala", "1", "1. maala"]:
        user_states[user_id] = {"log_type": "Maala", "awaiting_count": True}
        return {
            "reply": "📿 You selected *Maala*.\n\nPlease enter your name and the number of Maalas completed (e.g., '16' or 'Gurpreet 16'):",
            "buttons": []
        }

    if msg_lower in ["btn_counts", "counts", "count", "2", "2. counts"]:
        user_states[user_id] = {"log_type": "Counts", "awaiting_count": True}
        return {
            "reply": "🔢 You selected *Counts*.\n\nPlease enter your name and the count completed (e.g., '108' or 'Gurpreet 108'):",
            "buttons": []
        }

    # 3. Check for Button 03 Mistake Handling: Undo, Re-enter, New Jap
    if msg_lower in ["btn_undo", "undo", "undo last entry", "delete"]:
        success, info = sheets_client.delete_last_user_log(user_id)
        user_states[user_id] = {"awaiting_count": False}
        if success:
            return {
                "reply": f"🗑️ Your last recorded Jaap entry ({info}) has been undone.\n\n{MESSAGE_02_TEXT}",
                "buttons": MESSAGE_02_BUTTONS
            }
        else:
            return {
                "reply": f"⚠️ {info}\n\n{MESSAGE_02_TEXT}",
                "buttons": MESSAGE_02_BUTTONS
            }

    if msg_lower in ["btn_reenter", "re-enter jaap", "reenter", "edit"]:
        sheets_client.delete_last_user_log(user_id)
        user_states[user_id] = {"awaiting_count": False}
        return {
            "reply": f"✏️ Previous entry cleared. Let's record your Jaap again.\n\n{MESSAGE_02_TEXT}",
            "buttons": MESSAGE_02_BUTTONS
        }

    if msg_lower in ["btn_new_jaap", "report new jaap", "new jaap"]:
        user_states[user_id] = {"awaiting_count": False}
        return {
            "reply": MESSAGE_02_TEXT,
            "buttons": MESSAGE_02_BUTTONS
        }

    # 4. Check if user is entering Count / Amount
    if state.get("awaiting_count"):
        # Search for numbers in user input
        digits = re.findall(r'\d+', message)
        if digits:
            amount = int(digits[0])
            log_type = state.get("log_type", "Counts")

            # Extract user name if provided along with number
            words = [w for w in message.split() if not w.isdigit()]
            name = " ".join(words).strip() if words else "Sadh Sangat Ji"

            now = datetime.datetime.now()
            date_str = now.strftime("%Y-%m-%d")
            time_str = now.strftime("%H:%M:%S")
            numerical_equiv = amount * 108 if log_type.lower() == "maala" else amount
            message_id = f"msg_{int(now.timestamp())}"

            # Append to Google Sheets
            sheets_client.append_naam_jap_log(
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

            # Clear awaiting count state
            user_states[user_id] = {"awaiting_count": False, "last_amount": amount, "last_type": log_type}

            return {
                "reply": MESSAGE_03_TEXT,
                "buttons": MESSAGE_03_BUTTONS
            }
        else:
            return {
                "reply": f"🙏 Please enter a valid number for your {state.get('log_type', 'Jap')} (e.g. '16' or '108'):",
                "buttons": []
            }

    # 5. Default Fallback / Gemini AI for General Questions
    if gemini_engine.client:
        ai_response = asyncio.run(gemini_engine.get_response(user_id, message)) if not asyncio.iscoroutinefunction(gemini_engine.get_response) else None
        # Note: calling sync/async correctly depending on context
        return {
            "reply": f"{ai_response}\n\n{MESSAGE_02_TEXT}",
            "buttons": MESSAGE_02_BUTTONS
        }

    # Default fallback when Gemini is disabled
    return {
        "reply": MESSAGE_02_TEXT,
        "buttons": MESSAGE_02_BUTTONS
    }


# -------------------------------------------------------
# Local Chat Endpoint (for testing without WhatsApp)
# -------------------------------------------------------
class ChatRequest(BaseModel):
    message: str
    user_id: str = "local_user"


@app.post("/chat")
async def local_chat(req: ChatRequest):
    """Direct chat endpoint for local web testing."""
    result = process_user_logic(req.user_id, req.message)
    if "ai_reply" not in result and gemini_engine.client and req.message.strip().lower() not in ["hi", "hello", "start", "/start", "btn_maala", "btn_counts", "btn_undo", "btn_reenter", "btn_new_jaap", "maala", "counts", "1", "2"] and not user_states.get(req.user_id, {}).get("awaiting_count"):
        ai_text = await gemini_engine.get_response(req.user_id, req.message)
        result["reply"] = ai_text + f"\n\n{MESSAGE_02_TEXT}"
        result["buttons"] = MESSAGE_02_BUTTONS
    return result


# -------------------------------------------------------
# WhatsApp Webhook — Verification (GET)
# -------------------------------------------------------
@app.get("/webhook")
async def verify_webhook(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_challenge: str = Query(None, alias="hub.challenge"),
    hub_verify_token: str = Query(None, alias="hub.verify_token"),
):
    """Meta GET verification request."""
    if hub_mode == "subscribe" and hub_verify_token == config.WEBHOOK_VERIFY_TOKEN:
        print("  ✅ Webhook verified successfully!")
        return PlainTextResponse(content=hub_challenge)

    print("  ❌ Webhook verification failed — token mismatch")
    raise HTTPException(status_code=403, detail="Verification failed")


async def process_whatsapp_message(sender_phone: str, message_id: str, user_message: str):
    """
    Background task to process WhatsApp message/button click
    and send responses using Meta Cloud API.
    """
    try:
        mark_as_read(message_id)
        res = process_user_logic(sender_phone, user_message)

        # Handle general non-flow messages with Gemini if not handled
        if user_message.strip().lower() not in ["hi", "hello", "start", "/start", "btn_maala", "btn_counts", "btn_undo", "btn_reenter", "btn_new_jaap", "maala", "counts", "1", "2"] and not user_states.get(sender_phone, {}).get("awaiting_count"):
            if gemini_engine.client:
                ai_text = await gemini_engine.get_response(sender_phone, user_message)
                send_message(sender_phone, ai_text)
                send_interactive_buttons(sender_phone, MESSAGE_02_TEXT, MESSAGE_02_BUTTONS)
                return

        # If MESSAGE 01 is present (e.g. first greeting)
        if "reply_01" in res:
            send_message(sender_phone, res["reply_01"])

        # Send main reply with interactive buttons if available
        if res.get("buttons"):
            send_interactive_buttons(sender_phone, res["reply"], res["buttons"])
        else:
            send_message(sender_phone, res["reply"])

    except Exception as e:
        print(f"  ❌ Error processing WhatsApp message: {e}")
        send_message(sender_phone, "🙏 Sorry, I encountered an issue. Please try sending your message again!")


# -------------------------------------------------------
# WhatsApp Webhook — Incoming Messages (POST)
# -------------------------------------------------------
@app.post("/webhook")
async def handle_webhook(request: Request, background_tasks: BackgroundTasks):
    """Receives incoming WhatsApp text and interactive button payload from Meta."""
    try:
        body = await request.json()
    except Exception:
        return JSONResponse(status_code=200, content={"status": "ok"})

    try:
        entry = body.get("entry", [{}])[0]
        changes = entry.get("changes", [{}])[0]
        value = changes.get("value", {})
        messages = value.get("messages", [])

        if not messages:
            return JSONResponse(status_code=200, content={"status": "ok"})

        msg = messages[0]
        msg_type = msg.get("type", "")
        sender_phone = msg.get("from", "")
        message_id = msg.get("id", "")

        if message_id in processed_message_ids:
            return JSONResponse(status_code=200, content={"status": "ok"})
        
        processed_message_ids.add(message_id)
        if len(processed_message_ids) > 1000:
            processed_message_ids.clear()
            processed_message_ids.add(message_id)

        user_message = ""
        if msg_type == "text":
            user_message = msg["text"]["body"].strip()
        elif msg_type == "interactive":
            interactive = msg.get("interactive", {})
            if interactive.get("type") == "button_reply":
                user_message = interactive.get("button_reply", {}).get("id", "")
        else:
            send_message(sender_phone, "🙏 Please select one of the buttons or send a text message!")
            return JSONResponse(status_code=200, content={"status": "ok"})

        print(f"\n  📩 Message/Payload from {sender_phone}: {user_message}")

        background_tasks.add_task(process_whatsapp_message, sender_phone, message_id, user_message)
        return JSONResponse(status_code=200, content={"status": "ok"})

    except Exception as e:
        print(f"  ❌ Webhook error: {e}")
        return JSONResponse(status_code=200, content={"status": "ok"})
