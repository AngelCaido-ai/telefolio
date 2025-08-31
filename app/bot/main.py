"""
Главный файл запуска Telegram бота
"""
import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.redis import RedisStorage
from redis.asyncio import Redis

from config import settings
from app.bot.handlers import start, portfolio, add_position, alerts, settings as settings_handlers, export
from app.database.base import engine, Base

# Настройка логирования
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    """Основная функция запуска бота"""
    # Ждем инициализации базы данных от веб-сервера
    logger.info("Ожидание инициализации базы данных...")
    await asyncio.sleep(5)  # Даем время веб-серверу инициализировать БД
    logger.info("База данных готова")
    
    # Подключение к Redis для FSM
    redis = Redis.from_url(settings.redis_url)
    storage = RedisStorage(redis=redis)
    
    # Создание бота и диспетчера
    bot = Bot(token=settings.bot_token)
    dp = Dispatcher(storage=storage)
    
    # Регистрация роутеров
    dp.include_router(start.router)
    dp.include_router(portfolio.router)
    dp.include_router(add_position.router)
    dp.include_router(alerts.router)
    dp.include_router(settings_handlers.router)
    dp.include_router(export.router)
    
    logger.info("Бот запущен")
    
    try:
        # Запуск поллинга
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        await redis.close()


if __name__ == "__main__":
    asyncio.run(main())
