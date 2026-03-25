#!/usr/bin/env python3
# ╔══════════════════════════════════════════════════════════════════╗
# ║  main.py — Точка входа, запуск бота                             ║
# ║  ТОО «ЭнергоСервис» | Дипломная работа                         ║
# ║  Стек: Python 3.11 · Aiogram 3.x · MySQL (aiomysql)            ║
# ╚══════════════════════════════════════════════════════════════════╝

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.memory import MemoryStorage

import database as db
from handlers import router
from config import BOT_TOKEN

# ─────────────────────────────────────────────
#  ЛОГИРОВАНИЕ
# ─────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    handlers=[
        logging.FileHandler("energobot.log", encoding="utf-8"),
        logging.StreamHandler(),
    ]
)
logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────
#  STARTUP / SHUTDOWN
# ─────────────────────────────────────────────
async def on_startup(bot: Bot) -> None:
    await db.init_db()
    info = await bot.get_me()
    logger.info(f"Бот @{info.username} запущен")


async def on_shutdown(bot: Bot) -> None:
    await db.close_db()
    logger.info("Бот остановлен, соединение с БД закрыто")


# ─────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────
async def main() -> None:
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.MARKDOWN)
    )

    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)

    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    logger.info("Запуск polling...")
    await dp.start_polling(bot, allowed_updates=["message", "callback_query"])


if __name__ == "__main__":
    asyncio.run(main())
