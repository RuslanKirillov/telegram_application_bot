from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove,
    InlineKeyboardMarkup, InlineKeyboardButton,
)
from database.db import db
from database.models import Application, User
from config import config
from sqlalchemy import select
from aiogram import Bot
from settings_manager import get_setting
from language_manager import t, get_user_lang, set_user_lang

client_router = Router()
bot = Bot(token=config.BOT_TOKEN)

# Русское приветствие по умолчанию (из прежней версии)
_DEFAULT_RU_GREETING = "Добро пожаловать! Пожалуйста, поделитесь вашим номером телефона, нажав кнопку ниже:"


class ApplicationForm(StatesGroup):
    waiting_for_phone = State()


def _lang_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang_ru"),
        InlineKeyboardButton(text="🇬🇧 English", callback_data="lang_en"),
    ]])


async def _register_user_if_needed(message: types.Message):
    async with db.async_session() as session:
        result = await session.execute(select(User).where(User.user_id == message.from_user.id))
        if not result.scalars().first():
            session.add(User(
                user_id=message.from_user.id,
                username=message.from_user.username,
                first_name=message.from_user.first_name,
                last_name=message.from_user.last_name,
            ))
            await session.commit()


async def _show_welcome(chat_id: int, from_user: types.User, lang: str, state: FSMContext):
    if from_user.id in config.ADMIN_IDS:
        await bot.send_message(chat_id, t("admin_welcome", lang))
        return

    if from_user.id != config.MAIN_ADMIN_ID:
        try:
            await bot.send_message(
                chat_id=config.MAIN_ADMIN_ID,
                text=f"👤 Пользователь @{from_user.username or from_user.id} "
                     f"({from_user.first_name}) начал работу с ботом.",
            )
        except Exception as e:
            print(f"Не удалось отправить уведомление админу {config.MAIN_ADMIN_ID}: {e}")

    # Используем кастомное приветствие из настроек, если оно не равно старому дефолту.
    # Иначе показываем приветствие на языке пользователя.
    custom_greeting = get_setting("greeting_message")
    if custom_greeting and custom_greeting != _DEFAULT_RU_GREETING:
        greeting = custom_greeting
    else:
        greeting = t("welcome", lang)

    keyboard = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=t("share_phone_button", lang), request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )
    await bot.send_message(chat_id, greeting, reply_markup=keyboard)
    await state.set_state(ApplicationForm.waiting_for_phone)


@client_router.message(Command("start"))
async def start(message: types.Message, state: FSMContext):
    await _register_user_if_needed(message)
    lang = get_user_lang(message.from_user.id)
    if not lang:
        await message.answer(t("select_language", "ru"), reply_markup=_lang_keyboard())
        return
    await _show_welcome(message.chat.id, message.from_user, lang, state)


@client_router.message(Command("language"))
async def change_language_command(message: types.Message):
    await message.answer(t("select_language", "ru"), reply_markup=_lang_keyboard())


@client_router.callback_query(F.data.startswith("lang_"))
async def set_language_callback(callback: types.CallbackQuery, state: FSMContext):
    lang = callback.data.split("_")[1]
    set_user_lang(callback.from_user.id, lang)
    await callback.message.delete()
    await callback.answer(t("language_changed", lang))
    await _show_welcome(callback.message.chat.id, callback.from_user, lang, state)


@client_router.message(ApplicationForm.waiting_for_phone, F.contact)
async def process_phone_contact(message: types.Message, state: FSMContext):
    lang = get_user_lang(message.from_user.id) or "ru"
    phone = message.contact.phone_number

    async with db.async_session() as session:
        new_application = Application(
            user_id=message.from_user.id,
            username=message.from_user.username,
            first_name=message.from_user.first_name,
            phone_number=phone,
        )
        session.add(new_application)
        await session.commit()
        application_id = new_application.id

    await message.answer(
        t("application_accepted", lang, application_id=application_id),
        reply_markup=ReplyKeyboardRemove(),
    )

    for admin_id in config.ADMIN_IDS:
        try:
            await bot.send_message(
                chat_id=admin_id,
                text=f"📄 Новая заявка №{application_id}\n"
                     f"👤 Имя: {message.from_user.first_name}\n"
                     f"📞 Телефон: {phone}\n"
                     f"🆔 ID пользователя: {message.from_user.id}\n\n"
                     f"Для обработки используйте /admin",
            )
        except Exception as e:
            print(f"Не удалось отправить сообщение админу {admin_id}: {e}")

    await state.clear()


@client_router.message(ApplicationForm.waiting_for_phone)
async def process_phone_text(message: types.Message, state: FSMContext):
    lang = get_user_lang(message.from_user.id) or "ru"
    phone = message.text.strip()
    if not phone:
        await message.answer(t("invalid_phone", lang))
        return

    async with db.async_session() as session:
        new_application = Application(
            user_id=message.from_user.id,
            username=message.from_user.username,
            first_name=message.from_user.first_name,
            phone_number=phone,
        )
        session.add(new_application)
        await session.commit()
        application_id = new_application.id

    await message.answer(
        t("application_accepted", lang, application_id=application_id),
        reply_markup=ReplyKeyboardRemove(),
    )

    for admin_id in config.ADMIN_IDS:
        try:
            await bot.send_message(
                chat_id=admin_id,
                text=f"📄 Новая заявка №{application_id}\n"
                     f"👤 Имя: {message.from_user.first_name}\n"
                     f"📞 Телефон: {phone}\n"
                     f"🆔 ID пользователя: {message.from_user.id}\n\n"
                     f"Для обработки используйте /admin",
            )
        except Exception as e:
            print(f"Не удалось отправить сообщение админу {admin_id}: {e}")

    await state.clear()
