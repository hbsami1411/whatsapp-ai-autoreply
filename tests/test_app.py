import hashlib
import hmac
import json

import pytest

import app as bot


@pytest.fixture(autouse=True)
def clean_state(monkeypatch):
    bot.reset_state()
    monkeypatch.setattr(bot, "COOLDOWN_SECONDS", 0)
    monkeypatch.setattr(bot, "WHATSAPP_TOKEN", "")
    monkeypatch.setattr(bot, "PHONE_NUMBER_ID", "")
    monkeypatch.setattr(bot, "OPENAI_API_KEY", "")
    monkeypatch.setattr(bot, "META_APP_SECRET", "")
    yield
    bot.reset_state()


def payload(text="Hello", message_id="wamid.1", wa_id="8801000000000"):
    return {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "from": wa_id,
                                    "id": message_id,
                                    "type": "text",
                                    "text": {"body": text},
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }


def test_extract_messages_ignores_statuses_and_non_text():
    data = payload()
    value = data["entry"][0]["changes"][0]["value"]
    value["statuses"] = [{"id": "wamid.1", "status": "delivered"}]
    value["messages"].append(
        {"from": "8801", "id": "wamid.2", "type": "image", "image": {}}
    )

    assert bot.extract_messages(data) == [
        ("8801000000000", "wamid.1", "Hello")
    ]


def test_greeting_rule_does_not_match_inside_a_word():
    assert bot.rule_reply("this is a question") is None
    assert "Welcome" in bot.rule_reply("hi there")


def test_price_and_location_rules():
    assert "which product" in bot.rule_reply("dam koto?")
    assert "location" in bot.rule_reply("apnader location kothay?").lower()


def test_human_keyword_pauses_future_replies():
    first = bot.generate_reply("8801", "human please")
    assert "paused" in first
    assert bot.generate_reply("8801", "hello") is None


def test_fallback_reply_without_ai_key():
    reply = bot.generate_reply("8801", "Do you deliver outside Dhaka?")
    assert reply == bot.FALLBACK_REPLY


def test_webhook_verification():
    client = bot.app.test_client()
    ok = client.get(
        "/webhook",
        query_string={
            "hub.mode": "subscribe",
            "hub.verify_token": bot.VERIFY_TOKEN,
            "hub.challenge": "12345",
        },
    )
    bad = client.get(
        "/webhook",
        query_string={
            "hub.mode": "subscribe",
            "hub.verify_token": "wrong",
            "hub.challenge": "12345",
        },
    )
    assert ok.status_code == 200
    assert ok.get_data(as_text=True) == "12345"
    assert bad.status_code == 403


def test_duplicate_webhook_message_is_processed_once(monkeypatch):
    calls = []
    monkeypatch.setattr(
        bot, "generate_reply", lambda wa_id, text: calls.append(text) or "ok"
    )
    client = bot.app.test_client()

    assert client.post("/webhook", json=payload()).status_code == 200
    assert client.post("/webhook", json=payload()).status_code == 200
    assert calls == ["Hello"]


def test_signature_validation(monkeypatch):
    monkeypatch.setattr(bot, "META_APP_SECRET", "test-secret")
    body = json.dumps(payload()).encode()
    signature = hmac.new(b"test-secret", body, hashlib.sha256).hexdigest()
    client = bot.app.test_client()

    accepted = client.post(
        "/webhook",
        data=body,
        content_type="application/json",
        headers={"X-Hub-Signature-256": f"sha256={signature}"},
    )
    rejected = client.post(
        "/webhook",
        data=body,
        content_type="application/json",
        headers={"X-Hub-Signature-256": "sha256=invalid"},
    )

    assert accepted.status_code == 200
    assert rejected.status_code == 403


def test_healthz_reports_dry_run():
    response = bot.app.test_client().get("/healthz")
    assert response.status_code == 200
    assert response.get_json()["dry_run"] is True
