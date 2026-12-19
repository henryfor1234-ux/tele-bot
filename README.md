# FoodSaver — Telegram food-offer optimizer

FoodSaver is a Telegram bot project for comparing food-order totals and, where a platform explicitly authorizes it, retrieving and applying offers through an official integration.

## Current status — not a live public service yet

| Capability | Status |
|---|---|
| Telegram command framework | Implemented; requires the owner's BotFather token |
| Offer calculation / comparison | Starter optimizer included; needs verified, current offer and fee inputs |
| Swiggy OAuth + Food MCP adapter | Integration scaffold only; not verified against an approved client |
| Zomato live integration | Not integrated; written permission / supported access required |
| Toing live integration | Not integrated; no supported public integration confirmed |
| Public deployment | Configuration included; not deployed |
| Automatic checkout/payment | Not supported and will not be performed |

The sample coupon data in `legacy/` is historical/demo input only. It must not be represented as live or eligible offers.

## Project layout

- `app/` — current Telegram, OAuth callback, database, and Swiggy MCP scaffold.
- `legacy/` — original coupon optimizer and first bot, retained for reference.
- `tests/` — basic tests for the offer calculation module.
- `render.yaml`, `Dockerfile` — optional cloud deployment configuration.

## Local setup

1. Install Python 3.11 or newer.
2. Create a Telegram bot with `@BotFather` and keep the token private.
3. Copy `.env.example` to `.env` and set `BOT_TOKEN` and a newly generated `FERNET_KEY`.
4. Install dependencies: `python -m pip install -r requirements.txt`.
5. Run: `python -m app.main`.
6. Check `http://localhost:10000/health`.

Generate a Fernet key:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

The bot requires a persistent writable database path. For local development use `DB_PATH=./data/foodsaver.sqlite3`; on Render the included blueprint uses `/var/data/foodsaver.sqlite3`.

## Swiggy activation requirements

The Swiggy adapter is a scaffold, not proof of a working live integration. It requires Swiggy's approval for the intended multi-user delegated-auth use case, a valid `SWIGGY_CLIENT_ID`, access to the relevant Food MCP tools, and an exact HTTPS redirect URI allowlisted by Swiggy. Until those are issued and end-to-end tested, `/connectswiggy` remains unavailable.

If approved, configure:

- `SWIGGY_CLIENT_ID`
- `SWIGGY_REDIRECT_URI` — exact callback URL, e.g. `https://YOUR-RENDER-DOMAIN.onrender.com/oauth/swiggy/callback`
- `FERNET_KEY` — keep private and back it up securely

Do not ask users for Swiggy passwords or OTPs. OAuth tokens are encrypted at rest. Users can revoke the locally stored token with `/disconnectswiggy`.

## Zomato and Toing

No unofficial scraping, reverse-engineered private endpoints, credential collection, or bypasses are used. Zomato and Toing are not live integrations in this repository. Add them only after confirming an official, permitted API/MCP route and its terms.

## Commands in the current scaffold

- `/start`, `/help`
- `/connectswiggy`
- `/swiggyaddresses`
- `/swiggysearch <addressId> <restaurant or cuisine>`
- `/swiggycoupons <restaurantId> <addressId>`
- `/swiggyapply <couponCode> <addressId> [cartId]` — only when approved integration is configured; applies to cart, never orders or pays
- `/disconnectswiggy`

## Deployment

The included `render.yaml` describes a paid Render web service with a persistent disk. Deployment is not automatic merely because the files exist. After pushing this repository, create a Render Blueprint and configure the environment variables in Render's dashboard. Do not commit `.env`, bot tokens, OAuth credentials, or encryption keys.

## Security and production checklist

Before inviting public users: confirm provider approval and OAuth behavior; test all provider tool schemas against the live approved service; add a privacy policy, terms, support contact, rate limits, abuse controls, monitoring, backup/restore, and a production database strategy. Never log tokens, authorization codes, or full provider payloads containing personal data.
