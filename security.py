import base64
import hashlib
import secrets
import time
from cryptography.fernet import Fernet, InvalidToken
from app.config import FERNET_KEY

def _fernet():
    if not FERNET_KEY:
        raise RuntimeError("FERNET_KEY is not configured.")
    return Fernet(FERNET_KEY.encode())

def encrypt_token(token: str) -> str:
    return _fernet().encrypt(token.encode()).decode()

def decrypt_token(ciphertext: str) -> str:
    return _fernet().decrypt(ciphertext.encode()).decode()

def new_pkce():
    verifier = secrets.token_urlsafe(48)
    digest = hashlib.sha256(verifier.encode()).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode()
    return verifier, challenge

def new_state():
    return secrets.token_urlsafe(32)

def now_ts():
    return int(time.time())
