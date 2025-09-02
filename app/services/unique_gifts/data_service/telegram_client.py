"""
Telegram userbot клиент для получения подарков пользователей
"""
import asyncio
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
from telethon import TelegramClient
from telethon.errors import FloodWaitError, AuthKeyError, UserDeactivatedError
from telethon.tl.functions.messages import GetHistoryRequest
from telethon.tl.types import User, Channel, Chat

from exceptions import (
    ServiceUnavailableError, AuthenticationError, 
    FloodWaitError as CustomFloodWaitError, UserNotFoundError
)

logger = logging.getLogger(__name__)


class TelegramUserbot:
    """
    Telegram userbot для работы с подарками пользователей
    
    Использует Telethon для:
    - Подключения к Telegram через userbot
    - Получения подарков из чатов пользователей
    - Обработки FloodWait ошибок
    - Управления сессией
    """
    
    def __init__(
        self,
        api_id: int,
        api_hash: str,
        session_file: Optional[str] = None,
        phone: Optional[str] = None,
        device_model: str = "Gifts Data Service",
        system_version: str = "1.0",
        app_version: str = "1.0"
    ):
        self.api_id = api_id
        self.api_hash = api_hash
        self.phone = phone
        
        # Создаем Telegram клиент
        self.client = TelegramClient(
            session_file or 'gifts_userbot',
            api_id,
            api_hash,
            device_model=device_model,
            system_version=system_version,
            app_version=app_version
        )
        
        # Состояние клиента
        self.is_connected = False
        self.is_authorized = False
        self.me: Optional[User] = None
        
    async def start(self):
        """Запустить Telegram клиент"""
        try:
            logger.info("Starting Telegram userbot...")
            
            # Подключаемся к Telegram
            await self.client.start(phone=self.phone)
            self.is_connected = True
            
            # Проверяем авторизацию
            self.me = await self.client.get_me()
            if self.me:
                self.is_authorized = True
                logger.info(f"Telegram userbot started as {self.me.first_name} (@{self.me.username})")
            else:
                raise AuthenticationError("Failed to get user info")
                
        except AuthKeyError:
            raise AuthenticationError("Invalid auth key, need re-authentication")
        except UserDeactivatedError:
            raise AuthenticationError("User account is deactivated")
        except Exception as e:
            logger.error(f"Failed to start Telegram userbot: {e}")
            raise ServiceUnavailableError(f"Telegram connection failed: {e}")
    
    async def stop(self):
        """Остановить Telegram клиент"""
        try:
            if self.client.is_connected():
                await self.client.disconnect()
            self.is_connected = False
            self.is_authorized = False
            logger.info("Telegram userbot stopped")
        except Exception as e:
            logger.warning(f"Error stopping Telegram userbot: {e}")
    
    async def is_authenticated(self) -> bool:
        """Проверить, авторизован ли клиент"""
        try:
            if not self.is_connected or not self.client.is_connected():
                return False
            
            # Пытаемся получить информацию о себе
            me = await self.client.get_me()
            return me is not None
            
        except Exception:
            return False
    
    async def get_chat_gifts(
        self,
        user: str,
        visibility: str = "shown",
        exclude_upgraded: bool = False,
        only_upgraded: bool = False,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        Получить подарки из чата пользователя
        
        Args:
            user: ID или username пользователя
            visibility: Видимость подарков (shown/hidden)
            exclude_upgraded: Исключить апгрейженные подарки
            only_upgraded: Только апгрейженные подарки
            limit: Максимальное количество результатов
            offset: Смещение для пагинации
            
        Returns:
            Список подарков пользователя
            
        Raises:
            FloodWaitError: Превышен лимит запросов
            UserNotFoundError: Пользователь не найден
            ServiceUnavailableError: Сервис недоступен
        """
        try:
            # Получаем entity пользователя
            user_entity = await self._get_user_entity(user)
            
            # Здесь будет вызов специфичного для подарков API Telegram
            # Пока используем заглушку, так как точная реализация зависит от Telegram API
            gifts_data = await self._fetch_user_gifts(
                user_entity=user_entity,
                visibility=visibility,
                exclude_upgraded=exclude_upgraded,
                only_upgraded=only_upgraded,
                limit=limit,
                offset=offset
            )
            
            return gifts_data
            
        except FloodWaitError as e:
            logger.warning(f"FloodWait error: wait {e.seconds} seconds")
            raise CustomFloodWaitError(f"FloodWait: {e.seconds} seconds", retry_after=e.seconds)
        
        except Exception as e:
            logger.error(f"Error getting chat gifts: {e}")
            raise ServiceUnavailableError(f"Failed to get gifts: {e}")
    
    async def get_upgraded_gift_details(self, slug: str) -> Optional[Dict[str, Any]]:
        """
        Получить детализацию апгрейженного подарка
        
        Args:
            slug: Slug подарка
            
        Returns:
            Детализация подарка или None если не найден
        """
        try:
            # Здесь будет вызов API для получения деталей апгрейженного подарка
            # Пока используем заглушку
            details = await self._fetch_upgraded_gift_details(slug)
            return details
            
        except FloodWaitError as e:
            raise CustomFloodWaitError(f"FloodWait: {e.seconds} seconds", retry_after=e.seconds)
        
        except Exception as e:
            logger.error(f"Error getting upgraded gift details: {e}")
            raise ServiceUnavailableError(f"Failed to get gift details: {e}")
    
    async def get_gifts_count(
        self,
        user: str,
        visibility: str = "shown"
    ) -> Dict[str, int]:
        """
        Получить количество подарков пользователя
        
        Args:
            user: ID или username пользователя
            visibility: Видимость подарков
            
        Returns:
            Словарь с количеством подарков
        """
        try:
            user_entity = await self._get_user_entity(user)
            
            # Получаем статистику подарков
            counts = await self._fetch_gifts_count(user_entity, visibility)
            return counts
            
        except FloodWaitError as e:
            raise CustomFloodWaitError(f"FloodWait: {e.seconds} seconds", retry_after=e.seconds)
        
        except Exception as e:
            logger.error(f"Error getting gifts count: {e}")
            raise ServiceUnavailableError(f"Failed to get gifts count: {e}")
    
    async def _get_user_entity(self, user: str):
        """Получить entity пользователя по ID или username"""
        try:
            if user.isdigit():
                # Получаем по ID
                entity = await self.client.get_entity(int(user))
            else:
                # Получаем по username
                if not user.startswith('@'):
                    user = f'@{user}'
                entity = await self.client.get_entity(user)
            
            return entity
            
        except ValueError:
            raise UserNotFoundError(f"User not found: {user}")
        except Exception as e:
            logger.error(f"Error getting user entity: {e}")
            raise ServiceUnavailableError(f"Failed to resolve user: {e}")
    
    async def _fetch_user_gifts(
        self,
        user_entity,
        visibility: str,
        exclude_upgraded: bool,
        only_upgraded: bool,
        limit: int,
        offset: int
    ) -> List[Dict[str, Any]]:
        """
        Получить подарки пользователя из Telegram API
        
        ВАЖНО: Это заглушка! Реальная реализация зависит от доступных
        методов Telegram API для получения подарков.
        """
        # TODO: Реализовать получение подарков через Telegram API
        # Возможные варианты:
        # 1. Использовать специальные методы для подарков (если есть)
        # 2. Парсить сообщения в чате с подарками
        # 3. Использовать inline bot API
        
        # Пока возвращаем заглушку
        logger.warning("_fetch_user_gifts is not implemented - returning mock data")
        
        # Мок данные для демонстрации
        mock_gifts = []
        for i in range(min(limit, 5)):  # Ограничиваем количество мок данных
            gift_id = f"mock_gift_{offset + i + 1}"
            is_upgraded = (i % 2 == 0) and not exclude_upgraded
            
            if only_upgraded and not is_upgraded:
                continue
            if exclude_upgraded and is_upgraded:
                continue
            
            mock_gift = {
                "id": gift_id,
                "gift_name": f"Mock Gift {offset + i + 1}",
                "model": "Test Model" if i % 2 == 0 else None,
                "backdrop": "Test Backdrop" if i % 3 == 0 else None,
                "is_upgraded": is_upgraded,
                "visibility": visibility,
                "model_id": f"model_{gift_id}" if is_upgraded else None,
                "collection_name": "Test Collection" if is_upgraded else None,
                "collection_slug": "test-collection" if is_upgraded else None,
                "received_at": datetime.now().isoformat(),
                "pinned": i == 0,  # Первый подарок закреплен
                "price": 100 + i * 10 if is_upgraded else None,
                "currency": "STARS" if is_upgraded else None,
                "metadata": {"source": "mock"}
            }
            
            mock_gifts.append(mock_gift)
        
        return mock_gifts
    
    async def _fetch_upgraded_gift_details(self, slug: str) -> Optional[Dict[str, Any]]:
        """
        Получить детали апгрейженного подарка
        
        ВАЖНО: Это заглушка! Реальная реализация зависит от Telegram API.
        """
        logger.warning("_fetch_upgraded_gift_details is not implemented - returning mock data")
        
        # Мок данные
        if slug.startswith("mock"):
            return {
                "id": f"detail_{slug}",
                "gift_name": f"Detailed {slug}",
                "model": "Detailed Model",
                "backdrop": "Detailed Backdrop",
                "is_upgraded": True,
                "visibility": "shown",
                "model_id": f"model_{slug}",
                "collection_name": "Detailed Collection",
                "collection_slug": slug,
                "received_at": datetime.now().isoformat(),
                "pinned": False,
                "price": 500,
                "currency": "STARS",
                "metadata": {
                    "description": "Detailed gift information",
                    "rarity": "rare",
                    "attributes": {"color": "gold", "theme": "premium"}
                }
            }
        
        return None
    
    async def _fetch_gifts_count(self, user_entity, visibility: str) -> Dict[str, int]:
        """
        Получить количество подарков пользователя
        
        ВАЖНО: Это заглушка!
        """
        logger.warning("_fetch_gifts_count is not implemented - returning mock data")
        
        # Мок данные
        return {
            "total_count": 15,
            "visible_count": 12,
            "upgraded_count": 5
        }
    
    async def health_check(self) -> bool:
        """Проверка здоровья Telegram подключения"""
        try:
            if not self.client.is_connected():
                return False
            
            # Простая проверка - получаем информацию о себе
            me = await self.client.get_me()
            return me is not None
            
        except Exception as e:
            logger.warning(f"Telegram health check failed: {e}")
            return False
