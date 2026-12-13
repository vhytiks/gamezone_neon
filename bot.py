import asyncio
import os
from pathlib import Path

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message, WebAppInfo
from aiogram.utils.keyboard import InlineKeyboardBuilder

TOKEN = os.getenv("BOT_TOKEN")
WEBAPP_URL = os.getenv("WEBAPP_URL")
HOST = "0.0.0.0"
PORT = int(os.getenv("PORT", "8080"))

if not TOKEN:
    raise RuntimeError("Set BOT_TOKEN environment variable")

if not WEBAPP_URL or not WEBAPP_URL.startswith("https://"):
    raise RuntimeError("Set WEBAPP_URL to your HTTPS address")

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
    from database import init_db

    await init_db()

    app = web.Application()
    app.router.add_get(
        "/",
        lambda request: web.FileResponse("static/index.html")
    )
    app.router.add_static("/static/", path="static", show_index=False)
    app.router.add_get("/health", lambda request: web.json_response({"ok": True}))

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, HOST, PORT)
    await site.start()

    polling_task = asyncio.create_task(dp.start_polling(bot))

    print(f"GameZone Neon server started on port {PORT}")

    try:
        await polling_task
    finally:
        polling_task.cancel()
        await runner.cleanup()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
