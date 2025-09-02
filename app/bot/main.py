"""
Главный файл запуска Telegram бота
"""
import asyncio
import logging
from aiogram import Bot, Dispatcher, F
from aiogram.fsm.storage.redis import RedisStorage
from aiogram.fsm.context import FSMContext
from redis.asyncio import Redis

from config import settings
from app.bot.handlers import start, portfolio, add_position, alerts, settings as settings_handlers, export, sale_handler, gifts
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
    logger.info("Регистрация роутеров...")
    dp.include_router(start.router)
    dp.include_router(portfolio.router)
    dp.include_router(add_position.router)
    dp.include_router(gifts.router)
    dp.include_router(alerts.router)
    dp.include_router(settings_handlers.router)
    dp.include_router(export.router)
    dp.include_router(sale_handler.router)
    
    # Реализуем обработку продаж через middleware
    # Это позволит обрабатывать продажи без блокировки FSM состояний
    logger.info("Реализуем обработку продаж через middleware")
    
    from aiogram import BaseMiddleware
    from aiogram.types import Message
    from typing import Any, Awaitable, Callable, Dict
    
    class SaleProcessingMiddleware(BaseMiddleware):
        """Middleware для обработки продаж без блокировки FSM состояний"""
        
        async def __call__(
            self,
            handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
            event: Message,
            data: Dict[str, Any]
        ) -> Any:
            # Проверяем, является ли это текстовым сообщением
            if not event.text:
                return await handler(event, data)
            
            # Проверяем, не является ли это командой или кнопкой меню
            if (event.text.startswith("/") or 
                event.text in [
                    "📊 Портфель", "➕ Добавить позицию", "🎁 Подарки", "🔔 Алерты", 
                    "📈 Экспорт", "💰 Продажи", "⚙️ Настройки", "❓ Помощь"
                ]):
                return await handler(event, data)
            
            # Проверяем, не является ли это пересланным сообщением
            if event.forward_from:
                return await handler(event, data)
            
            # Получаем состояние FSM
            state = data.get("state")
            if state:
                current_state = await state.get_state()
                if current_state is not None:
                    # Если есть активное состояние FSM, пропускаем обработку продаж
                    logger.info(f"🔍 MIDDLEWARE: Пропускаем обработку продаж - активное состояние FSM: {current_state}")
                    return await handler(event, data)
            
            # Проверяем, является ли это сообщением о продаже
            from app.bot.utils.sale_message_parser import SaleMessageParser
            if SaleMessageParser.is_sale_message(event.text):
                logger.info(f"🔍 MIDDLEWARE: Обнаружено сообщение о продаже от {event.from_user.id}")
                logger.info(f"🔍 MIDDLEWARE: Текст: {event.text[:200]}")
                
                # Обрабатываем продажу
                from app.bot.handlers.sale_handler import handle_sale_message
                await handle_sale_message(event, state)
                return  # Не передаем управление дальше
            
            # Если это не продажа, передаем управление дальше
            return await handler(event, data)
    
    # Регистрируем middleware
    dp.message.middleware(SaleProcessingMiddleware())
    logger.info("Middleware для обработки продаж зарегистрирован")
    
    logger.info("Все роутеры зарегистрированы")
    logger.info("Бот запущен")
    
    try:
        # Запуск поллинга
        await dp.start_polling(bot)
    finally:
        # Очистка ресурсов
        logger.info("Очистка ресурсов...")
        
        # Закрываем клиент подарков
        try:
            from app.bot.handlers.gifts import cleanup_gifts_client
            await cleanup_gifts_client()
        except Exception as e:
            logger.error(f"Ошибка при очистке клиента подарков: {e}")
        
        await bot.session.close()
        await redis.close()
        logger.info("Ресурсы очищены")


if __name__ == "__main__":
    asyncio.run(main())
