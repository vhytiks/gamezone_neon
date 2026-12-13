import aiosqlite
from datetime import date

DB_PATH = "gamezone.db"

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS players (
                user_id INTEGER PRIMARY KEY,
                username TEXT NOT NULL DEFAULT '',
                first_name TEXT NOT NULL DEFAULT 'Игрок',
                coins INTEGER NOT NULL DEFAULT 0,
                xp INTEGER NOT NULL DEFAULT 0,
                games_played INTEGER NOT NULL DEFAULT 0,
                last_daily TEXT NOT NULL DEFAULT ''
            )
        """)
        await db.commit()

async def get_or_create(user):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT OR IGNORE INTO players(user_id, username, first_name)
            VALUES (?, ?, ?)
        """, (user["id"], user.get("username", ""), user.get("first_name", "Игрок")))
        await db.execute("""
            UPDATE players SET username=?, first_name=? WHERE user_id=?
        """, (user.get("username", ""), user.get("first_name", "Игрок"), user["id"]))
        await db.commit()
        async with db.execute("""
            SELECT user_id, username, first_name, coins, xp, games_played, last_daily
            FROM players WHERE user_id=?
        """, (user["id"],)) as cur:
            row = await cur.fetchone()
    return dict(zip(
        ["user_id", "username", "first_name", "coins", "xp", "games_played", "last_daily"], row
    ))

async def claim_daily(user_id):
    today = date.today().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT last_daily FROM players WHERE user_id=?", (user_id,)) as cur:
            row = await cur.fetchone()
        if not row:
            return False
        if row[0] == today:
            return False
        await db.execute("""
            UPDATE players SET coins=coins+25, xp=xp+10, last_daily=?
            WHERE user_id=?
        """, (today, user_id))
        await db.commit()
    return True

async def record_game(user_id, reward):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            UPDATE players SET coins=coins+?, xp=xp+5, games_played=games_played+1
            WHERE user_id=?
        """, (reward, user_id))
        await db.commit()

async def leaderboard(limit=10):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("""
            SELECT first_name, coins, xp FROM players
            ORDER BY xp DESC, coins DESC LIMIT ?
        """, (limit,)) as cur:
            return await cur.fetchall()
