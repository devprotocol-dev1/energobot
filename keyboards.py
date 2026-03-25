# ╔══════════════════════════════════════════════════════════════════╗
# ║  keyboards.py — Все клавиатуры бота                             ║
# ╚══════════════════════════════════════════════════════════════════╝

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from config import METER_TYPES, APP_TYPES, FAQ_DATA, TARIFFS


# ─────────────────────────────────────────────
#  ГЛАВНОЕ МЕНЮ
# ─────────────────────────────────────────────
def kb_main() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="Показания счётчика", callback_data="meter_start"),
        InlineKeyboardButton(text="Тарифы",             callback_data="tariffs"),
    )
    builder.row(
        InlineKeyboardButton(text="Калькулятор",         callback_data="calc_start"),
        InlineKeyboardButton(text="Подать заявку",       callback_data="app_start"),
    )
    builder.row(
        InlineKeyboardButton(text="FAQ",                 callback_data="faq_list"),
        InlineKeyboardButton(text="Контакты",            callback_data="contacts"),
    )
    builder.row(
        InlineKeyboardButton(text="Обратная связь",      callback_data="feedback_start"),
        InlineKeyboardButton(text="Личный кабинет",      callback_data="profile"),
    )
    builder.row(
        InlineKeyboardButton(text="Уведомления",         callback_data="notifications"),
    )
    return builder.as_markup()


# ─────────────────────────────────────────────
#  НАЗАД / ОТМЕНА
# ─────────────────────────────────────────────
def kb_back(target: str = "main") -> InlineKeyboardMarkup:
    labels = {"main": "Главное меню", "faq_list": "К вопросам", "profile": "Назад"}
    builder = InlineKeyboardBuilder()
    builder.button(text=labels.get(target, "Назад"), callback_data=target)
    return builder.as_markup()


def kb_cancel_conv() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="Отменить", callback_data="cancel_conv")
    return builder.as_markup()


# ─────────────────────────────────────────────
#  СЧЁТЧИКИ
# ─────────────────────────────────────────────
def kb_meter_types() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for key, name in METER_TYPES.items():
        builder.button(text=name, callback_data=f"mtype_{key}")
    builder.adjust(1)
    builder.row(InlineKeyboardButton(text="Главное меню", callback_data="main"))
    return builder.as_markup()


# ─────────────────────────────────────────────
#  КАЛЬКУЛЯТОР
# ─────────────────────────────────────────────
def kb_calc_services() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    shown = set()
    for key, t in TARIFFS.items():
        if key not in shown:
            builder.button(text=t["name"], callback_data=f"cserv_{key}")
            shown.add(key)
    builder.adjust(1)
    builder.row(InlineKeyboardButton(text="Главное меню", callback_data="main"))
    return builder.as_markup()


# ─────────────────────────────────────────────
#  ЗАЯВКИ
# ─────────────────────────────────────────────
def kb_app_types() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for key, name in APP_TYPES.items():
        builder.button(text=name, callback_data=f"atype_{key}")
    builder.adjust(1)
    builder.row(InlineKeyboardButton(text="Главное меню", callback_data="main"))
    return builder.as_markup()


# ─────────────────────────────────────────────
#  FAQ
# ─────────────────────────────────────────────
def kb_faq_list() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for faq in FAQ_DATA:
        builder.button(text=f"{faq['question']}", callback_data=f"faq_{faq['id']}")
    builder.adjust(1)
    builder.row(InlineKeyboardButton(text="Главное меню", callback_data="main"))
    return builder.as_markup()


def kb_faq_nav(faq_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="К вопросам", callback_data="faq_list"),
        InlineKeyboardButton(text="Меню",        callback_data="main"),
    )
    return builder.as_markup()


# ─────────────────────────────────────────────
#  ПРОФИЛЬ
# ─────────────────────────────────────────────
def kb_profile() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="Привязать лицевой счёт", callback_data="set_account"),
        InlineKeyboardButton(text="Изменить телефон",        callback_data="set_phone"),
    )
    builder.row(
        InlineKeyboardButton(text="Мои заявки",    callback_data="my_apps"),
        InlineKeyboardButton(text="Мои показания", callback_data="my_readings"),
    )
    builder.row(InlineKeyboardButton(text="Главное меню", callback_data="main"))
    return builder.as_markup()


# ─────────────────────────────────────────────
#  РЕЙТИНГ (обратная связь)
# ─────────────────────────────────────────────
def kb_rating() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for i in range(1, 6):
        stars = "⭐" * i
        builder.button(text=stars, callback_data=f"rate_{i}")
    builder.adjust(5)
    builder.row(InlineKeyboardButton(text="Пропустить", callback_data="rate_skip"))
    return builder.as_markup()


# ─────────────────────────────────────────────
#  ПОДТВЕРЖДЕНИЕ
# ─────────────────────────────────────────────
def kb_confirm(yes_cb: str, no_cb: str = "main") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="Подтвердить", callback_data=yes_cb),
        InlineKeyboardButton(text="Отмена",      callback_data=no_cb),
    )
    return builder.as_markup()


# ─────────────────────────────────────────────
#  АДМИНИСТРАТОР
# ─────────────────────────────────────────────
def kb_admin() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="Статистика",   callback_data="adm_stats"),
        InlineKeyboardButton(text="Заявки",        callback_data="adm_apps"),
    )
    builder.row(
        InlineKeyboardButton(text="Рассылка",      callback_data="adm_broadcast"),
        InlineKeyboardButton(text="Пользователи",  callback_data="adm_users"),
    )
    builder.row(InlineKeyboardButton(text="Главное меню", callback_data="main"))
    return builder.as_markup()
