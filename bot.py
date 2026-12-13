import asyncio
import os
from pathlib import Path

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message, WebAppInfo
from aiogram.utils.keyboard import InlineKeyboardBuilder

from database import init_db
from api import create_app


TOKEN = os.getenv("BOT_TOKEN")
WEBAPP_URL = os.getenv("WEBAPP_URL")
PORT = int(os.getenv("PORT", "8080"))

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

if not TOKEN:
    raise RuntimeError("BOT_TOKEN is required")

if not WEBAPP_URL or not WEBAPP_URL.startswith("https://"):
    raise RuntimeError("WEBAPP_URL must be an HTTPS address")

bot = Bot(token=TOKEN)
dp = Dispatcher()


@dp.message(CommandStart())
async def start(message: Message):
    keyboard = InlineKeyboardBuilder()

    keyboard.button(
        text="🎮 Открыть GameZone",
        web_app=WebAppInfo(url=WEBAPP_URL)
    )

    await message.answer(
        "Добро пожаловать в GameZone Neon!",
        reply_markup=keyboard.as_markup()
    )


async def main():
    await init_db()

    app = create_app(bot)

    async def index(request):
        return web.FileResponse(STATIC_DIR / "index.html")

    app.router.add_get("/", index)
    app.router.add_static(
        "/static/",
        path=STATIC_DIR,
        show_index=False
    )
    app.router.add_get(
        "/health",
        lambda request: web.json_response({"ok": True})
    )

    runner = web.AppRunner(app)
    await runner.setup()

    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()

    print(f"GameZone Neon started on port {PORT}")

    try:
        await dp.start_polling(bot)
    finally:
        await runner.cleanup()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
