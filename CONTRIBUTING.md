# Contributing

Thanks for helping improve WhatsApp AI Auto-Reply.

## Before you start

- Search existing issues before opening a new one.
- For a large change, open an issue first so the approach can be discussed.
- Never post real WhatsApp tokens, phone numbers, customer messages, or API
  keys in an issue, pull request, screenshot, or log.

## Development setup

```bash
git clone https://github.com/<owner>/whatsapp-ai-autoreply.git
cd whatsapp-ai-autoreply
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env
python app.py
```

With the WhatsApp credentials left empty, the app runs in dry-run mode and
does not send messages.

## Tests

```bash
pytest -q
```

Please add or update tests for behaviour changes. Keep pull requests focused:
one fix or feature per pull request is easiest to review.

## Pull requests

- Explain what changed and why.
- Mention how you tested it.
- Update the README or `.env.example` when configuration changes.
- Do not commit `.env`, tokens, customer data, or generated cache files.

## Good first contributions

- New ready-made reply rules for common small-business questions
- Better Bangla/Banglish examples
- Documentation fixes and translations
- Tests for webhook payload variations
- Optional persistent storage (for example Redis) behind a clear interface
