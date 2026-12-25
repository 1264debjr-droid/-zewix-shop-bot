import asyncio
import json
import os
import sqlite3
from datetime import datetime
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton,
    WebAppInfo,
)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.environ.get("ADMIN_ID", "").strip() or 0)
# На Railway RAILWAY_VOLUME_MOUNT_PATH задаётся сам, когда к сервису подключён volume.
DB_PATH = os.path.join(os.environ.get("RAILWAY_VOLUME_MOUNT_PATH", "."), "shop.db")
WEBAPP_URL = "https://1264debjr-droid.github.io/-zewix-shop-webapp/"
MANAGER_URL = "https://t.me/Zewix0"

if not BOT_TOKEN:
    raise SystemExit("Не задана переменная окружения BOT_TOKEN")

conn = sqlite3.connect(DB_PATH)
conn.execute(
    """
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        code TEXT NOT NULL,
        total INTEGER NOT NULL,
        items_json TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """
)
conn.commit()


def format_item(item: dict) -> str:
    color = item.get("color") or "Без цвета"
    variant = item.get("variant") or item.get("size") or "без размера"
    return f"  - {item.get('name', 'Товар')} · {color} ({variant}) × {item['qty']}"


def main_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Открыть витрину", web_app=WebAppInfo(url=WEBAPP_URL))],
            [KeyboardButton(text="Мои заказы"), KeyboardButton(text="Мои бонусы")],
            [KeyboardButton(text="Связаться с менеджером")],
        ],
        resize_keyboard=True,
    )


dp = Dispatcher()


@dp.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(
        "ZEWIX | SHOP | MODE.PL\nВыбирай вещи в витрине или смотри заказы ниже.",
        reply_markup=main_kb(),
    )


@dp.message(F.text == "Мои бонусы")
async def my_bonuses(message: Message) -> None:
    await message.answer("На счету: 20 zł (кэшбэк до 10%, доставка InPost от 150 zł бесплатно).")


@dp.message(F.text == "Связаться с менеджером")
async def manager_contact(message: Message) -> None:
    await message.answer(f"Менеджер: {MANAGER_URL}")


@dp.message(F.text == "Мои заказы")
async def my_orders(message: Message) -> None:
    rows = conn.execute(
        "SELECT code, total, created_at FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT 10",
        (message.from_user.id,),
    ).fetchall()
    if not rows:
        await message.answer("Заказов пока нет.")
        return
    lines = [f"• {code} — {total} zł ({dt})" for code, total, dt in rows]
    await message.answer("Мои заказы:\n" + "\n".join(lines))


@dp.message(F.web_app_data)
async def handle_webapp_order(message: Message, bot: Bot) -> None:
    data = json.loads(message.web_app_data.data)
    items = data.get("items", [])
    if not items:
        return
    items_sum = sum(int(x["price"]) * int(x["qty"]) for x in items)
    delivery = 0 if items_sum >= 150 else 17
    total = items_sum + delivery

    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM orders")
    num = 1001 + cur.fetchone()[0]
    code = f"ZW-{num}"
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    cur.execute(
        "INSERT INTO orders (user_id, code, total, items_json, created_at) VALUES (?, ?, ?, ?, ?)",
        (message.from_user.id, code, total, json.dumps(items, ensure_ascii=False), now),
    )
    conn.commit()

    items_text = "\n".join(format_item(x) for x in items)
    await message.answer(
        f"Заказ {code} оформлен — {total} zł (доставка InPost: {delivery} zł)\n{items_text}",
        reply_markup=main_kb(),
    )

    if ADMIN_ID:
        user_tag = f"@{message.from_user.username}" if message.from_user.username else str(message.from_user.id)
        await bot.send_message(
            ADMIN_ID,
            f"Новый заказ {code} от {user_tag}\nИтого: {total} zł\n{items_text}",
        )


async def main() -> None:
    bot = Bot(token=BOT_TOKEN)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
