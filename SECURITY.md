# Security Policy

## Supported versions

Security fixes are applied to the latest release on the `main` branch.

## Reporting a vulnerability

Please do not open a public issue for a security vulnerability, and never
include real tokens, phone numbers, or customer messages in a report.

Use GitHub's private vulnerability reporting for this repository if it is
enabled (**Security → Report a vulnerability**). Include:

- what the issue is and where it occurs;
- steps to reproduce it with fake/test data;
- the impact you believe it has;
- any suggested fix.

## Operator checklist

- Keep `WHATSAPP_TOKEN`, `META_APP_SECRET`, and `OPENAI_API_KEY` only in your
  hosting provider's environment variables or a local `.env` file.
- Set `META_APP_SECRET` in production so webhook signatures are verified.
- Use a long, random `VERIFY_TOKEN`.
- Rotate any token immediately if it is ever committed, pasted, or shared.
- Review Meta and OpenAI usage/billing alerts regularly.
