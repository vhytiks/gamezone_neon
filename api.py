import hashlib
import hmac
import json
import os
import time

from urllib.parse import parse_qsl
from aiohttp import web

from database import get_or_create, claim_daily, leaderboard


BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN environment variable is required")


def validate_init_data(init_data: str):
    if not init_data:
        return None

    try:
        pairs_list = parse_qsl(init_data, keep_blank_values=True)

        # Reject duplicate fields.
        if len(dict(pairs_list)) != len(pairs_list):
            return None

        pairs = dict(pairs_list)
        received_hash = pairs.pop("hash", None)

        if not received_hash:
            return None

        data_check_string = "\n".join(
            f"{key}={value}"
            for key, value in sorted(pairs.items())
        )

        secret_key = hmac.new(
            b"WebAppData",
            BOT_TOKEN.encode(),
            hashlib.sha256
        ).digest()

        calculated_hash = hmac.new(
            secret_key,
            data_check_string.encode(),
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(calculated_hash, received_hash):
            return None

        auth_date = int(pairs.get("auth_date", "0"))
        now = int(time.time())

        if auth_date <= 0 or auth_date > now + 30:
            return None

        if now - auth_date > 86400:
            return None

        user = json.loads(pairs["user"])

        if not isinstance(user, dict) or not user.get("id"):
            return None

        return user

    except (ValueError, KeyError, TypeError):
        return None


@web.middleware
async def auth_middleware(request, handler):
    if request.path.startswith("/api/"):
        init_data = request.headers.get(
            "X-Telegram-Init-Data", ""
        )

        user = validate_init_data(init_data)

        if not user:
            return web.json_response(
                {"error": "Telegram authentication failed"},
                status=401
            )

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

    claimed = await claim_daily(player["user_id"])

    return web.json_response({
        "claimed": claimed,
        "reward": 25 if claimed else 0
    })


async def game_result(request):
    # Rewards are temporarily disabled until each game's
    # result can be verified securely on the server.
    return web.json_response(
        {"error": "Game verification is not configured yet"},
        status=409
    )


async def top(request):
    rows = await leaderboard()

    return web.json_response([
        {
            "name": row[0],
            "coins": row[1],
            "xp": row[2]
        }
        for row in rows
    ])


def create_app(bot=None):
    app = web.Application(
        middlewares=[auth_middleware]
    )

    app.router.add_get("/api/profile", profile)
    app.router.add_post("/api/daily", daily)
    app.router.add_post("/api/game-result", game_result)
    app.router.add_get("/api/leaderboard", top)

    return app
