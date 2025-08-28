"""
Сервис авторизации для Portals API
"""
import asyncio
import logging
from typing import Optional
from urllib.parse import unquote
from datetime import datetime, timedelta

from pyrogram import Client
from pyrogram.raw.functions.messages import RequestAppWebView
from pyrogram.raw.types import InputBotAppShortName, InputUser

from config import settings
from .portals_models import PortalsAuthToken

logger = logging.getLogger(__name__)


class PortalsAuthService:
    """Сервис для получения токена авторизации Portals API"""
    
    def __init__(self, api_id: int, api_hash: str):
        self.api_id = api_id
        self.api_hash = api_hash
        self._client: Optional[Client] = None
        self._cached_token: Optional[PortalsAuthToken] = None
    
    async def get_auth_token(self, force_refresh: bool = False) -> str:
        """
        Получить токен авторизации для Portals API
        
        Args:
            force_refresh: Принудительно обновить токен
            
        Returns:
            Токен авторизации в формате "tma <token>"
        """
        # Проверяем кэшированный токен
        # Сначала пробуем прочитать полный токен из файла
        try:
            import os
            token_file = os.path.join(os.path.dirname(__file__), '..', '..', 'portals_token.txt')
            if os.path.exists(token_file):
                with open(token_file, 'r', encoding='utf-8') as f:
                    file_token = f.read().strip()
                if file_token and len(file_token) > 500:  # Проверяем, что токен полный
                    logger.info("Используем токен из файла portals_token.txt")
                    return file_token
        except Exception as e:
            logger.warning(f"Не удалось прочитать токен из файла: {e}")
        
        # Если файл не найден или токен обрезан, используем токен из конфигурации
        from config import settings
        if settings.portals_auth_token:
            logger.info("Используем сохраненный токен из конфигурации")
            return settings.portals_auth_token
        
        if not force_refresh and self._cached_token and not self._cached_token.is_expired:
            logger.debug("Используем кэшированный токен авторизации")
            return self._cached_token.token
        
        logger.info("Получаем новый токен авторизации для Portals API")
        
        try:
            token = await self._get_fresh_token()
            
            # Кэшируем токен на 24 часа (время действия неизвестно, но точно более суток)
            self._cached_token = PortalsAuthToken(
                token=token,
                expires_at=datetime.now() + timedelta(hours=24)
            )
            
            logger.info("Токен авторизации успешно получен")
            return token
            
        except Exception as e:
            logger.error(f"Ошибка получения токена авторизации: {e}")
            raise
    
    async def _get_fresh_token(self) -> str:
        """Получить свежий токен через Telegram API"""
        if not self._client:
            # Используем временную директорию для файлов сессии
            import tempfile
            import os
            temp_dir = tempfile.mkdtemp()
            self._client = Client(
                'portals_auth', 
                api_id=self.api_id, 
                api_hash=self.api_hash, 
                workdir=temp_dir,
                in_memory=True  # Используем память вместо файлов
            )
        
        try:
            # Для работы с Portals API используем токен бота
            # Создаем клиент с токеном бота вместо API ключей
            bot_token = "YOUR_BOT_TOKEN_HERE"  # Замените на реальный токен бота
            
            async with self._client:
                # Получаем информацию о боте Portals
                bot_entity = await self._client.get_users('portals')
                bot = InputUser(user_id=bot_entity.id, access_hash=bot_entity.raw.access_hash)
            peer = await self._client.resolve_peer('portals')
            
            # Создаем приложение для веб-вью
            bot_app = InputBotAppShortName(bot_id=bot, short_name='market')
            
            # Запрашиваем веб-вью
            web_view = await self._client.invoke(
                RequestAppWebView(
                    peer=peer,
                    app=bot_app,
                    platform="android",
                )
            )
            
            # Извлекаем токен из URL
            if 'tgWebAppData=' not in web_view.url:
                raise ValueError("Не удалось найти tgWebAppData в URL веб-вью")
            
            init_data = unquote(
                web_view.url.split('tgWebAppData=', 1)[1].split('&tgWebAppVersion', 1)[0]
            )
            
            token = f'tma {init_data}'
            return token
            
        except Exception as e:
            logger.error(f"Ошибка при получении токена через Telegram API: {e}")
            raise
    
    async def close(self):
        """Закрыть клиент Telegram"""
        if self._client:
            await self._client.stop()
            self._client = None
    
    def clear_cache(self):
        """Очистить кэшированный токен"""
        self._cached_token = None
        logger.info("Кэш токена авторизации очищен")


# Глобальный экземпляр сервиса авторизации
_portals_auth_service: Optional[PortalsAuthService] = None


def get_portals_auth_service() -> PortalsAuthService:
    """Получить глобальный экземпляр сервиса авторизации"""
    global _portals_auth_service
    
    if _portals_auth_service is None:
        # Получаем API ID и Hash из переменных окружения
        api_id = getattr(settings, 'telegram_api_id', None)
        api_hash = getattr(settings, 'telegram_api_hash', None)
        
        if not api_id or not api_hash:
            raise ValueError(
                "Необходимо указать TELEGRAM_API_ID и TELEGRAM_API_HASH в переменных окружения"
            )
        
        _portals_auth_service = PortalsAuthService(api_id, api_hash)
    
    return _portals_auth_service


async def cleanup_portals_auth():
    """Очистить ресурсы сервиса авторизации"""
    global _portals_auth_service
    
    if _portals_auth_service:
        await _portals_auth_service.close()
        _portals_auth_service = None
