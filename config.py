import os

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_IDS = {int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip().isdigit()}
SWIGGY_CLIENT_ID = os.getenv("SWIGGY_CLIENT_ID", "").strip()
SWIGGY_REDIRECT_URI = os.getenv("SWIGGY_REDIRECT_URI", "").strip()
FERNET_KEY = os.getenv("FERNET_KEY", "").strip()
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
DB_PATH = os.getenv("DB_PATH", "/var/data/foodsaver.sqlite3")
PORT = int(os.getenv("PORT", "10000"))
