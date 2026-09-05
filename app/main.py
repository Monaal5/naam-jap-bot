"""
Naam Jap — FastAPI Main Server
Handles WhatsApp webhook verification and incoming messages.
Also provides a local /chat endpoint for testing without WhatsApp.
"""

from fastapi import FastAPI, Request, Query, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse, PlainTextResponse, JSONResponse
from pydantic import BaseModel
import asyncio

from app.config import config
from app.gemini_engine import gemini_engine
from app.whatsapp_client import send_message, mark_as_read

# Keep track of processed message IDs to prevent duplicate processing from Meta retries
processed_message_ids = set()

# -------------------------------------------------------
# App Initialization
# -------------------------------------------------------
app = FastAPI(
    title="Naam Jap 🙏",
    description="WhatsApp Chatbot powered by Google Gemini AI",
    version="1.0.0",
)


@app.on_event("startup")
async def startup():
    """Print configuration status when the server starts."""
    config.print_status()
    print("  🚀 Server is running! Open http://localhost:8000 in your browser.\n")


# -------------------------------------------------------
# Home Page — Beautiful landing page for the bot
# -------------------------------------------------------
@app.get("/", response_class=HTMLResponse)
async def home():
    """Landing page with bot info and a built-in chat tester."""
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
                padding: 40px 20px 20px;
                animation: fadeInDown 0.6s ease;
            }
            
            .header h1 {
                font-size: 2.5rem;
                font-weight: 700;
                background: linear-gradient(135deg, #25D366, #128C7E, #075E54);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
                background-clip: text;
                margin-bottom: 8px;
            }
            
            .header p {
                color: #a0a0b0;
                font-size: 1rem;
                font-weight: 300;
            }
            
            .status-bar {
                display: flex;
                gap: 16px;
                justify-content: center;
                margin: 20px 0;
                flex-wrap: wrap;
                animation: fadeInUp 0.6s ease 0.2s both;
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
                margin: 10px 20px 40px;
                background: rgba(255,255,255,0.04);
                border-radius: 20px;
                border: 1px solid rgba(255,255,255,0.08);
                backdrop-filter: blur(20px);
                overflow: hidden;
                display: flex;
                flex-direction: column;
                height: 500px;
                animation: fadeInUp 0.6s ease 0.4s both;
                box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            }
            
            .chat-header {
                padding: 16px 20px;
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
                padding: 20px;
                display: flex;
                flex-direction: column;
                gap: 12px;
                scrollbar-width: thin;
                scrollbar-color: rgba(255,255,255,0.1) transparent;
            }
            
            .message {
                max-width: 80%;
                padding: 10px 14px;
                border-radius: 16px;
                font-size: 0.9rem;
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
            
            .message.typing {
                align-self: flex-start;
                background: rgba(255,255,255,0.08);
                border-bottom-left-radius: 4px;
            }
            
            .typing-dots {
                display: flex; gap: 4px;
            }
            
            .typing-dots span {
                width: 7px; height: 7px;
                border-radius: 50%;
                background: #a0a0b0;
                animation: typingBounce 1.2s infinite;
            }
            
            .typing-dots span:nth-child(2) { animation-delay: 0.2s; }
            .typing-dots span:nth-child(3) { animation-delay: 0.4s; }
            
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
                transition: border-color 0.2s;
            }
            
            .chat-input-area input:focus {
                border-color: #25D366;
            }
            
            .chat-input-area input::placeholder { color: #606070; }
            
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
                transition: transform 0.15s, box-shadow 0.15s;
            }
            
            .send-btn:hover {
                transform: scale(1.05);
                box-shadow: 0 4px 15px rgba(37, 211, 102, 0.3);
            }
            
            .send-btn:active { transform: scale(0.95); }
            
            /* Animations */
            @keyframes fadeInDown {
                from { opacity: 0; transform: translateY(-20px); }
                to { opacity: 1; transform: translateY(0); }
            }
            
            @keyframes fadeInUp {
                from { opacity: 0; transform: translateY(20px); }
                to { opacity: 1; transform: translateY(0); }
            }
            
            @keyframes msgPop {
                from { opacity: 0; transform: scale(0.9); }
                to { opacity: 1; transform: scale(1); }
            }
            
            @keyframes typingBounce {
                0%, 60%, 100% { transform: translateY(0); }
                30% { transform: translateY(-6px); }
            }
        </style>
    </head>
    <body>
        <div class="header">
            <h1>🙏 Naam Jap</h1>
            <p>WhatsApp Chatbot — Powered by Gemini AI</p>
        </div>
        
        <div class="status-bar">
            <div class="status-pill">
                <span class="dot green"></span> Server Online
            </div>
            <div class="status-pill" id="gemini-status">
                <span class="dot yellow"></span> Checking Gemini...
            </div>
            <div class="status-pill" id="whatsapp-status">
                <span class="dot yellow"></span> WhatsApp
            </div>
        </div>
        
        <div class="chat-container">
            <div class="chat-header">
                <div class="chat-avatar">🙏</div>
                <div>
                    <div class="chat-title">Naam Jap</div>
                    <div class="chat-subtitle">● Online — Test Chat</div>
                </div>
            </div>
            
            <div class="messages" id="messages">
                <div class="message bot">🙏 Namaste! I'm Naam Jap, your AI assistant. Try sending me a message below!</div>
            </div>
            
            <div class="chat-input-area">
                <input type="text" id="chatInput" placeholder="Type a message..." autocomplete="off" />
                <button class="send-btn" id="sendBtn" title="Send">➤</button>
            </div>
        </div>
        
        <script>
            const messagesEl = document.getElementById('messages');
            const input = document.getElementById('chatInput');
            const sendBtn = document.getElementById('sendBtn');
            
            // Check status on load
            fetch('/health').then(r => r.json()).then(data => {
                const geminiEl = document.getElementById('gemini-status');
                const waEl = document.getElementById('whatsapp-status');
                
                if (data.gemini === 'connected') {
                    geminiEl.innerHTML = '<span class="dot green"></span> Gemini Connected';
                } else {
                    geminiEl.innerHTML = '<span class="dot red"></span> Gemini Not Set';
                }
                
                if (data.whatsapp === 'configured') {
                    waEl.innerHTML = '<span class="dot green"></span> WhatsApp Ready';
                } else {
                    waEl.innerHTML = '<span class="dot yellow"></span> WhatsApp Pending';
                }
            });
            
            function addMessage(text, type) {
                const div = document.createElement('div');
                div.className = 'message ' + type;
                div.textContent = text;
                messagesEl.appendChild(div);
                messagesEl.scrollTop = messagesEl.scrollHeight;
                return div;
            }
            
            function showTyping() {
                const div = document.createElement('div');
                div.className = 'message typing';
                div.id = 'typing';
                div.innerHTML = '<div class="typing-dots"><span></span><span></span><span></span></div>';
                messagesEl.appendChild(div);
                messagesEl.scrollTop = messagesEl.scrollHeight;
            }
            
            function removeTyping() {
                const el = document.getElementById('typing');
                if (el) el.remove();
            }
            
            async function sendMessage() {
                const text = input.value.trim();
                if (!text) return;
                
                addMessage(text, 'user');
                input.value = '';
                input.disabled = true;
                sendBtn.disabled = true;
                showTyping();
                
                try {
                    const res = await fetch('/chat', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ message: text, user_id: 'local_tester' })
                    });
                    const data = await res.json();
                    removeTyping();
                    addMessage(data.reply, 'bot');
                } catch (err) {
                    removeTyping();
                    addMessage('❌ Error connecting to server', 'bot');
                }
                
                input.disabled = false;
                sendBtn.disabled = false;
                input.focus();
            }
            
            sendBtn.addEventListener('click', sendMessage);
            input.addEventListener('keydown', (e) => {
                if (e.key === 'Enter') sendMessage();
            });
            
            input.focus();
        </script>
    </body>
    </html>
    """


# -------------------------------------------------------
# Health Check
# -------------------------------------------------------
@app.get("/health")
async def health():
    """Health check endpoint — also reports configuration status."""
    return {
        "status": "running",
        "bot": "Naam Jap 🙏",
        "gemini": "connected" if gemini_engine.client else "not_configured",
        "whatsapp": "configured" if config.WHATSAPP_TOKEN else "not_configured",
    }


# -------------------------------------------------------
# Local Chat Endpoint (for testing without WhatsApp)
# -------------------------------------------------------
class ChatRequest(BaseModel):
    message: str
    user_id: str = "local_user"


@app.post("/chat")
async def local_chat(req: ChatRequest):
    """
    Direct chat endpoint for local testing.
    Send a message and get an AI response without WhatsApp.
    """
    reply = await gemini_engine.get_response(req.user_id, req.message)
    return {"reply": reply, "user_id": req.user_id}


# -------------------------------------------------------
# WhatsApp Webhook — Verification (GET)
# -------------------------------------------------------
@app.get("/webhook")
async def verify_webhook(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_challenge: str = Query(None, alias="hub.challenge"),
    hub_verify_token: str = Query(None, alias="hub.verify_token"),
):
    """
    Meta sends a GET request to verify the webhook URL.
    We must return the challenge string if the verify token matches.
    """
    if hub_mode == "subscribe" and hub_verify_token == config.WEBHOOK_VERIFY_TOKEN:
        print(f"  ✅ Webhook verified successfully!")
        return PlainTextResponse(content=hub_challenge)

    print(f"  ❌ Webhook verification failed — token mismatch")
    raise HTTPException(status_code=403, detail="Verification failed")


async def process_whatsapp_message(sender_phone: str, message_id: str, user_message: str):
    """
    Background task to process the incoming WhatsApp message,
    get response from Gemini, and send the reply back.
    """
    try:
        # Mark message as read immediately (blue ticks)
        mark_as_read(message_id)

        # Handle special reset commands
        if user_message.lower() in ["/reset", "/clear", "/new"]:
            gemini_engine.clear_session(sender_phone)
            send_message(sender_phone, "🔄 Chat history cleared! Let's start fresh. 🙏")
            return

        # Detect greetings and send Naam Jap welcome message
        GREETINGS = [
            "hello", "hi", "hey", "namaste", "namaskar", "jai shree krishna",
            "hare krishna", "ram ram", "jai ram", "jai hind", "sat sri akal",
            "salaam", "salam", "assalam", "good morning", "good evening",
            "good afternoon", "good night", "hlo", "hii", "hlw", "nm",
            "namskar", "pranam", "pranam ji", "jai shri ram",
        ]
        if user_message.lower() in GREETINGS:
            welcome = (
                "🙏 *Jai Shree Ram! Namaste!*\n\n"
                "Welcome to *Naam Jap* — your divine companion for spiritual guidance, "
                "daily motivation, and meaningful conversations.\n\n"
                "━━━━━━━━━━━━━━━━━━━━━\n"
                "✨ *What I can do for you:*\n"
                "• 🕉️  Share mantras & spiritual wisdom\n"
                "• 💬  Answer your questions (anything!)\n"
                "• 🌸  Offer daily motivation & positivity\n"
                "• 📖  Discuss scriptures & their meaning\n"
                "• 🤝  Just chat — I'm always here!\n"
                "━━━━━━━━━━━━━━━━━━━━━\n\n"
                "Simply type your message or question and I'll respond with love. 💛\n\n"
                "_Type /reset anytime to start a fresh conversation._\n\n"
                "🙏 *Hare Krishna!*"
            )
            send_message(sender_phone, welcome)
            return

        # Get AI response from Gemini for all other messages
        ai_reply = await gemini_engine.get_response(sender_phone, user_message)
        print(f"  🤖 Reply: {ai_reply[:100]}...")
        send_message(sender_phone, ai_reply)

    except Exception as e:
        print(f"  ❌ Error processing message: {e}")
        send_message(
            sender_phone,
            "🙏 Sorry, I'm having a moment. Please try again in a few seconds!"
        )


# -------------------------------------------------------
# WhatsApp Webhook — Incoming Messages (POST)
# -------------------------------------------------------
@app.post("/webhook")
async def handle_webhook(request: Request, background_tasks: BackgroundTasks):
    """
    Receives incoming WhatsApp messages from Meta's webhook.
    ALWAYS returns HTTP 200 to Meta immediately, and processes 
    the message in a background task to prevent timeouts and retries.
    """
    # ✅ CRITICAL: Always return 200 to Meta, no matter what happens
    try:
        body = await request.json()
    except Exception:
        return JSONResponse(status_code=200, content={"status": "ok"})

    try:
        # Navigate the nested webhook payload structure
        entry = body.get("entry", [{}])[0]
        changes = entry.get("changes", [{}])[0]
        value = changes.get("value", {})
        messages = value.get("messages", [])

        if not messages:
            # Status update (delivered, read, etc.) — acknowledge and ignore
            return JSONResponse(status_code=200, content={"status": "ok"})

        # Process the first message
        msg = messages[0]
        msg_type = msg.get("type", "")
        sender_phone = msg.get("from", "")
        message_id = msg.get("id", "")

        # ✅ Check if we have already processed this message ID to prevent duplicates
        if message_id in processed_message_ids:
            print(f"  ⏭️ Duplicate message received (ID: {message_id}). Ignoring.")
            return JSONResponse(status_code=200, content={"status": "ok"})
        
        # Add to processed set
        processed_message_ids.add(message_id)
        
        # Limit size of processed_message_ids to prevent memory leak
        if len(processed_message_ids) > 1000:
            # simple clear, realistically we don't receive 1000 messages in the timeout window
            processed_message_ids.clear()
            processed_message_ids.add(message_id)

        # We only handle text messages for now
        if msg_type != "text":
            send_message(
                sender_phone,
                "🙏 I can only process text messages right now. Please send me a text!"
            )
            return JSONResponse(status_code=200, content={"status": "ok"})

        user_message = msg["text"]["body"].strip()
        print(f"\n  📩 Message from {sender_phone}: {user_message}")

        # ✅ Process the message in a background task so we can return 200 OK to Meta instantly
        background_tasks.add_task(process_whatsapp_message, sender_phone, message_id, user_message)

        # ✅ Always return 200 to Meta instantly
        return JSONResponse(status_code=200, content={"status": "ok"})

    except Exception as e:
        # ✅ Even on total failure — return 200 so Meta doesn't disable the webhook
        print(f"  ❌ Webhook error: {e}")
        return JSONResponse(status_code=200, content={"status": "ok"})
