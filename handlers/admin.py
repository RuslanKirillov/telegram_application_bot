from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from datetime import datetime

from database.db import db
from database.models import Application, User
from sqlalchemy import select, update
from services.logger import log_admin_action
from config import config
from settings_manager import get_setting, set_setting
from language_manager import t, get_user_lang, set_user_lang

admin_router = Router()

# Все возможные тексты кнопок (RU + EN) для фильтров
BTN_ACTIVE_APPS    = ["Активные заявки",                    "Active applications"]
BTN_CLOSED_APPS    = ["Закрытые заявки",                    "Closed applications"]
BTN_STATISTICS     = ["Статистика",                         "Statistics"]
BTN_SETTINGS       = ["Настройки",                         "Settings"]
BTN_USER_LIST      = ["1. Получить список пользователей",   "1. Get user list"]
BTN_BACK_TO_MENU   = ["2. Назад в меню",                   "2. Back to menu"]
BTN_BACK_TO_ADMIN  = ["Назад в панель администратора",      "Back to admin panel"]
BTN_ADD_ADMIN      = ["Добавить администратора",            "Add administrator"]
BTN_CHANGE_GREETING= ["Изменить приветственное сообщение",  "Change welcome message"]
BTN_CHANGE_LANG    = ["Сменить язык",                      "Change language"]


class SettingsStates(StatesGroup):
    waiting_for_greeting = State()


def _lang(user_id: int) -> str:
    return get_user_lang(user_id) or "ru"


@admin_router.message(Command("admin"))
async def admin_panel(message: types.Message):
    if message.from_user.id not in config.ADMIN_IDS:
        await message.answer(t("no_access", _lang(message.from_user.id)))
        return

    lang = _lang(message.from_user.id)
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=t("btn_active_apps", lang)), KeyboardButton(text=t("btn_closed_apps", lang))],
            [KeyboardButton(text=t("btn_statistics", lang))],
            [KeyboardButton(text=t("btn_settings", lang))],
        ],
        resize_keyboard=True
    )
    await message.answer(t("admin_panel_title", lang), reply_markup=keyboard)


@admin_router.message(F.text.in_(BTN_ACTIVE_APPS))
async def show_active_applications(message: types.Message):
    if message.from_user.id not in config.ADMIN_IDS:
        await message.answer(t("no_access", _lang(message.from_user.id)))
        return

    lang = _lang(message.from_user.id)
    async with db.async_session() as session:
        result = await session.execute(
            select(Application).where(Application.is_active == True))
        applications = result.scalars().all()

    if not applications:
        await message.answer(t("no_active_apps", lang))
        return

    for app in applications:
        status = (
            t("status_not_taken", lang)
            if not app.admin_id
            else t("status_in_progress", lang, admin_id=app.admin_id)
        )
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=t("btn_take_app", lang), callback_data=f"take_{app.id}")] if not app.admin_id else [],
            [InlineKeyboardButton(text=t("btn_close_app", lang), callback_data=f"close_{app.id}")]
        ])
        await message.answer(
            t("app_card_active", lang,
              app_id=app.id, first_name=app.first_name,
              phone=app.phone_number, created_at=app.created_at, status=status),
            reply_markup=keyboard
        )


@admin_router.message(F.text.in_(BTN_CLOSED_APPS))
async def show_closed_applications(message: types.Message):
    if message.from_user.id not in config.ADMIN_IDS:
        await message.answer(t("no_access", _lang(message.from_user.id)))
        return

    lang = _lang(message.from_user.id)
    async with db.async_session() as session:
        result = await session.execute(
            select(Application)
            .where(Application.is_active == False)
            .order_by(Application.closed_at.desc())
        )
        applications = result.scalars().all()

    if not applications:
        await message.answer(t("no_closed_apps", lang))
        return

    app_lines = []
    for app in applications:
        app_lines.append(
            t("app_card_closed", lang,
              app_id=app.id, first_name=app.first_name,
              phone=app.phone_number, created_at=app.created_at,
              closed_at=app.closed_at, admin_id=app.admin_id)
        )

    if len(app_lines) > 30:
        app_lines = app_lines[:30]
        header = t("closed_apps_header_30", lang)
    else:
        header = t("closed_apps_header_all", lang)

    full_text = header + "\n\n".join(app_lines)
    chunk_size = 4000
    for i in range(0, len(full_text), chunk_size):
        chunk = full_text[i:i + chunk_size]
        last_newline = chunk.rfind('\n')
        if last_newline != -1 and i + chunk_size < len(full_text):
            chunk = chunk[:last_newline]
        await message.answer(chunk)


@admin_router.message(F.text.in_(BTN_STATISTICS))
async def statistics_menu(message: types.Message):
    if message.from_user.id not in config.ADMIN_IDS:
        await message.answer(t("no_access", _lang(message.from_user.id)))
        return

    lang = _lang(message.from_user.id)
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=t("btn_user_list", lang))],
            [KeyboardButton(text=t("btn_back_to_menu", lang))],
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    await message.answer(t("stats_menu_title", lang), reply_markup=keyboard)


@admin_router.message(F.text.in_(BTN_BACK_TO_MENU))
async def back_to_admin_panel_from_stats(message: types.Message):
    if message.from_user.id not in config.ADMIN_IDS:
        await message.answer(t("no_access", _lang(message.from_user.id)))
        return
    await admin_panel(message)


@admin_router.message(F.text.in_(BTN_USER_LIST))
async def send_user_list(message: types.Message):
    if message.from_user.id != config.MAIN_ADMIN_ID:
        await message.answer(t("no_access", _lang(message.from_user.id)))
        return

    lang = _lang(message.from_user.id)
    async with db.async_session() as session:
        result = await session.execute(select(User))
        users = result.scalars().all()

    if not users:
        keyboard = ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text=t("btn_user_list", lang))],
                [KeyboardButton(text=t("btn_back_to_menu", lang))],
            ],
            resize_keyboard=True,
            one_time_keyboard=False
        )
        await message.answer(t("no_users", lang), reply_markup=keyboard)
        return

    lines = []
    for idx, user in enumerate(users, start=1):
        username = f"@{user.username}" if user.username else str(user.user_id)
        lines.append(f"{idx}. {username}")

    text = "\n".join(lines)
    chunk_size = 4000
    for i in range(0, len(text), chunk_size):
        await message.answer(text[i:i + chunk_size])

    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=t("btn_user_list", lang))],
            [KeyboardButton(text=t("btn_back_to_admin", lang))],
        ],
        resize_keyboard=True,
        one_time_keyboard=False
    )
    await message.answer(t("select_action", lang), reply_markup=keyboard)


@admin_router.message(F.text.in_(BTN_SETTINGS))
async def settings_menu(message: types.Message):
    if message.from_user.id != config.MAIN_ADMIN_ID:
        await message.answer(t("no_access", _lang(message.from_user.id)))
        return

    lang = _lang(message.from_user.id)
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=t("btn_change_greeting", lang))],
            [KeyboardButton(text=t("btn_add_admin", lang))],
            [KeyboardButton(text=t("btn_change_language", lang))],
            [KeyboardButton(text=t("btn_back_to_admin", lang))],
        ],
        resize_keyboard=True
    )
    await message.answer(t("settings_menu_title", lang), reply_markup=keyboard)


@admin_router.message(F.text.in_(BTN_ADD_ADMIN))
async def add_admin(message: types.Message):
    if message.from_user.id != config.MAIN_ADMIN_ID:
        await message.answer(t("no_access", _lang(message.from_user.id)))
        return
    await message.answer(t("in_development", _lang(message.from_user.id)))


@admin_router.message(F.text.in_(BTN_CHANGE_GREETING))
async def change_greeting_start(message: types.Message, state: FSMContext):
    if message.from_user.id not in config.ADMIN_IDS:
        await message.answer(t("no_access", _lang(message.from_user.id)))
        return

    lang = _lang(message.from_user.id)
    current_greeting = get_setting("greeting_message") or t("welcome", lang)
    await message.answer(t("current_greeting_prompt", lang, greeting=current_greeting))
    await state.set_state(SettingsStates.waiting_for_greeting)


@admin_router.message(SettingsStates.waiting_for_greeting)
async def process_new_greeting(message: types.Message, state: FSMContext):
    lang = _lang(message.from_user.id)
    new_greeting = message.text.strip()
    if not new_greeting:
        await message.answer(t("empty_message_error", lang))
        return

    set_setting("greeting_message", new_greeting)
    await message.answer(t("greeting_updated", lang, greeting=new_greeting))
    await state.clear()
    await settings_menu(message)


@admin_router.message(F.text.in_(BTN_CHANGE_LANG))
async def change_admin_language(message: types.Message):
    if message.from_user.id not in config.ADMIN_IDS:
        await message.answer(t("no_access", _lang(message.from_user.id)))
        return
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    keyboard = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang_ru"),
        InlineKeyboardButton(text="🇬🇧 English", callback_data="lang_en"),
    ]])
    await message.answer("Выберите язык / Choose language:", reply_markup=keyboard)


@admin_router.message(F.text.in_(BTN_BACK_TO_ADMIN))
async def back_to_admin_panel(message: types.Message):
    await admin_panel(message)


@admin_router.callback_query(F.data.startswith(('take_', 'close_')))
async def process_callback(callback: types.CallbackQuery):
    action, app_id = callback.data.split('_')
    app_id = int(app_id)
    admin_id = callback.from_user.id
    admin_username = callback.from_user.username
    lang = _lang(admin_id)

    async with db.async_session() as session:
        if action == "take":
            await session.execute(
                update(Application)
                .where(Application.id == app_id)
                .values(admin_id=admin_id))
            await session.commit()
            await callback.message.edit_text(
                text=callback.message.text + t("app_taken_suffix", lang, admin_username=admin_username),
                reply_markup=None)
            await log_admin_action(admin_id, admin_username, f"Взял заявку №{app_id}", app_id)

        elif action == "close":
            await session.execute(
                update(Application)
                .where(Application.id == app_id)
                .values(is_active=False, closed_at=datetime.utcnow(), admin_id=admin_id))
            await session.commit()
            await callback.message.edit_text(
                text=callback.message.text.replace(
                    t("status_label", lang),
                    t("status_closed_label", lang)
                ),
                reply_markup=None)
            await log_admin_action(admin_id, admin_username, f"Закрыл заявку №{app_id}", app_id)

    await callback.answer()
