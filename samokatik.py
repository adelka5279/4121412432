import os, subprocess, sys, asyncio, time

# --- АВТО-УСТАНОВКА ---
try:
    import aiogram, aiosqlite
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "aiogram", "aiosqlite"])

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import ChatPermissions
from aiogram.exceptions import TelegramBadRequest

# --- КОНФИГУРАЦИЯ ---
TOKEN = "8395832887:AAGnxdiCufLIMNpMjuLvUyp82UeZhi1azas"
DB_PATH = "database.db"

bot = Bot(token=TOKEN)
dp = Dispatcher()

# ТВОИ ПРАВИЛА
RULES = """
**Правила группы:** **ЗАПРЕЩЕНО**
1.1 - спамить (карается варном)
1.2 - отметка модераторов в чате (варн)
1.3 - скам (карается баном)
1.4 - попрошайничество (мут 15 мин)
1.5 - реклама (варн)
1.6 - 18+ контент (бан)
1.7 - нельзя доверять верберу (мы вас найдем)
1.8 - оскорбление близких (мут 1 час)
1.9 - подделка модераторов (бан)
2.1 - кража постов (БАН)
2.2 - накрутка тгк (БАН)
2.3 - угрозы (мут 30 мин)
2.4 - оск йорков (бан + докс + осинт + деанон)
2.5 - любить нрдема (бан + докс)
"""

# --- БАЗА ДАННЫХ ---
async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("CREATE TABLE IF NOT EXISTS users (user_id TEXT PRIMARY KEY, warns INTEGER DEFAULT 0)")
        await db.commit()

async def is_admin(msg: types.Message):
    try:
        member = await bot.get_chat_member(msg.chat.id, msg.from_user.id)
        return member.status in ["administrator", "creator"]
    except: return False

# --- КОМАНДЫ ---

@dp.message(Command("rules"))
async def rules_cmd(msg: types.Message):
    await msg.answer(RULES, parse_mode="Markdown")

@dp.message(Command("mute"))
async def mute_cmd(msg: types.Message):
    if not await is_admin(msg): return
    
    args = msg.text.split()
    mute_time = 15  # Время по умолчанию в минутах
    uid = None

    # Проверка: есть ли число в команде (например /mute 60)
    for arg in args:
        if arg.isdigit():
            mute_time = int(arg)
            break

    # Получаем ID (через реплай или аргумент)
    if msg.reply_to_message:
        uid = msg.reply_to_message.from_user.id
    elif len(args) > 1:
        t = args[1].replace("@", "")
        if t.isdigit(): uid = int(t)

    if not uid:
        await msg.answer("❌ Кого мутим? Ответь на сообщение или напиши ID.")
        return

    try:
        until = int(time.time()) + (mute_time * 60)
        await bot.restrict_chat_member(
            msg.chat.id, uid, 
            permissions=ChatPermissions(can_send_messages=False), 
            until_date=until
        )
        await msg.answer(f"🤐 Пользователь {uid} замучен на **{mute_time}** мин.")
    except TelegramBadRequest as e:
        if "not enough rights" in str(e):
            await msg.answer("❌ Дай боту права 'Блокировка участников'!")
        else:
            await msg.answer(f"❌ Ошибка: {e}")

@dp.message(Command("unmute"))
async def unmute_cmd(msg: types.Message):
    if not await is_admin(msg): return
    uid = msg.reply_to_message.from_user.id if msg.reply_to_message else None
    if not uid and len(msg.text.split()) > 1:
        t = msg.text.split()[1].replace("@", "")
        if t.isdigit(): uid = int(t)
    
    if not uid: return
    try:
        await bot.restrict_chat_member(
            msg.chat.id, uid, 
            permissions=ChatPermissions(
                can_send_messages=True, 
                can_send_media_messages=True, 
                can_send_other_messages=True,
                can_add_web_page_previews=True
            )
        )
        await msg.answer(f"🔊 Мут снят для {uid}")
    except: await msg.answer("❌ Не удалось снять мут.")

@dp.message(Command("warn"))
async def warn_cmd(msg: types.Message):
    if not await is_admin(msg): return
    uid = msg.reply_to_message.from_user.id if msg.reply_to_message else None
    if not uid and len(msg.text.split()) > 1:
        t = msg.text.split()[1].replace("@", "")
        if t.isdigit(): uid = int(t)
    
    if not uid: return
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT warns FROM users WHERE user_id = ?", (str(uid),)) as c:
            row = await c.fetchone()
            count = (row[0] if row else 0) + 1
        await db.execute("INSERT OR REPLACE INTO users (user_id, warns) VALUES (?, ?)", (str(uid), count))
        await db.commit()

    if count >= 3:
        try:
            await bot.ban_chat_member(msg.chat.id, uid)
            await msg.answer(f"🔨 3/3 варна. Пользователь {uid} забанен.")
        except: await msg.answer("❌ Дай права на бан!")
    else:
        await msg.answer(f"⚠️ Варн выдан! Счет: {count}/3")

@dp.message(Command("unwarn"))
async def unwarn_cmd(msg: types.Message):
    if not await is_admin(msg): return
    uid = msg.reply_to_message.from_user.id if msg.reply_to_message else None
    if uid:
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("INSERT OR REPLACE INTO users (user_id, warns) VALUES (?, 0)", (str(uid),))
            await db.commit()
        await msg.answer(f"🛡 Варны сброшены для {uid}.")

@dp.message(Command("ban"))
async def ban_cmd(msg: types.Message):
    if not await is_admin(msg): return
    uid = msg.reply_to_message.from_user.id if msg.reply_to_message else None
    if not uid: return
    try:
        await bot.ban_chat_member(msg.chat.id, uid)
        await msg.answer(f"🔨 Бан для {uid}")
    except: await msg.answer("❌ Ошибка при бане.")

async def main():
    await init_db()
    print("🚀 БОТ ЗАПУЩЕН")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())