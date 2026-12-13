import hashlib
import hmac
import json
import os
from urllib.parse import parse_qsl
from aiohttp import web
from database import get_or_create, claim_daily, record_game, leaderboard

BOT_TOKEN = os.getenv("BOT_TOKEN", "PASTE_YOUR_BOT_TOKEN")

def validate_init_data(init_data: str):
    """Validate Telegram Mini App initData. Never trust user data sent by the browser."""
    if not init_data:
        return None
    try:
        pairs = dict(parse_qsl(init_data, keep_blank_values=True))
        received_hash = pairs.pop("hash", None)
        if not received_hash:
            return None
        data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
        secret_key = hmac.new(
            b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256
        ).digest()
        calculated = hmac.new(
            secret_key, data_check_string.encode(), hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(calculated, received_hash):
            return None
        user_data = json.loads(pairs["user"])
        # Reject old initData (more than 24 hours).
        import time
        auth_date = int(pairs.get("auth_date", "0"))
        if auth_date < int(time.time()) - 86400:
            return None
        return user_data
    except (ValueError, KeyError, TypeError, json.JSONDecodeError):
        return None

@web.middleware
async def auth_middleware(request, handler):
    if request.path.startswith("/api/"):
        init_data = request.headers.get("X-Telegram-Init-Data", "")
        user = validate_init_data(init_data)
        if not user:
            return web.json_response({"error": "Telegram authentication failed"}, status=401)
        request["tg_user"] = user
    return await handler(request)

async def profile(request):
    player = await get_or_create(request["tg_user"])
    player["level"] = player["xp"] // 100 + 1
    player["xp_to_next"] = 100 - player["xp"] % 100
    return web.json_response(player)

async def daily(request):
    user = request["tg_user"]
    player = await get_or_create(user)
    ok = await claim_daily(player["user_id"])
    return web.json_response({"claimed": ok, "reward": 25 if ok else 0})

async def game_result(request):
    """Small demo reward endpoint; production games should verify outcomes server-side."""
    user = request["tg_user"]
    data = await request.json()
    game = data.get("game")
    allowed = {"number", "quiz", "rps", "ttt"}
    if game not in allowed:
        return web.json_response({"error": "Unknown game"}, status=400)
    # Fixed reward per completed round, rather than accepting a client-supplied amount.
    await get_or_create(user)
    await record_game(user["id"], 5)
    return web.json_response({"ok": True, "reward": 5})

async def top(request):
    rows = await leaderboard()
    return web.json_response([
        {"name": row[0], "coins": row[1], "xp": row[2]} for row in rows
    ])

def create_app(bot):
    app = web.Application(middlewares=[auth_middleware])
    app.router.add_get("/api/profile", profile)
    app.router.add_post("/api/daily", daily)
    app.router.add_post("/api/game-result", game_result)
    app.router.add_get("/api/leaderboard", top)
    return app
