# Deploy on Render

The included `render.yaml` describes the service, so deployment is mostly
filling in environment variables. Check Render's current plans and limits
before relying on a free tier for a business number — free services may
sleep when idle, which delays the first reply.

## Steps

1. Push this repository to GitHub.
2. In [Render](https://render.com/), choose **New → Web Service** and select
   the repository. Render reads `render.yaml` for the build/start commands.
3. Add the environment variables Render asks for:
   - `VERIFY_TOKEN` — a long random string you invent
   - `META_APP_SECRET` — from your Meta app settings
   - `WHATSAPP_TOKEN` — permanent WhatsApp access token
   - `PHONE_NUMBER_ID` — your WhatsApp Business number ID
   - `OPENAI_API_KEY` — optional, for AI replies
   - `BUSINESS_NAME`, `BUSINESS_LOCATION`, `BUSINESS_HOURS`, `BUSINESS_INFO`
4. Deploy, then open `https://<your-service>.onrender.com/healthz`. It should
   report `"status": "ok"` and `"dry_run": false` once credentials are set.
5. In your Meta app's webhook settings, set the callback URL to
   `https://<your-service>.onrender.com/webhook`, enter the same
   `VERIFY_TOKEN`, and subscribe to the `messages` field.
6. Send a test message to your business number.

## Notes

- Run a single instance: pause/history state is stored in memory.
- Never put real tokens in `render.yaml` or commit them to GitHub; use
  Render's environment-variable settings.
- If deploys fail, check the Render logs first — a missing environment
  variable is the most common cause.
