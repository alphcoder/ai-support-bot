import asyncio
import logging
from os import getenv

from aiogram import Bot, Dispatcher, Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart, Command
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv

from ai_engine import AIEngine
from db import Database

load_dotenv()

BOT_TOKEN = getenv("BOT_TOKEN")
OPENAI_API_KEY = getenv("OPENAI_API_KEY")
N8N_WEBHOOK_URL = getenv("N8N_WEBHOOK_URL", "")
SYSTEM_PROMPT = getenv(
    "SYSTEM_PROMPT",
    "Ты — AI-ассистент технической поддержки компании. "
    "Отвечай кратко, вежливо и по делу. Если не знаешь ответ — "
    "предложи связаться с живым оператором.",
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = Router()
db = Database()
ai = AIEngine(api_key=OPENAI_API_KEY, system_prompt=SYSTEM_PROMPT)


@router.message(CommandStart())
async def cmd_start(message: Message):
    kb = InlineKeyboardBuilder()
    kb.button(text="💬 Задать вопрос", callback_data="ask")
    kb.button(text="📋 Частые вопросы", callback_data="faq")
    kb.button(text="👤 Оператор", callback_data="operator")
    kb.adjust(1)

    await message.answer(
        "<b>Добро пожаловать в техподдержку!</b>\n\n"
        "Я AI-ассистент, помогу разобраться с вашим вопросом.\n"
        "Просто напишите сообщение — и я отвечу.",
        reply_markup=kb.as_markup(),
    )


@router.message(Command("clear"))
async def cmd_clear(message: Message):
    db.clear_history(message.from_user.id)
    await message.answer("🗑 История диалога очищена.")


@router.message(Command("stats"))
async def cmd_stats(message: Message):
    stats = db.get_user_stats(message.from_user.id)
    await message.answer(
        f"📊 <b>Статистика</b>\n"
        f"Сообщений: {stats['messages']}\n"
        f"Диалогов: {stats['sessions']}",
    )


FAQ_ITEMS = {
    "faq_hours": ("🕐 Часы работы", "Поддержка работает 24/7. AI-ассистент всегда на связи, "
                  "живые операторы доступны Пн-Пт 9:00–18:00 МСК."),
    "faq_payment": ("💳 Оплата", "Мы принимаем банковские карты, СБП и электронные кошельки. "
                    "Оплата списывается после подтверждения заказа."),
    "faq_delivery": ("🚚 Доставка", "Доставка по России — 2-5 рабочих дней. "
                     "Трек-номер отправляем сразу после отправки."),
}


@router.callback_query(F.data == "faq")
async def cb_faq(callback: CallbackQuery):
    kb = InlineKeyboardBuilder()
    for key, (title, _) in FAQ_ITEMS.items():
        kb.button(text=title, callback_data=key)
    kb.button(text="⬅️ Назад", callback_data="back")
    kb.adjust(1)
    await callback.message.edit_text("📋 <b>Частые вопросы:</b>", reply_markup=kb.as_markup())
    await callback.answer()


@router.callback_query(F.data.startswith("faq_"))
async def cb_faq_item(callback: CallbackQuery):
    item = FAQ_ITEMS.get(callback.data)
    if item:
        kb = InlineKeyboardBuilder()
        kb.button(text="⬅️ К списку", callback_data="faq")
        await callback.message.edit_text(
            f"<b>{item[0]}</b>\n\n{item[1]}",
            reply_markup=kb.as_markup(),
        )
    await callback.answer()


@router.callback_query(F.data == "operator")
async def cb_operator(callback: CallbackQuery):
    await callback.message.edit_text(
        "👤 <b>Связь с оператором</b>\n\n"
        "Напишите в чат @your_support_account или позвоните: +7 (XXX) XXX-XX-XX\n"
        "Операторы доступны Пн-Пт 9:00–18:00 МСК."
    )
    await callback.answer()


@router.callback_query(F.data.in_({"ask", "back"}))
async def cb_ask(callback: CallbackQuery):
    await callback.message.edit_text(
        "💬 Просто напишите ваш вопрос в чат — я постараюсь помочь!"
    )
    await callback.answer()


@router.message(F.text)
async def handle_message(message: Message):
    user_id = message.from_user.id

    await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")

    history = db.get_history(user_id, limit=10)
    response = await ai.get_response(message.text, history)

    db.save_message(user_id, "user", message.text)
    db.save_message(user_id, "assistant", response)

    if N8N_WEBHOOK_URL:
        await ai.notify_n8n(
            N8N_WEBHOOK_URL,
            user_id=user_id,
            username=message.from_user.username or "",
            question=message.text,
            answer=response,
        )

    kb = InlineKeyboardBuilder()
    kb.button(text="👍", callback_data="rate_good")
    kb.button(text="👎", callback_data="rate_bad")
    kb.adjust(2)

    await message.answer(response, reply_markup=kb.as_markup())


@router.callback_query(F.data.startswith("rate_"))
async def cb_rate(callback: CallbackQuery):
    rating = "positive" if callback.data == "rate_good" else "negative"
    db.save_rating(callback.from_user.id, rating)
    await callback.answer(f"Спасибо за оценку! ({'👍' if rating == 'positive' else '👎'})")


async def main():
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()
    dp.include_router(router)

    logger.info("Bot started")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
