# Changelog

All notable changes to this project will be documented here.

## [0.1.0] - 2026-12-21

### Added

- WhatsApp Business Cloud API webhook with verification-token check.
- Optional Meta webhook signature verification (`META_APP_SECRET`).
- Duplicate-message filtering, per-customer cooldown, and human-takeover
  pause (`human` / `manush`).
- Built-in replies for greetings, price, location, opening hours, and thanks.
- Optional OpenAI replies with short conversation history and a safe
  fallback when no AI key is configured.
- Dry-run mode, health endpoint, Render configuration, Dockerfile, tests,
  and GitHub Actions CI.
