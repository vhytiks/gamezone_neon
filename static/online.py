import secrets
import string
from aiohttp import web

rooms = {}


def new_code():
    alphabet = string.ascii_uppercase + string.digits
    while True:
        code = "".join(secrets.choice(alphabet) for _ in range(6))
        if code not in rooms:
            return code


def player_name(user):
    return user.get("first_name") or "Игрок"


def public_room(room, user_id):
    return {
        "code": room["code"],
        "players": [
            {
                "name": p["name"],
                "you": p["id"] == user_id
            }
            for p in room["players"]
        ],
        "ready": len(room["players"]) == 2,
        "round": room["round"],
        "result": room["result"]
    }


async def create_room(request):
    user = request["tg_user"]
    user_id = user["id"]

    # One active room per player in this prototype.
    for room in rooms.values():
        if any(p["id"] == user_id for p in room["players"]):
            return web.json_response(
                {"error": "У тебя уже есть комната"},
                status=409
            )

    code = new_code()

    rooms[code] = {
        "code": code,
        "players": [{
            "id": user_id,
            "name": player_name(user),
            "move": None
        }],
        "round": 1,
        "result": None
    }

    return web.json_response({
        "ok": True,
        "room": public_room(rooms[code], user_id)
    })


async def join_room(request):
    user = request["tg_user"]

    try:
        data = await request.json()
    except Exception:
        return web.json_response({"error": "Неверный запрос"}, status=400)

    code = str(data.get("code", "")).strip().upper()
    room = rooms.get(code)

    if not room:
        return web.json_response({"error": "Комната не найдена"}, status=404)

    user_id = user["id"]

    if any(p["id"] == user_id for p in room["players"]):
        return web.json_response({
            "ok": True,
            "room": public_room(room, user_id)
        })

    if len(room["players"]) >= 2:
        return web.json_response({"error": "Комната заполнена"}, status=409)

    room["players"].append({
        "id": user_id,
        "name": player_name(user),
        "move": None
    })

    return web.json_response({
        "ok": True,
        "room": public_room(room, user_id)
    })


async def room_status(request):
    user_id = request["tg_user"]["id"]
    code = request.match_info["code"].upper()
    room = rooms.get(code)

    if not room:
        return web.json_response({"error": "Комната не найдена"}, status=404)

    if not any(p["id"] == user_id for p in room["players"]):
        return web.json_response({"error": "Нет доступа"}, status=403)

    result = public_room(room, user_id)
    result["moves_submitted"] = sum(
        p["move"] is not None for p in room["players"]
    )

    return web.json_response(result)


async def make_move(request):
    user_id = request["tg_user"]["id"]
    code = request.match_info["code"].upper()

    try:
        data = await request.json()
    except Exception:
        return web.json_response({"error": "Неверный запрос"}, status=400)

    move = data.get("move")
    if move not in ("rock", "paper", "scissors"):
        return web.json_response({"error": "Неверный ход"}, status=400)

    room = rooms.get(code)

    if not room:
        return web.json_response({"error": "Комната не найдена"}, status=404)

    player = next(
        (p for p in room["players"] if p["id"] == user_id),
        None
    )

    if not player:
        return web.json_response({"error": "Нет доступа"}, status=403)

    if len(room["players"]) != 2:
        return web.json_response({"error": "Ожидаем второго игрока"}, status=409)

    if room["result"] is not None:
        return web.json_response({"error": "Раунд уже завершён"}, status=409)

    if player["move"] is not None:
        return web.json_response({"error": "Ты уже сделал ход"}, status=409)

    player["move"] = move

    if all(p["move"] is not None for p in room["players"]):
        a, b = room["players"]
        x, y = a["move"], b["move"]

        if x == y:
            winner = "draw"
        elif (x, y) in (
            ("rock", "scissors"),
            ("scissors", "paper"),
            ("paper", "rock")
        ):
            winner = a["id"]
        else:
            winner = b["id"]

        room["result"] = {
            "winner": winner,
            "moves": {
                str(a["id"]): x,
                str(b["id"]): y
            }
        }

    return web.json_response({
        "ok": True,
        "waiting": room["result"] is None
    })


def register_online_routes(app):
    app.router.add_post("/api/online/create", create_room)
    app.router.add_post("/api/online/join", join_room)
    app.router.add_get("/api/online/room/{code}", room_status)
    app.router.add_post("/api/online/room/{code}/move", make_move)
