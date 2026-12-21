# WhatsApp AI Auto-Reply

A small, self-hostable auto-reply bot for the official **Meta WhatsApp
Business Cloud API**, built for small businesses that receive the same
questions again and again: price, location, opening hours, and delivery.

Common questions get instant rule-based replies. Everything else can be
answered by an AI model with short conversation history — or by a safe
fallback message if you do not want to use AI. When a customer writes
**`human`** or **`manush`**, the bot pauses for that chat so a real person can
take over.

> Works especially well for Bangla, Banglish, and English customer messages.

## Features

- Official WhatsApp Business Cloud API only — no unofficial personal-number
  automation
- Instant replies for greetings, price, location, opening hours, and thanks
- Optional OpenAI replies, instructed never to invent prices or policies
- Human takeover: `human` / `manush` pauses auto-replies for 6 hours
  (configurable)
- Duplicate webhook filtering and per-customer reply cooldown
- Optional Meta webhook signature verification (`X-Hub-Signature-256`)
- Dry-run mode for safe local testing without sending messages
- One-file Flask app, health endpoint, Dockerfile, Render configuration
- Tests and GitHub Actions CI included

## How it works

```text
Customer message
      │
      ▼
Meta WhatsApp Cloud API ──► POST /webhook ──► duplicate? ──► ignore
                                                  │
                                          asks for human? ──► pause chat
                                                  │
                                          rule matches? ──► instant reply
                                                  │
                                                  ▼
                                          AI reply or fallback
                                                  │
                                                  ▼
                                     WhatsApp Cloud API reply
```

## Quick start (dry-run, no credentials needed)

```bash
git clone https://github.com/<owner>/whatsapp-ai-autoreply.git
cd whatsapp-ai-autoreply
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python app.py
```

Then simulate a customer message:

```bash
curl -X POST http://localhost:5000/webhook \
  -H "Content-Type: application/json" \
  -d @examples/sample-webhook.json
```

With no WhatsApp credentials in `.env`, nothing is sent; the server log shows
that a reply was prepared. Check `http://localhost:5000/healthz` to confirm
dry-run mode.

## Go live with WhatsApp

You need a Meta developer app with the WhatsApp product and a WhatsApp
Business phone number. The full walkthrough is in
[docs/SETUP.md](docs/SETUP.md). In short:

1. Create a Meta app and add the WhatsApp product.
2. Copy the access token and phone number ID into your environment
   variables (never into the code).
3. Deploy this app to a public HTTPS URL — see
   [docs/DEPLOY_RENDER.md](docs/DEPLOY_RENDER.md) for Render, or use the
   included `Dockerfile` anywhere.
4. In Meta's webhook settings, set the callback URL to
   `https://your-domain.example/webhook`, use your `VERIFY_TOKEN`, and
   subscribe to the `messages` field.
5. Send a test message such as “Assalamu Alaikum” to your business number.

## Configuration

Copy `.env.example` to `.env`. The important variables are:

| Variable | Required | Purpose |
| --- | --- | --- |
| `VERIFY_TOKEN` | Yes | Random string you also enter in Meta's webhook settings |
| `META_APP_SECRET` | Recommended | Verifies webhook signatures from Meta |
| `WHATSAPP_TOKEN` | For live use | WhatsApp Cloud API access token |
| `PHONE_NUMBER_ID` | For live use | ID of your WhatsApp Business number |
| `OPENAI_API_KEY` | No | Enables AI replies; without it, a fallback reply is used |
| `OPENAI_MODEL` | No | Model name (default `gpt-4o-mini`) |
| `BUSINESS_NAME` | No | Used in the greeting reply |
| `BUSINESS_LOCATION` | No | Used in the location reply |
| `BUSINESS_HOURS` | No | Used in the opening-hours reply |
| `BUSINESS_INFO` | No | Instructions/context given to the AI |
| `PAUSE_HOURS` | No | Human-takeover pause length (default `6`) |
| `COOLDOWN_SECONDS` | No | Minimum gap between replies to one customer |

Never commit `.env`. It is already covered by `.gitignore`.

## Customising replies

- Change business details through the environment variables above.
- Edit the keyword rules in `_rules()` in `app.py`.
- Change the AI's behaviour through `BUSINESS_INFO` — for example, add your
  product list, delivery areas, and policies so answers stay accurate.

## Limitations

- Text messages only for now; photos, voice notes, and documents are ignored.
- Pause/history state is kept in memory, so it resets on restart and suits a
  single running instance. Redis/database storage is on the roadmap.
- This project sends free-form replies inside WhatsApp's customer-service
  window. Marketing/template messages are out of scope.
- AI answers can be wrong. Keep `BUSINESS_INFO` accurate and keep the human
  takeover path visible to customers.

## Roadmap

- [ ] Persistent state with Redis or SQLite
- [ ] Image/voice-note acknowledgement replies
- [ ] Admin page for rules, pause list, and recent conversations
- [ ] Catalogue/price-list answers from a CSV or Google Sheet
- [ ] More languages and ready-made rule packs for common shop types

## Contributing

Issues and pull requests are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).
Please never post real tokens, customer phone numbers, or chat screenshots
with personal data.

## Security

See [SECURITY.md](SECURITY.md). In production, always set `META_APP_SECRET`
and a long random `VERIFY_TOKEN`, and keep tokens only in environment
variables.

## License

[MIT](LICENSE) © 2026 Hasanul Banna Sami

This is an independent open-source project and is not affiliated with Meta,
WhatsApp, or OpenAI.
