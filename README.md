# GameZone Neon — Telegram Mini App

## Что внутри
- Telegram-бот на aiogram 3
- Mini App с неоновым интерфейсом
- 4 мини-игры: угадай число, камень-ножницы-бумага, викторина, крестики-нолики
- SQLite-профили, монеты, XP, уровни, ежедневная награда и рейтинг
- Проверка подписи `Telegram.WebApp.initData` на сервере

## Запуск локально
Нужен Python 3.10+ и HTTPS-домен/туннель для Telegram Mini App.

1. Установи зависимости:
   `pip install -r requirements.txt`
2. Создай бота через @BotFather и скопируй токен.
3. Укажи переменные окружения:
   - `BOT_TOKEN` — токен бота
   - `WEBAPP_URL` — HTTPS-адрес, где доступен `static/index.html`
4. Запусти:
   `python bot.py`

Пример для Linux/macOS:
```bash
export BOT_TOKEN="123456:ABC..."
export WEBAPP_URL="https://your-domain.example"
python bot.py
```

Пример для PowerShell:
```powershell
$env:BOT_TOKEN="123456:ABC..."
$env:WEBAPP_URL="https://your-domain.example"
python bot.py
```

Приложение отдаёт страницу с корня сайта `/`, а статические файлы — из `/static/`.
В BotFather настрой Mini App и укажи тот же HTTPS URL.

## Важно
- Не публикуй токен бота и не вставляй его в HTML.
- Для реального запуска нужен HTTPS.
- В этом стартовом шаблоне сервер начисляет фиксированные 5 монет/XP-наград за допустимое завершение раунда, но не проверяет честность каждого игрового результата. Перед публичным запуском добавь серверную проверку игровых сессий, ограничения частоты запросов и защиту от повторной отправки результата.
- `gamezone.db` создаётся автоматически рядом с `bot.py`.
