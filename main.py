import asyncio
import logging
import uvicorn
from app.config import PORT
from app.db import init_db
from app.bot import build_application
from app.web import web

async def main():
    logging.basicConfig(level=logging.INFO)
    init_db()
    bot_app = build_application()
    await bot_app.initialize()
    await bot_app.start()
    await bot_app.updater.start_polling(drop_pending_updates=True)
    server = uvicorn.Server(uvicorn.Config(web, host="0.0.0.0", port=PORT, log_level="info"))
    try:
        await server.serve()
    finally:
        await bot_app.updater.stop()
        await bot_app.stop()
        await bot_app.shutdown()

if __name__ == "__main__":
    asyncio.run(main())
