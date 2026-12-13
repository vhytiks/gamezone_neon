import asyncio
import os
from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message, WebAppInfo
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

TOKEN = os.getenv("BOT_TOKEN", "PASTE_YOUR_BOT_TOKEN")
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://YOUR-DOMAIN.example")
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8080"))

if TOKEN == "PASTE_YOUR_BOT_TOKEN":
    raise RuntimeError("Set BOT_TOKEN environment variable first.")
if not WEBAPP_URL.startswith("https://"):
    raise RuntimeError("WEBAPP_URL must be an HTTPS address.")

bot = Bot(TOKEN)
dp = Dispatcher()

@dp.message(CommandStart())
async def start(message: Message):
    kb = InlineKeyboardBuilder()
    kb.button(text="🎮 Открыть GameZone", web_app=WebAppInfo(url=WEBAPP_URL))
    await message.answer(
        "🌌 Добро пожаловать в GameZone Neon!\n\n"
        "Играй, зарабатывай монеты и открывай достижения.",
        reply_markup=kb.as_markup()
    )

async def main():
    from database import init_db
    from api import create_app

    await init_db()
    app = create_app(bot)
    app["bot"] = bot
    app["dp"] = dp
    app.router.add_get("/", lambda request: web.FileResponse("static/index.html"))
    app.router.add_static("/static/", path="static", name="static")
    app.router.add_get("/health", lambda request: web.json_response({"ok": True}))

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, HOST, PORT)
    await site.start()
    print(f"GameZone server listening on {HOST}:{PORT}")
    try:
        await asyncio.Event().wait()
    finally:
        await runner.cleanup()
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())
