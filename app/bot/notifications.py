"""
Отправка уведомлений через бота
"""
import asyncio
import logging
from typing import Dict
from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest, TelegramRetryAfter

from config import settings

logger = logging.getLogger(__name__)


class NotificationSender:
    """Класс для отправки уведомлений пользователям"""
    
    def __init__(self):
        self.bot = None  # Создаем бота только при необходимости
    
    def _get_bot(self):
        """Получить экземпляр бота (создается при первом обращении)"""
        if self.bot is None:
            self.bot = Bot(token=settings.bot_token)
        return self.bot
    
    async def send_alert(self, user_tg_id: str, message: str) -> bool:
        """Отправить алерт пользователю"""
        try:
            bot = self._get_bot()
            await bot.send_message(
                chat_id=user_tg_id,
                text=message,
                parse_mode="HTML"
            )
            return True
            
        except TelegramBadRequest as e:
            if "chat not found" in str(e).lower():
                logger.warning(f"Чат {user_tg_id} не найден")
            else:
                logger.error(f"Ошибка отправки сообщения в {user_tg_id}: {e}")
            return False
            
        except TelegramRetryAfter as e:
            logger.warning(f"Rate limit для {user_tg_id}, повтор через {e.retry_after}с")
            await asyncio.sleep(e.retry_after)
            return await self.send_alert(user_tg_id, message)
            
        except Exception as e:
            logger.error(f"Неожиданная ошибка при отправке в {user_tg_id}: {e}")
            return False
    
    async def send_portfolio_report(self, user_tg_id: str, report_text: str, file_path: str = None) -> bool:
        """Отправить отчёт по портфелю"""
        try:
            bot = self._get_bot()
            if file_path:
                # Отправляем с файлом
                with open(file_path, 'rb') as file:
                    await bot.send_document(
                        chat_id=user_tg_id,
                        document=file,
                        caption=report_text,
                        parse_mode="HTML"
                    )
            else:
                # Отправляем только текст
                await bot.send_message(
                    chat_id=user_tg_id,
                    text=report_text,
                    parse_mode="HTML"
                )
            
            return True
            
        except Exception as e:
            logger.error(f"Ошибка отправки отчёта в {user_tg_id}: {e}")
            return False
    
    async def send_bulk_notification(self, user_ids: list[str], message: str) -> Dict[str, bool]:
        """Массовая отправка уведомлений"""
        results = {}
        
        # Ограничиваем количество одновременных отправок
        semaphore = asyncio.Semaphore(10)
        
        async def send_to_user(user_id: str):
            async with semaphore:
                result = await self.send_alert(user_id, message)
                results[user_id] = result
                # Небольшая задержка между отправками
                await asyncio.sleep(0.1)
        
        # Создаём задачи для всех пользователей
        tasks = [send_to_user(user_id) for user_id in user_ids]
        await asyncio.gather(*tasks, return_exceptions=True)
        
        return results
    
    async def close(self):
        """Закрыть сессию бота"""
        await self.bot.session.close()
