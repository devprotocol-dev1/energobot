import logging
from datetime import datetime

from aiogram import Router, F, Bot
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery

import database as db
from config import (
    TARIFFS, METER_TYPES, APP_TYPES, FAQ_DATA, CONTACTS, ADMIN_IDS
)
from keyboards import (
    kb_main, kb_back, kb_cancel_conv, kb_meter_types,
    kb_calc_services, kb_app_types, kb_faq_list, kb_faq_nav,
    kb_profile, kb_rating, kb_admin,
)

logger = logging.getLogger(__name__)
router = Router()

#  FSM — СОСТОЯНИЯ

class MeterStates(StatesGroup):
    choosing_type = State()
    entering_value = State()

class CalcStates(StatesGroup):
    choosing_service = State()
    entering_volume = State()

class AppStates(StatesGroup):
    choosing_type = State()
    entering_desc = State()
    entering_phone = State()

class FeedbackStates(StatesGroup):
    entering_message = State()
    entering_rating = State()

class ProfileStates(StatesGroup):
    entering_account = State()
    entering_phone = State()

class AdminStates(StatesGroup):
    broadcast_msg = State()


# ─────────────────────────────────────────────
#  ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ─────────────────────────────────────────────
def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


def status_emoji(status: str) -> str:
    return {
        "new":         "",
        "in_progress": "",
        "completed":   "",
        "cancelled":   "",
        "pending":     "",
        "accepted":    "",
        "rejected":    "",
    }.get(status, "•")


def status_ru(status: str) -> str:
    return {
        "new":         "Новая",
        "in_progress": "В работе",
        "completed":   "Выполнена",
        "cancelled":   "Отменена",
        "pending":     "На проверке",
        "accepted":    "Принята",
        "rejected":    "Отклонена",
    }.get(status, status)


# ─────────────────────────────────────────────
#  /START
# ─────────────────────────────────────────────
@router.message(CommandStart())
async def cmd_start(msg: Message, state: FSMContext):
    await state.clear()
    await db.upsert_user(msg.from_user.id, msg.from_user.username, msg.from_user.full_name)
    name = msg.from_user.first_name
    text = (
        f"Добро пожаловать, *{name}*!\n\n"
        "*ТОО «ЭнергоСервис»*\n"
        "г. Усть-Каменогорск\n\n"
        "Я помогу вам:\n"
        "Передать показания счётчиков\n"
        "Узнать тарифы и рассчитать стоимость\n"
        "Подать заявку на обслуживание\n"
        "Получить ответы на популярные вопросы\n\n"
        "Выберите нужный раздел:"
    )
    await msg.answer(text, parse_mode="Markdown", reply_markup=kb_main())


@router.message(Command("help"))
async def cmd_help(msg: Message):
    await msg.answer(
        "*Справка по боту*\n\n"
        "Команды:\n"
        "/start — Главное меню\n"
        "/help — Эта справка\n"
        "/tariffs — Актуальные тарифы\n"
        "/contacts — Контакты\n"
        "/admin — Панель администратора\n"
        "/cancel — Отменить текущее действие\n\n"
        "Аварийная служба (24/7): *104*",
        parse_mode="Markdown"
    )


@router.message(Command("cancel"))
async def cmd_cancel(msg: Message, state: FSMContext):
    await state.clear()
    await msg.answer("Действие отменено.", reply_markup=kb_back())


@router.callback_query(F.data == "cancel_conv")
async def cb_cancel(cb: CallbackQuery, state: FSMContext):
    await state.clear()
    await cb.answer("Отменено")
    await cb.message.edit_text("Действие отменено.\n\nВыберите раздел:", reply_markup=kb_main())


@router.callback_query(F.data == "main")
async def cb_main(cb: CallbackQuery, state: FSMContext):
    await state.clear()
    await cb.answer()
    await cb.message.edit_text(
        "🏠 *Главное меню*\n\n *ТОО «ЭнергоСервис»* — выберите раздел:",
        parse_mode="Markdown", reply_markup=kb_main()
    )


# ─────────────────────────────────────────────
#  ТАРИФЫ
# ─────────────────────────────────────────────
@router.callback_query(F.data == "tariffs")
@router.message(Command("tariffs"))
async def show_tariffs(event: Message | CallbackQuery):
    text = (
        "*Действующие тарифы*\n"
        "_(утверждены КРЕМ РК, с 01.01.2025)_\n\n"
        " *Электроэнергия:*\n"
        "  • 1-зонный:       22,36 тг/кВт·ч\n"
        "  • 2-зонный (день): 25,18 тг/кВт·ч\n"
        "  • 2-зонный (ночь): 12,09 тг/кВт·ч\n\n"
        " *Газ:*               28,50 тг/м³\n"
        " *Теплоснабжение:* 1 850,00 тг/Гкал\n"
        " *Холодная вода:*    125,40 тг/м³\n"
        "🌡 *Горячая вода:*     385,60 тг/м³\n\n"
        " Для расчёта стоимости используйте\n"
        "раздел *Калькулятор*"
    )
    if isinstance(event, CallbackQuery):
        await event.answer()
        await event.message.edit_text(text, parse_mode="Markdown", reply_markup=kb_back())
    else:
        await event.answer(text, parse_mode="Markdown", reply_markup=kb_back())


# ─────────────────────────────────────────────
#  КОНТАКТЫ
# ─────────────────────────────────────────────
@router.callback_query(F.data == "contacts")
@router.message(Command("contacts"))
async def show_contacts(event: Message | CallbackQuery):
    c = CONTACTS
    text = (
        " *Контактная информация*\n\n"
        f" *{c['company']}*\n\n"
        f" *Адрес:* {c['address']}\n\n"
        " *Телефоны:*\n"
        f"  Приёмная:        {c['phone_main']}\n"
        f"  Диспетчер:       {c['phone_disp']}\n"
        f"  Аварийная (24/7): *{c['phone_emrg']}*\n\n"
        f" *Сайт:*   {c['website']}\n"
        f" *Email:*  {c['email']}\n\n"
        " *Режим работы:*\n"
        f"  {c['workdays']}\n"
        f"  {c['saturday']}\n"
        f"  {c['sunday']}\n\n"
        " Аварийная служба — *круглосуточно*"
    )
    if isinstance(event, CallbackQuery):
        await event.answer()
        await event.message.edit_text(text, parse_mode="Markdown", reply_markup=kb_back())
    else:
        await event.answer(text, parse_mode="Markdown", reply_markup=kb_back())


# ─────────────────────────────────────────────
#  ПОКАЗАНИЯ СЧЁТЧИКА — FSM
# ─────────────────────────────────────────────
@router.callback_query(F.data == "meter_start")
async def meter_start(cb: CallbackQuery, state: FSMContext):
    await cb.answer()
    await state.set_state(MeterStates.choosing_type)
    await cb.message.edit_text(
        "*Передача показаний счётчика*\n\nВыберите тип счётчика:",
        parse_mode="Markdown", reply_markup=kb_meter_types()
    )


@router.callback_query(MeterStates.choosing_type, F.data.startswith("mtype_"))
async def meter_type_chosen(cb: CallbackQuery, state: FSMContext):
    await cb.answer()
    mtype = cb.data[6:]
    mname = METER_TYPES.get(mtype, mtype)
    await state.update_data(meter_type=mtype, meter_name=mname)

    # Попробуем показать предыдущее значение
    prev = await db.get_prev_reading(cb.from_user.id, mtype)
    hint = ""
    if prev:
        prev_val = float(prev["value"])
        prev_dt  = prev["submitted_at"].strftime("%d.%m.%Y")
        hint = f"\n Предыдущее (принятое): *{prev_val}* ({prev_dt})"

    await state.set_state(MeterStates.entering_value)
    await cb.message.edit_text(
        f" *{mname}*{hint}\n\n"
        "Введите *текущие показания* (только цифры):\n"
        "_Пример: 12345 или 12345.67_",
        parse_mode="Markdown", reply_markup=kb_cancel_conv()
    )


@router.message(MeterStates.entering_value)
async def meter_value_entered(msg: Message, state: FSMContext, bot: Bot):
    raw = msg.text.strip().replace(",", ".")
    try:
        value = float(raw)
        if value < 0:
            raise ValueError
    except ValueError:
        await msg.answer(" Некорректное значение. Введите число, например: *12345*", parse_mode="Markdown")
        return

    data  = await state.get_data()
    mtype = data["meter_type"]
    mname = data["meter_name"]

    reading_id = await db.add_meter_reading(msg.from_user.id, mtype, value)
    now = datetime.now().strftime("%d.%m.%Y %H:%M")

    # Уведомить администратора
    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(
                admin_id,
                f" *Новые показания* #{reading_id}\n"
                f" {msg.from_user.full_name} (ID: {msg.from_user.id})\n"
                f" {mname}: *{value}*\n {now}",
                parse_mode="Markdown"
            )
        except Exception:
            pass

    await state.clear()
    await msg.answer(
        f"*Показания успешно переданы!*\n\n"
        f" Номер записи: #{reading_id}\n"
        f" Счётчик:  {mname}\n"
        f" Значение: *{value}*\n"
        f" Дата:     {now}\n\n"
        "Данные будут обработаны в течение 24 часов.",
        parse_mode="Markdown", reply_markup=kb_back()
    )


# ─────────────────────────────────────────────
#  КАЛЬКУЛЯТОР — FSM
# ─────────────────────────────────────────────
@router.callback_query(F.data == "calc_start")
async def calc_start(cb: CallbackQuery, state: FSMContext):
    await cb.answer()
    await state.set_state(CalcStates.choosing_service)
    await cb.message.edit_text(
        " *Калькулятор стоимости*\n\nВыберите вид услуги:",
        parse_mode="Markdown", reply_markup=kb_calc_services()
    )


@router.callback_query(CalcStates.choosing_service, F.data.startswith("cserv_"))
async def calc_service_chosen(cb: CallbackQuery, state: FSMContext):
    await cb.answer()
    key = cb.data[6:]
    t   = TARIFFS[key]
    await state.update_data(tariff_key=key, tariff=t)
    await state.set_state(CalcStates.entering_volume)
    await cb.message.edit_text(
        f" *{t['name']}*\n\n"
        f"Тариф: *{t['price']:,.2f} тг/{t['unit']}*\n\n"
        f"Введите объём потребления в *{t['unit']}*:\n"
        "_Пример: 150 или 150.5_",
        parse_mode="Markdown", reply_markup=kb_cancel_conv()
    )


@router.message(CalcStates.entering_volume)
async def calc_volume_entered(msg: Message, state: FSMContext):
    raw = msg.text.strip().replace(",", ".")
    try:
        volume = float(raw)
        if volume <= 0:
            raise ValueError
    except ValueError:
        await msg.answer("Введите корректное число больше 0:")
        return

    data   = await state.get_data()
    t      = data["tariff"]
    amount = volume * t["price"]

    await db.save_calculation(msg.from_user.id, t["name"], volume, amount, t["price"])
    await state.clear()

    from aiogram.utils.keyboard import InlineKeyboardBuilder
    from aiogram.types import InlineKeyboardButton
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(text=" Новый расчёт", callback_data="calc_start"),
        InlineKeyboardButton(text=" Меню",          callback_data="main"),
    )

    await msg.answer(
        f" *Результат расчёта*\n\n"
        f" Услуга: {t['name']}\n"
        f" Объём:  {volume} {t['unit']}\n"
        f" Тариф:  {t['price']:,.2f} тг/{t['unit']}\n"
        f"{'─' * 30}\n"
        f" *Итого: {amount:,.2f} тенге*\n\n"
        "_Расчёт ориентировочный. Точная сумма — в квитанции._",
        parse_mode="Markdown", reply_markup=kb.as_markup()
    )


# ─────────────────────────────────────────────
#  ПОДАТЬ ЗАЯВКУ — FSM
# ─────────────────────────────────────────────
@router.callback_query(F.data == "app_start")
async def app_start(cb: CallbackQuery, state: FSMContext):
    await cb.answer()
    await state.set_state(AppStates.choosing_type)
    await cb.message.edit_text(
        " *Подача заявки*\n\nВыберите тип обращения:",
        parse_mode="Markdown", reply_markup=kb_app_types()
    )


@router.callback_query(AppStates.choosing_type, F.data.startswith("atype_"))
async def app_type_chosen(cb: CallbackQuery, state: FSMContext):
    await cb.answer()
    akey  = cb.data[6:]
    aname = APP_TYPES[akey]
    await state.update_data(app_type=aname)
    await state.set_state(AppStates.entering_desc)
    await cb.message.edit_text(
        f" *{aname}*\n\n"
        "Опишите вашу проблему подробно\n"
        "_(адрес, характер неисправности, удобное время визита)_:",
        parse_mode="Markdown", reply_markup=kb_cancel_conv()
    )


@router.message(AppStates.entering_desc)
async def app_desc_entered(msg: Message, state: FSMContext):
    await state.update_data(description=msg.text)
    await state.set_state(AppStates.entering_phone)
    await msg.answer(
        " Введите ваш контактный номер телефона:\n"
        "_Пример: +7 (7232) 123-45-67_",
        parse_mode="Markdown", reply_markup=kb_cancel_conv()
    )


@router.message(AppStates.entering_phone)
async def app_phone_entered(msg: Message, state: FSMContext, bot: Bot):
    data        = await state.get_data()
    app_type    = data["app_type"]
    description = data["description"]
    phone       = msg.text.strip()

    app_id = await db.create_application(msg.from_user.id, app_type, description, phone)
    now    = datetime.now().strftime("%d.%m.%Y %H:%M")

    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(
                admin_id,
                f" *Новая заявка #{app_id}*\n"
                f" {msg.from_user.full_name} (ID: {msg.from_user.id})\n"
                f" Тип: {app_type}\n"
                f" {description}\n"
                f" {phone}\n {now}",
                parse_mode="Markdown"
            )
        except Exception:
            pass

    await state.clear()
    await msg.answer(
        f" *Заявка #{app_id} принята!*\n\n"
        f" Тип: {app_type}\n"
        f" Телефон: {phone}\n"
        f" Дата: {now}\n\n"
        "Наш специалист свяжется с вами в течение\n"
        "*1–2 рабочих дней*.\n\n"
        "По срочным вопросам:  *104*",
        parse_mode="Markdown", reply_markup=kb_back()
    )


# ─────────────────────────────────────────────
#  FAQ
# ─────────────────────────────────────────────
@router.callback_query(F.data == "faq_list")
async def faq_list(cb: CallbackQuery):
    await cb.answer()
    await cb.message.edit_text(
        " *Часто задаваемые вопросы*\n\nВыберите вопрос:",
        parse_mode="Markdown", reply_markup=kb_faq_list()
    )

@router.callback_query(F.data.startswith("faq_"))
async def faq_answer(cb: CallbackQuery):
    await cb.answer()
    faq_id = int(cb.data.split("_")[1])
    faq    = next((f for f in FAQ_DATA if f["id"] == faq_id), None)
    if not faq:
        await cb.answer("Вопрос не найден", show_alert=True)
        return
    await cb.message.edit_text(
        f" *{faq['question']}*\n\n{faq['answer']}",
        parse_mode="Markdown", reply_markup=kb_faq_nav(faq_id)
    )
#  ОБРАТНАЯ СВЯЗЬ — FSM
@router.callback_query(F.data == "feedback_start")
async def feedback_start(cb: CallbackQuery, state: FSMContext):
    await cb.answer()
    await state.set_state(FeedbackStates.entering_message)
    await cb.message.edit_text(
        " *Обратная связь*\n\n"
        "Напишите ваш отзыв, предложение или жалобу.\n"
        "Мы рассматриваем каждое обращение:",
        parse_mode="Markdown", reply_markup=kb_cancel_conv()
    )
@router.message(FeedbackStates.entering_message)
async def feedback_msg_entered(msg: Message, state: FSMContext):
    await state.update_data(feedback_msg=msg.text)
    await state.set_state(FeedbackStates.entering_rating)
    await msg.answer(
        "Оцените качество наших услуг:",
        reply_markup=kb_rating()
    )
@router.callback_query(FeedbackStates.entering_rating, F.data.startswith("rate_"))
async def feedback_rating(cb: CallbackQuery, state: FSMContext, bot: Bot):
    await cb.answer()
    data   = await state.get_data()
    msg_text = data["feedback_msg"]
    raw    = cb.data[5:]
    rating = None if raw == "skip" else int(raw)

    fb_id = await db.save_feedback(cb.from_user.id, msg_text, rating)
    stars = "" * rating if rating else "—"

    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(
                admin_id,
                f" *Новый отзыв* #{fb_id}\n"
                f" {cb.from_user.full_name}\n"
                f" Оценка: {stars}\n"
                f" {msg_text}",
                parse_mode="Markdown"
            )
        except Exception:
            pass

    await state.clear()
    await cb.message.edit_text(
        f" *Спасибо за ваш отзыв!*\n\n"
        f" Ваша оценка: {stars}\n\n"
        "Мы учитываем каждое мнение для улучшения\n"
        "качества обслуживания.",
        parse_mode="Markdown", reply_markup=kb_back()
    )
#  ЛИЧНЫЙ КАБИНЕТ

@router.callback_query(F.data == "profile")
async def show_profile(cb: CallbackQuery):
    await cb.answer()
    user_db = await db.get_user(cb.from_user.id)
    if not user_db:
        await db.upsert_user(cb.from_user.id, cb.from_user.username, cb.from_user.full_name)
        user_db = await db.get_user(cb.from_user.id)

    account = user_db.get("account_num") or "—  _(не привязан)_"
    phone   = user_db.get("phone")       or "—  _(не указан)_"
    reg_dt  = user_db["registered_at"].strftime("%d.%m.%Y")

    await cb.message.edit_text(
        f" *Личный кабинет*\n\n"
        f" Имя:          {cb.from_user.full_name}\n"
        f" Telegram ID:  `{cb.from_user.id}`\n"
        f" Лицевой счёт: {account}\n"
        f" Телефон:      {phone}\n"
        f" Дата регистр.: {reg_dt}\n",
        parse_mode="Markdown", reply_markup=kb_profile()
    )

@router.callback_query(F.data == "my_readings")
async def my_readings(cb: CallbackQuery):
    await cb.answer()
    rows = await db.get_last_readings(cb.from_user.id, 8)
    if not rows:
        text = " *Мои показания*\n\n_Вы ещё не передавали показания._"
    else:
        lines = [" *Последние показания:*\n"]
        for r in rows:
            dt   = r["submitted_at"].strftime("%d.%m.%Y")
            name = METER_TYPES.get(r["meter_type"], r["meter_type"])
            st   = status_emoji(r["status"]) + " " + status_ru(r["status"])
            lines.append(f"• {name}: *{float(r['value'])}* ({dt}) — {st}")
        text = "\n".join(lines)

    from aiogram.utils.keyboard import InlineKeyboardBuilder
    from aiogram.types import InlineKeyboardButton
    kb = InlineKeyboardBuilder()
    kb.row(InlineKeyboardButton(text=" Назад", callback_data="profile"))
    await cb.message.edit_text(text, parse_mode="Markdown", reply_markup=kb.as_markup())


@router.callback_query(F.data == "my_apps")
async def my_apps(cb: CallbackQuery):
    await cb.answer()
    rows = await db.get_user_applications(cb.from_user.id, 8)
    if not rows:
        text = " *Мои заявки*\n\n_У вас нет заявок._"
    else:
        lines = [" *Мои заявки:*\n"]
        for a in rows:
            dt  = a["created_at"].strftime("%d.%m.%Y")
            st  = status_emoji(a["status"]) + " " + status_ru(a["status"])
            lines.append(f"• #{a['id']} {a['app_type']}\n   {dt} — {st}")
        text = "\n".join(lines)

    from aiogram.utils.keyboard import InlineKeyboardBuilder
    from aiogram.types import InlineKeyboardButton
    kb = InlineKeyboardBuilder()
    kb.row(InlineKeyboardButton(text=" Назад", callback_data="profile"))
    await cb.message.edit_text(text, parse_mode="Markdown", reply_markup=kb.as_markup())

@router.callback_query(F.data == "set_account")
async def set_account_start(cb: CallbackQuery, state: FSMContext):
    await cb.answer()
    await state.set_state(ProfileStates.entering_account)
    await cb.message.edit_text(
        " *Привязка лицевого счёта*\n\n"
        "Введите номер лицевого счёта:\n"
        "_Пример: 220100012345_",
        parse_mode="Markdown", reply_markup=kb_cancel_conv()
    )

@router.message(ProfileStates.entering_account)
async def set_account_entered(msg: Message, state: FSMContext):
    account = msg.text.strip().replace(" ", "")
    if not account.isdigit() or len(account) < 8:
        await msg.answer(" Некорректный номер. Введите числовой код (от 8 цифр):")
        return

    ok = await db.update_user_account(msg.from_user.id, account)
    await state.clear()
    if ok:
        await msg.answer(f" Лицевой счёт *{account}* успешно привязан!", parse_mode="Markdown", reply_markup=kb_back("profile"))
    else:
        await msg.answer(" Этот номер уже привязан к другому аккаунту.", reply_markup=kb_back("profile"))


@router.callback_query(F.data == "set_phone")
async def set_phone_start(cb: CallbackQuery, state: FSMContext):
    await cb.answer()
    await state.set_state(ProfileStates.entering_phone)
    await cb.message.edit_text(
        " Введите новый номер телефона:\n"
        "_Пример: +7 (7232) 123-45-67_",
        parse_mode="Markdown", reply_markup=kb_cancel_conv()
    )


@router.message(ProfileStates.entering_phone)
async def set_phone_entered(msg: Message, state: FSMContext):
    await db.update_user_phone(msg.from_user.id, msg.text.strip())
    await state.clear()
    await msg.answer(" Телефон обновлён!", reply_markup=kb_back("profile"))

#  УВЕДОМЛЕНИЯ

@router.callback_query(F.data == "notifications")
async def show_notifications(cb: CallbackQuery):
    await cb.answer()
    rows = await db.get_unread_notifications(cb.from_user.id)
    if not rows:
        text = " *Уведомления*\n\n_Новых уведомлений нет._"
    else:
        lines = [f" *Новые уведомления ({len(rows)}):*\n"]
        for n in rows:
            dt = n["sent_at"].strftime("%d.%m.%Y %H:%M")
            lines.append(f" *{n['title']}*\n{n['body']}\n🕐 {dt}\n")
        text = "\n".join(lines)
    await cb.message.edit_text(text, parse_mode="Markdown", reply_markup=kb_back())

#  ПАНЕЛЬ АДМИНИСТРАТОРА

@router.message(Command("admin"))
async def cmd_admin(msg: Message):
    if not is_admin(msg.from_user.id):
        await msg.answer(" Доступ запрещён.")
        return
    await msg.answer(
        "🔧 *Панель администратора*\n\nВыберите действие:",
        parse_mode="Markdown", reply_markup=kb_admin()
    )


@router.callback_query(F.data == "adm_stats")
async def adm_stats(cb: CallbackQuery):
    if not is_admin(cb.from_user.id):
        await cb.answer(" Нет доступа", show_alert=True)
        return
    await cb.answer()
    stats = await db.get_stats()
    await cb.message.edit_text(
        f" *Статистика системы*\n\n"
        f" Пользователей:         *{stats['users']}*\n"
        f" Показаний сегодня:     *{stats['readings_today']}*\n"
        f" Показаний за месяц:    *{stats['readings_month']}*\n"
        f" Новых заявок:          *{stats['apps_new']}*\n"
        f" Заявок в работе:       *{stats['apps_in_progress']}*\n\n"
        f" Обновлено: {datetime.now().strftime('%d.%m.%Y %H:%M')}",
        parse_mode="Markdown", reply_markup=kb_admin()
    )

@router.callback_query(F.data == "adm_broadcast")
async def adm_broadcast_start(cb: CallbackQuery, state: FSMContext):
    if not is_admin(cb.from_user.id):
        await cb.answer(" Нет доступа", show_alert=True)
        return
    await cb.answer()
    await state.set_state(AdminStates.broadcast_msg)
    await cb.message.edit_text(
        " *Рассылка*\n\nВведите текст сообщения для всех пользователей:",
        parse_mode="Markdown", reply_markup=kb_cancel_conv()
    )

@router.message(AdminStates.broadcast_msg)
async def adm_broadcast_send(msg: Message, state: FSMContext, bot: Bot):
    if not is_admin(msg.from_user.id):
        return
    await state.clear()
    await msg.answer(
        " Рассылка запущена. Сообщение будет отправлено всем пользователям.",
        reply_markup=kb_admin()
    )

#  CATCH-ALL — любое сообщение вне FSM
@router.message(StateFilter(None))
async def catch_all(msg: Message):
    await msg.answer(" Используйте меню:", reply_markup=kb_main())
