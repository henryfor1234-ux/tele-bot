import time
import httpx
from app.config import SWIGGY_CLIENT_ID
from app.db import get_swiggy_token
from app.security import decrypt_token
from app.swiggy_mcp import call_tool

TOKEN_URL = "https://mcp.swiggy.com/auth/token"

async def exchange_code(code: str, verifier: str, redirect_uri: str):
    if not SWIGGY_CLIENT_ID:
        raise RuntimeError("SWIGGY_CLIENT_ID is not configured.")
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(TOKEN_URL, json={
            "grant_type": "authorization_code",
            "code": code,
            "code_verifier": verifier,
            "client_id": SWIGGY_CLIENT_ID,
            "redirect_uri": redirect_uri,
        })
        response.raise_for_status()
        return response.json()

async def swiggy_call(telegram_id: int, tool_name: str, arguments: dict):
    record = get_swiggy_token(telegram_id)
    if not record:
        raise RuntimeError("Connect your Swiggy account first using /connectswiggy.")
    if int(record["expires_at"]) <= int(time.time()):
        raise RuntimeError("Your Swiggy connection has expired. Please run /connectswiggy again.")
    token = decrypt_token(record["token_ciphertext"])
    return await call_tool(token, tool_name, arguments)
