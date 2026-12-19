import time
import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from app.config import SWIGGY_REDIRECT_URI
from app.db import consume_oauth_state, save_swiggy_token
from app.integrations import exchange_code
from app.security import encrypt_token

web = FastAPI(title="FoodSaver OAuth callback")

@web.get("/health")
async def health():
    return {"status": "ok", "service": "FoodSaver Telegram Bot"}

@web.get("/oauth/swiggy/callback", response_class=HTMLResponse)
async def swiggy_callback(code: str = Query(...), state: str = Query(...)):
    pending = consume_oauth_state(state)
    if not pending:
        raise HTTPException(status_code=400, detail="Invalid or expired OAuth state. Start again in Telegram.")
    try:
        payload = await exchange_code(code, pending["verifier"], SWIGGY_REDIRECT_URI)
        token = payload["access_token"]
        expires_at = int(time.time()) + int(payload.get("expires_in", 432000))
        save_swiggy_token(pending["telegram_id"], encrypt_token(token), expires_at)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Swiggy authorization failed: {str(exc)[:300]}")
    return """<html><body style="font-family:system-ui;max-width:600px;margin:10vh auto;padding:24px">
    <h2>Swiggy connected successfully</h2>
    <p>You can return to Telegram and use /swiggyaddresses.</p>
    <p>FoodSaver does not store your Swiggy password or OTP.</p></body></html>"""
