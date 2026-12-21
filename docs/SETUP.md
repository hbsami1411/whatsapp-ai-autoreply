# Setup Guide: Meta WhatsApp Business Cloud API

This guide connects the bot to a real WhatsApp Business number using Meta's
official API. A personal WhatsApp number cannot be automated this way, and
unofficial automation libraries can get a number banned — this project
deliberately uses only the official route.

## 1. Create a Meta app

1. Go to [Meta for Developers](https://developers.facebook.com/) and create
   an app (Business type).
2. In the app dashboard, add the **WhatsApp** product.
3. Open **WhatsApp → API Setup**. Meta provides a test number you can use
   before registering your own business number.

## 2. Collect your credentials

From the API Setup page and app settings, note:

- **Access token** — temporary tokens expire quickly; for production, create
  a permanent token with a System User in Meta Business Settings.
- **Phone number ID** — shown next to the sending number.
- **App secret** — in **App settings → Basic**; used here as
  `META_APP_SECRET` to verify webhook signatures.

Treat all three like passwords. They belong only in environment variables.

## 3. Configure the bot

```bash
cp .env.example .env
```

Fill in at least:

```dotenv
VERIFY_TOKEN=a-long-random-string-you-invent
META_APP_SECRET=your-meta-app-secret
WHATSAPP_TOKEN=your-access-token
PHONE_NUMBER_ID=your-phone-number-id
BUSINESS_NAME=Your Shop Name
BUSINESS_LOCATION=Your area, city
BUSINESS_HOURS=9 AM - 9 PM, every day
```

Add `OPENAI_API_KEY` if you want AI replies. Without it, customers still get
rule-based replies plus a polite fallback.

## 4. Run it on a public HTTPS URL

Meta must be able to reach your webhook over HTTPS.

- **Local testing:** run `python app.py`, then expose it with a tunnel such
  as `ngrok http 5000`.
- **Always-on hosting:** deploy to Render (see
  [DEPLOY_RENDER.md](DEPLOY_RENDER.md)), a VPS, or any Docker host using the
  included `Dockerfile`.

## 5. Connect the webhook

In your Meta app, open **WhatsApp → Configuration → Webhook** and set:

- **Callback URL:** `https://your-domain.example/webhook`
- **Verify token:** the same value as `VERIFY_TOKEN` in your environment

Save/verify, then subscribe to the **`messages`** field.

## 6. Test

1. Add your own mobile number as a test recipient if you are using Meta's
   test number.
2. Send “Assalamu Alaikum” to the business/test number — you should receive
   the greeting reply.
3. Send “dam koto?” — you should receive the price reply.
4. Send “human” — the bot confirms it has paused, and later messages in that
   chat get no auto-reply until the pause expires.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Webhook verification fails | Callback URL ends with `/webhook`; verify tokens match exactly; app is reachable over HTTPS |
| No reply arrives | `messages` field is subscribed; server logs show the webhook; credentials are set (otherwise it is in dry-run mode) |
| Replies stop after a day | A temporary Meta access token expired — create a permanent System User token |
| `403 invalid signature` | `META_APP_SECRET` does not match the Meta app sending the webhook |
| AI never answers | `OPENAI_API_KEY` is missing/invalid, so the fallback reply is used; check server logs |
