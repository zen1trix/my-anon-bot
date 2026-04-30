import sqlite3
import logging
import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.utils.keyboard import InlineKeyboardBuilder

TOKEN = "8753359087:AAFye7RSNV_Pq8KdZzTg8aAPlDs1dc08RCQ"
BOT_USERNAME = "Anonymouss_Messages1_Bot"  # without @

logging.basicConfig(level=logging.INFO)

# Database setup
conn = sqlite3.connect("anon_bot.db")
cursor = conn.cursor()
cursor.execute(
    """
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        username TEXT
    )
    """
)
conn.commit()

# Temporary state storage for active anonymous sessions
active_targets = {}

bot = Bot(
    token=TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
)
dp = Dispatcher()


def save_user(user_id: int, username: str | None):
    cursor.execute(
        "INSERT OR REPLACE INTO users (user_id, username) VALUES (?, ?)",
        (user_id, username)
    )
    conn.commit()


@dp.message(CommandStart())
async def start_handler(message: Message):
    args = message.text.split(maxsplit=1)
    user = message.from_user
    save_user(user.id, user.username)

    personal_link = f"https://t.me/{BOT_USERNAME}?start={user.id}"

    # Owner opens bot normally
    if len(args) == 1:
        await message.answer(
            f"🔥 <b>Твоя анонимная ссылка:</b>\n\n{personal_link}\n\n"
            f"Отправь её друзьям, и они смогут написать тебе анонимно 💬"
        )
        return

    # Visitor opens someone's link
    target_id = args[1]
    if target_id.isdigit() and int(target_id) != user.id:
        active_targets[user.id] = int(target_id)
        await message.answer(
            "✉️ <b>Напиши сообщение прямо сейчас</b>\n\n"
            "Я сразу и анонимно отправлю его получателю 🚀"
        )
    else:
        await message.answer("⚠️ Неверная ссылка.")


@dp.message(F.text)
async def anonymous_sender(message: Message):
    sender_id = message.from_user.id

    if message.text.startswith("/start"):
        return

    # If user came from personal link
    if sender_id in active_targets:
        target_id = active_targets[sender_id]

        kb = InlineKeyboardBuilder()
        kb.button(text="💬 Ответить", callback_data=f"reply:{sender_id}")
        kb.button(text="✅ Прочитано", callback_data="read")
        kb.adjust(2)

        await bot.send_message(
            target_id,
            f"📩 <b>Новое анонимное сообщение:</b>\n\n{message.text}",
            reply_markup=kb.as_markup()
        )

        await message.answer("✅ Сообщение отправлено мгновенно анонимно ✨")
        del active_targets[sender_id]
        return

    await message.answer("💡 Используй персональную ссылку пользователя для отправки сообщения.")


@dp.callback_query(F.data.startswith("reply:"))
async def reply_handler(callback: CallbackQuery):
    sender_id = int(callback.data.split(":")[1])
    active_targets[callback.from_user.id] = sender_id

    await callback.message.answer(
        "💬 Напиши ответ на это анонимное сообщение, и я сразу отправлю его обратно."
    )
    await callback.answer()


@dp.callback_query(F.data == "read")
async def read_handler(callback: CallbackQuery):
    await callback.answer("Сообщение отмечено как прочитанное ✅", show_alert=False)
    await callback.message.edit_reply_markup(reply_markup=None)


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

