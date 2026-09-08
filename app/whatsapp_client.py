"""
Naam Jap — WhatsApp Client
Sends messages back to users via the Meta WhatsApp Business Cloud API.
"""

import requests
from app.config import config


WHATSAPP_API_URL = "https://graph.facebook.com/v21.0"


def send_message(to_phone: str, message_text: str) -> bool:
    """
    Send a text message to a WhatsApp user.

    Args:
        to_phone: Recipient's phone number (with country code, e.g., "919876543210")
        message_text: The message text to send

    Returns:
        True if the message was sent successfully, False otherwise
    """
    if not config.WHATSAPP_TOKEN or not config.WHATSAPP_PHONE_NUMBER_ID:
        print(f"  📨 [LOCAL MODE] Would send to {to_phone}: {message_text[:100]}...")
        return True

    url = f"{WHATSAPP_API_URL}/{config.WHATSAPP_PHONE_NUMBER_ID}/messages"

    headers = {
        "Authorization": f"Bearer {config.WHATSAPP_TOKEN}",
        "Content-Type": "application/json",
    }

    # WhatsApp Cloud API message payload
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to_phone,
        "type": "text",
        "text": {
            "preview_url": False,
            "body": message_text,
        },
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=30)

        if response.status_code == 200:
            print(f"  ✅ Message sent to {to_phone}")
            return True
        else:
            print(f"  ❌ Failed to send message: {response.status_code} — {response.text}")
            return False

    except requests.RequestException as e:
        print(f"  ❌ WhatsApp API error: {e}")
        return False


def send_interactive_buttons(to_phone: str, body_text: str, buttons: list[dict]) -> bool:
    """
    Send interactive quick reply buttons to a WhatsApp user.

    Args:
        to_phone: Recipient's phone number
        body_text: Main text message above buttons
        buttons: List of dicts with 'id' and 'title', e.g. [{"id": "btn_1", "title": "Maala"}]

    Returns:
        True if sent successfully, False otherwise
    """
    if not config.WHATSAPP_TOKEN or not config.WHATSAPP_PHONE_NUMBER_ID:
        titles = [b.get("title", "") for b in buttons]
        print(f"  📨 [LOCAL MODE Interactive] To {to_phone}: {body_text} | Buttons: {titles}")
        return True

    url = f"{WHATSAPP_API_URL}/{config.WHATSAPP_PHONE_NUMBER_ID}/messages"

    headers = {
        "Authorization": f"Bearer {config.WHATSAPP_TOKEN}",
        "Content-Type": "application/json",
    }

    formatted_buttons = []
    for b in buttons[:3]:  # WhatsApp allows max 3 buttons
        formatted_buttons.append({
            "type": "reply",
            "reply": {
                "id": str(b.get("id", "")),
                "title": str(b.get("title", ""))[:20]  # Max 20 chars
            }
        })

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to_phone,
        "type": "interactive",
        "interactive": {
            "type": "button",
            "body": {
                "text": body_text,
            },
            "action": {
                "buttons": formatted_buttons
            }
        }
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        if response.status_code == 200:
            print(f"  ✅ Interactive buttons sent to {to_phone}")
            return True
        else:
            print(f"  ❌ Failed to send interactive buttons: {response.status_code} — {response.text}")
            # Fallback to plain text message if interactive buttons fail
            fallback_text = body_text + "\n\nOptions:\n" + "\n".join([f"• {b['title']}" for b in buttons])
            return send_message(to_phone, fallback_text)
    except requests.RequestException as e:
        print(f"  ❌ WhatsApp Interactive API error: {e}")
        return False



def mark_as_read(message_id: str) -> bool:
    """
    Mark a received message as read (shows blue ticks to the user).

    Args:
        message_id: The WhatsApp message ID to mark as read

    Returns:
        True if successful
    """
    if not config.WHATSAPP_TOKEN or not config.WHATSAPP_PHONE_NUMBER_ID:
        return True

    url = f"{WHATSAPP_API_URL}/{config.WHATSAPP_PHONE_NUMBER_ID}/messages"

    headers = {
        "Authorization": f"Bearer {config.WHATSAPP_TOKEN}",
        "Content-Type": "application/json",
    }

    payload = {
        "messaging_product": "whatsapp",
        "status": "read",
        "message_id": message_id,
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=10)
        return response.status_code == 200
    except requests.RequestException:
        return False
