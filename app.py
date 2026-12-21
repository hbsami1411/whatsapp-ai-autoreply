"""WhatsApp AI Auto-Reply Bot.

A small, self-hostable auto-reply service for the official Meta WhatsApp
Business Cloud API. It answers common questions with fast rules, optionally
uses an OpenAI model for everything else, and pauses itself when a customer
asks for a human.

Run locally:
    pip install -r requirements.txt
    cp .env.example .env
    python app.py

Without WhatsApp credentials the service runs in dry-run mode: webhook
payloads are processed, but no message is sent.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import os
import re
import threading
import time
from collections import OrderedDict, defaultdict, deque

import requests
from dotenv import load_dotenv
from flask import Flask, jsonify, request

load_dotenv()

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("whatsapp-ai-autoreply")

app = Flask(__name__)

# --- Configuration (environment variables; see .env.example) ---
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "change-me-verify-token")
META_APP_SECRET = os.getenv("META_APP_SECRET", "")
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN", "")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
GRAPH_VERSION = os.getenv("GRAPH_VERSION", "v21.0")

BOT_NAME = os.getenv("BOT_NAME", "Assistant")
BUSINESS_NAME = os.getenv("BUSINESS_NAME", "our business")
BUSINESS_LOCATION = os.getenv("BUSINESS_LOCATION", "")
BUSINESS_HOURS = os.getenv("BUSINESS_HOURS", "")
BUSINESS_INFO = os.getenv(
    "BUSINESS_INFO",
    "You are a helpful assistant for a small business. Reply briefly and "
    "politely in the customer's language (Bangla, Banglish, or English). "
    "Never invent prices, stock, opening hours, or policies. If you do not "
    "know, say a human will confirm.",
)
FALLBACK_REPLY = os.getenv(
    "FALLBACK_REPLY",
    "Thank you for your message. We have received it and will reply shortly. "
    "If it is urgent, please write 'human'.",
)

PAUSE_SECONDS = int(os.getenv("PAUSE_HOURS", "6")) * 60 * 60
COOLDOWN_SECONDS = float(os.getenv("COOLDOWN_SECONDS", "2"))
MAX_HISTORY_MESSAGES = int(os.getenv("MAX_HISTORY_MESSAGES", "10"))
MAX_SEEN_MESSAGE_IDS = int(os.getenv("MAX_SEEN_MESSAGE_IDS", "10000"))

# --- In-memory state ---
# This keeps deployment simple for a single instance. For multiple instances
# or restarts without losing pause/history state, move this to Redis or a DB.
_state_lock = threading.RLock()
_seen_message_ids: OrderedDict[str, None] = OrderedDict()
_history: dict[str, deque] = defaultdict(
    lambda: deque(maxlen=max(2, MAX_HISTORY_MESSAGES))
)
_paused_until: dict[str, float] = {}
_last_reply_at: dict[str, float] = defaultdict(float)

PAUSE_KEYWORDS = ("human", "manush", "real person", "stop bot", "agent")


def _contains_keyword(text: str, keyword: str) -> bool:
    """Match a word/phrase without matching inside a larger word.

    This avoids, for example, the greeting keyword "hi" matching "this".
    """
    pattern = r"(?<!\w)" + re.escape(keyword.lower()) + r"(?!\w)"
    return re.search(pattern, text.lower()) is not None


def _rules() -> list[tuple[tuple[str, ...], str]]:
    location_reply = (
        f"We are located at {BUSINESS_LOCATION}."
        if BUSINESS_LOCATION
        else "Please tell us your area and we will share the exact location."
    )
    hours_reply = (
        f"Our opening hours are {BUSINESS_HOURS}."
        if BUSINESS_HOURS
        else "Please leave your question here and we will confirm our hours shortly."
    )
    return [
        (
            ("salam", "assalamu alaikum", "assalamualaikum", "hello", "hi", "hey"),
            f"Waalaikumussalam! Welcome to {BUSINESS_NAME}. How can I help you?",
        ),
        (
            ("price", "dam", "koto", "cost", "rate"),
            "Please tell me which product or service you mean, and I will "
            "confirm the price for you.",
        ),
        (
            ("location", "kothay", "address", "thikana"),
            location_reply,
        ),
        (
            ("open", "opening hours", "kokhon khola", "hours"),
            hours_reply,
        ),
        (
            ("thank", "thanks", "dhonnobad", "shukriya"),
            "You are welcome. Please let us know if you need anything else.",
        ),
    ]


def is_paused(wa_id: str, now: float | None = None) -> bool:
    return _paused_until.get(wa_id, 0) > (time.time() if now is None else now)


def rule_reply(text: str) -> str | None:
    for keywords, reply in _rules():
        if any(_contains_keyword(text, keyword) for keyword in keywords):
            return reply
    return None


def ai_reply(wa_id: str, text: str) -> str:
    """Return an AI reply when configured, otherwise a safe fallback."""
    if not OPENAI_API_KEY:
        return FALLBACK_REPLY

    messages = [{"role": "system", "content": BUSINESS_INFO}]
    messages.extend(list(_history[wa_id]))
    messages.append({"role": "user", "content": text})

    try:
        response = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {OPENAI_API_KEY}"},
            json={
                "model": OPENAI_MODEL,
                "messages": messages,
                "max_tokens": int(os.getenv("OPENAI_MAX_TOKENS", "300")),
                "temperature": 0.4,
            },
            timeout=20,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"].strip()
        return content or FALLBACK_REPLY
    except (requests.RequestException, KeyError, IndexError, TypeError, ValueError):
        logger.exception("AI reply failed; using fallback reply")
        return FALLBACK_REPLY


def generate_reply(wa_id: str, text: str) -> str | None:
    """Generate one reply, honouring human takeover and cooldown rules."""
    clean_text = text.strip()
    if not clean_text:
        return None

    with _state_lock:
        if any(_contains_keyword(clean_text, keyword) for keyword in PAUSE_KEYWORDS):
            _paused_until[wa_id] = time.time() + PAUSE_SECONDS
            return (
                "Okay, I have paused the auto-reply for this chat. "
                "A human will reply to you here."
            )

        if is_paused(wa_id):
            return None

        now = time.time()
        if now - _last_reply_at[wa_id] < COOLDOWN_SECONDS:
            return None

        reply = rule_reply(clean_text) or ai_reply(wa_id, clean_text)
        _history[wa_id].append({"role": "user", "content": clean_text})
        _history[wa_id].append({"role": "assistant", "content": reply})
        _last_reply_at[wa_id] = now
        return reply


def send_whatsapp(to: str, text: str) -> bool:
    """Send a text message through the WhatsApp Cloud API."""
    url = f"https://graph.facebook.com/{GRAPH_VERSION}/{PHONE_NUMBER_ID}/messages"
    try:
        response = requests.post(
            url,
            headers={
                "Authorization": f"Bearer {WHATSAPP_TOKEN}",
                "Content-Type": "application/json",
            },
            json={
                "messaging_product": "whatsapp",
                "to": to,
                "type": "text",
                "text": {"body": text},
            },
            timeout=20,
        )
    except requests.RequestException:
        logger.exception("WhatsApp send request failed")
        return False

    if response.ok:
        logger.info("WhatsApp message sent (status %s)", response.status_code)
        return True

    # Do not log the recipient number or message body.
    logger.error("WhatsApp send failed (status %s)", response.status_code)
    return False


def extract_messages(payload: dict) -> list[tuple[str, str, str]]:
    """Extract (wa_id, message_id, text) tuples from a webhook payload.

    Status callbacks (sent/delivered/read) and non-text messages are ignored.
    """
    messages: list[tuple[str, str, str]] = []
    for entry in payload.get("entry", []) or []:
        for change in entry.get("changes", []) or []:
            value = change.get("value", {}) or {}
            for message in value.get("messages", []) or []:
                if message.get("type") != "text":
                    continue
                body = (message.get("text") or {}).get("body", "")
                wa_id = message.get("from", "")
                message_id = message.get("id", "")
                if wa_id and message_id and body:
                    messages.append((wa_id, message_id, body))
    return messages


def _remember_message(message_id: str) -> bool:
    """Return False for a duplicate message ID; otherwise remember it."""
    with _state_lock:
        if message_id in _seen_message_ids:
            return False
        _seen_message_ids[message_id] = None
        while len(_seen_message_ids) > MAX_SEEN_MESSAGE_IDS:
            _seen_message_ids.popitem(last=False)
        return True


def valid_signature(raw_body: bytes, signature_header: str | None) -> bool:
    """Validate Meta's X-Hub-Signature-256 header when a secret is set."""
    if not META_APP_SECRET:
        return True
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    expected = hmac.new(
        META_APP_SECRET.encode("utf-8"), raw_body, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature_header.removeprefix("sha256="))


def _masked(wa_id: str) -> str:
    return f"***{wa_id[-4:]}" if len(wa_id) >= 4 else "***"


def reset_state() -> None:
    """Clear in-memory state. Intended for tests."""
    with _state_lock:
        _seen_message_ids.clear()
        _history.clear()
        _paused_until.clear()
        _last_reply_at.clear()


@app.get("/healthz")
def healthz():
    return jsonify(
        {
            "status": "ok",
            "dry_run": not bool(WHATSAPP_TOKEN and PHONE_NUMBER_ID),
            "ai_enabled": bool(OPENAI_API_KEY),
        }
    )


@app.get("/")
def home():
    return f"{BOT_NAME} WhatsApp AI auto-reply bot is running.", 200


@app.get("/webhook")
def verify_webhook():
    mode = request.args.get("hub.mode", "")
    token = request.args.get("hub.verify_token", "")
    challenge = request.args.get("hub.challenge", "")
    if mode == "subscribe" and hmac.compare_digest(token, VERIFY_TOKEN):
        return challenge, 200
    return "Forbidden", 403


@app.post("/webhook")
def receive_webhook():
    raw_body = request.get_data(cache=True)
    if not valid_signature(raw_body, request.headers.get("X-Hub-Signature-256")):
        return jsonify({"status": "invalid signature"}), 403

    payload = request.get_json(silent=True) or {}
    for wa_id, message_id, text in extract_messages(payload):
        if not _remember_message(message_id):
            continue
        reply = generate_reply(wa_id, text)
        if not reply:
            continue
        if WHATSAPP_TOKEN and PHONE_NUMBER_ID:
            send_whatsapp(wa_id, reply)
        else:
            logger.info(
                "[dry-run] reply prepared for %s (%d characters)",
                _masked(wa_id),
                len(reply),
            )
    return jsonify({"status": "ok"}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")))
