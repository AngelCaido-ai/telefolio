"""
Основной класс Gifts Data Service - userbot сервис
"""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from pathlib import Path

from models import (
    RawGiftsRequest, RawGiftsResponse, 
    UpgradedGiftRequest, UpgradedGiftResponse,
    GiftsCountRequest, GiftsCountResponse,
    RawGift, ServiceHealth
)
from .telegram_client import TelegramUserbot
from .session_manager import SessionManager
from .flood_handler import FloodWaitHandler
from exceptions import ServiceUnavailableError, AuthenticationError

logger = logging.getLogger(__name__)


class GiftsDataService:
    """
    Сервис для получения данных подарков через Telegram userbot
    
    Функции:
    - Управление Telegram userbot-сессией
    - Получение подарков пользователей через Telegram API
    - Обработка FloodWait и rate limiting
    - Кэширование метаданных
    - Мониторинг здоровья сессии
    """
    
    def __init__(
        self,
        api_id: int,
        api_hash: str,
        session_file: Optional[str] = None,
        phone: Optional[str] = None,
        flood_wait_threshold: int = 300,  # 5 минут
        metadata_cache_ttl: int = 3600   # 1 час
    ):
        self.api_id = api_id
        self.api_hash = api_hash
        self.session_file = session_file
        self.phone = phone
        
        # Компоненты сервиса
        self.session_manager = SessionManager(session_file)
        self.flood_handler = FloodWaitHandler(flood_wait_threshold)
        self.telegram_client: Optional[TelegramUserbot] = None
        
        # Кэш метаданных
        self.metadata_cache: Dict[str, Dict[str, Any]] = {}
        self.metadata_cache_ttl = metadata_cache_ttl
        self.metadata_timestamps: Dict[str, datetime] = {}
        
        # Статистика
        self.start_time = datetime.now()
        self.requests_count = 0
        self.flood_wait_count = 0
        self.errors_count = 0
        self.last_request_time: Optional[datetime] = None
        
        # Статус Telegram подключения
        self._telegram_ready = False
        
    async def start(self):
        """Запустить сервис"""
        logger.info("Starting Gifts Data Service...")
        
        try:
            # Инициализация Telegram клиента (без подключения)
            self.telegram_client = TelegramUserbot(
                api_id=self.api_id,
                api_hash=self.api_hash,
                session_file=self.session_file,
                phone=self.phone
            )
            
            # Попытка подключения к Telegram (не критична для запуска)
            try:
                await self.telegram_client.start()
                if await self.telegram_client.is_authenticated():
                    logger.info("Telegram userbot is authenticated and ready")
                    self._telegram_ready = True
                else:
                    logger.warning("Telegram userbot is not authenticated. Session initialization required.")
                    self._telegram_ready = False
            except Exception as telegram_error:
                logger.warning(f"Telegram connection failed: {telegram_error}. Service will start in limited mode.")
                self._telegram_ready = False
            
            logger.info("Gifts Data Service started successfully")
            
        except Exception as e:
            logger.error(f"Failed to start Gifts Data Service: {e}")
            raise ServiceUnavailableError(f"Service startup failed: {e}")
    
    async def stop(self):
        """Остановить сервис"""
        logger.info("Stopping Gifts Data Service...")
        
        if self.telegram_client:
            await self.telegram_client.stop()
        
        await self.session_manager.close()
        
        logger.info("Gifts Data Service stopped")
    
    async def get_chat_gifts(self, request: RawGiftsRequest) -> RawGiftsResponse:
        """
        Получить подарки пользователя
        
        Args:
            request: Параметры запроса
            
        Returns:
            Список подарков пользователя
            
        Raises:
            ServiceUnavailableError: Сервис недоступен
        """
        self.requests_count += 1
        self.last_request_time = datetime.now()
        
        # Проверка готовности Telegram подключения
        if not self._telegram_ready:
            raise ServiceUnavailableError("Telegram userbot is not ready. Session initialization required.")
        
        try:
            # Проверяем доступность клиента
            if not self.telegram_client or not await self.telegram_client.is_authenticated():
                raise ServiceUnavailableError("Telegram client not available")
            
            # Проверяем FloodWait
            if await self.flood_handler.should_wait():
                wait_time = await self.flood_handler.get_wait_time()
                raise ServiceUnavailableError(f"FloodWait active, wait {wait_time} seconds")
            
            # Получаем подарки через Telegram API
            raw_gifts = await self._fetch_gifts_from_telegram(request)
            
            # Обогащаем метаданными из кэша
            enriched_gifts = await self._enrich_gifts_metadata(raw_gifts)
            
            return RawGiftsResponse(
                gifts=enriched_gifts,
                total_count=len(enriched_gifts),
                has_more=len(enriched_gifts) >= request.limit,
                next_offset=request.offset + len(enriched_gifts) if len(enriched_gifts) >= request.limit else None,
                source="telegram_api",
                cached=False
            )
            
        except Exception as e:
            self.errors_count += 1
            
            if "FloodWait" in str(e):
                self.flood_wait_count += 1
                await self.flood_handler.handle_flood_wait(e)
            
            logger.error(f"Error getting chat gifts: {e}")
            raise
    
    async def get_upgraded_gift(self, request: UpgradedGiftRequest) -> UpgradedGiftResponse:
        """
        Получить детализацию апгрейженного подарка
        
        Args:
            request: Параметры запроса с slug
            
        Returns:
            Детализация подарка
        """
        self.requests_count += 1
        self.last_request_time = datetime.now()
        
        try:
            # Проверяем кэш метаданных
            cached_gift = self._get_cached_metadata(request.slug)
            if cached_gift:
                return UpgradedGiftResponse(
                    gift=RawGift(**cached_gift),
                    found=True,
                    cached=True
                )
            
            # Получаем из Telegram API
            if not self.telegram_client:
                raise ServiceUnavailableError("Telegram client not available")
            
            gift_data = await self.telegram_client.get_upgraded_gift_details(request.slug)
            
            if gift_data:
                # Сохраняем в кэш метаданных
                self._cache_metadata(request.slug, gift_data)
                
                return UpgradedGiftResponse(
                    gift=RawGift(**gift_data),
                    found=True,
                    cached=False
                )
            else:
                return UpgradedGiftResponse(
                    gift=None,
                    found=False,
                    cached=False
                )
                
        except Exception as e:
            self.errors_count += 1
            logger.error(f"Error getting upgraded gift: {e}")
            raise
    
    async def get_chat_gifts_count(self, request: GiftsCountRequest) -> GiftsCountResponse:
        """
        Получить количество подарков пользователя
        
        Args:
            request: Параметры запроса
            
        Returns:
            Количество подарков
        """
        self.requests_count += 1
        self.last_request_time = datetime.now()
        
        # Проверка готовности Telegram подключения
        if not self._telegram_ready:
            raise ServiceUnavailableError("Telegram userbot is not ready. Session initialization required.")
        
        try:
            if not self.telegram_client:
                raise ServiceUnavailableError("Telegram client not available")
            
            counts = await self.telegram_client.get_gifts_count(
                user=request.user,
                visibility=request.visibility
            )
            
            return GiftsCountResponse(**counts)
            
        except Exception as e:
            self.errors_count += 1
            logger.error(f"Error getting gifts count: {e}")
            raise
    
    async def _fetch_gifts_from_telegram(self, request: RawGiftsRequest) -> List[RawGift]:
        """Получить подарки из Telegram API"""
        if not self.telegram_client:
            raise ServiceUnavailableError("Telegram client not available")
        
        # Вызов метода Telegram API
        gifts_data = await self.telegram_client.get_chat_gifts(
            user=request.user,
            visibility=request.visibility,
            exclude_upgraded=request.exclude_upgraded,
            only_upgraded=request.only_upgraded,
            limit=request.limit,
            offset=request.offset
        )
        
        # Конвертация в RawGift объекты
        gifts = []
        for gift_data in gifts_data:
            try:
                gift = RawGift(**gift_data)
                gifts.append(gift)
            except Exception as e:
                logger.warning(f"Failed to parse gift data: {e}")
                continue
        
        return gifts
    
    async def _enrich_gifts_metadata(self, gifts: List[RawGift]) -> List[RawGift]:
        """Обогатить подарки метаданными из кэша"""
        enriched = []
        
        for gift in gifts:
            # Пытаемся найти дополнительные метаданные
            cache_key = self._make_metadata_key(gift)
            cached_data = self._get_cached_metadata(cache_key)
            
            if cached_data:
                # Объединяем данные
                gift_dict = gift.model_dump()
                gift_dict.update(cached_data)
                enriched_gift = RawGift(**gift_dict)
                enriched.append(enriched_gift)
            else:
                enriched.append(gift)
        
        return enriched
    
    def _make_metadata_key(self, gift: RawGift) -> str:
        """Создать ключ для кэша метаданных"""
        if gift.model_id:
            return f"model:{gift.model_id}"
        
        parts = [gift.gift_name or "unknown"]
        if gift.model:
            parts.append(gift.model)
        if gift.backdrop:
            parts.append(gift.backdrop)
        
        return f"gift:{'_'.join(parts).lower()}"
    
    def _get_cached_metadata(self, key: str) -> Optional[Dict[str, Any]]:
        """Получить метаданные из кэша"""
        if key not in self.metadata_cache:
            return None
        
        # Проверяем TTL
        if key in self.metadata_timestamps:
            cache_time = self.metadata_timestamps[key]
            if datetime.now() - cache_time > timedelta(seconds=self.metadata_cache_ttl):
                # Удаляем устаревшие данные
                del self.metadata_cache[key]
                del self.metadata_timestamps[key]
                return None
        
        return self.metadata_cache[key]
    
    def _cache_metadata(self, key: str, data: Dict[str, Any]):
        """Сохранить метаданные в кэш"""
        self.metadata_cache[key] = data
        self.metadata_timestamps[key] = datetime.now()
        
        # Ограничиваем размер кэша
        if len(self.metadata_cache) > 10000:
            # Удаляем старые записи
            oldest_keys = sorted(
                self.metadata_timestamps.keys(),
                key=lambda k: self.metadata_timestamps[k]
            )[:1000]
            
            for old_key in oldest_keys:
                self.metadata_cache.pop(old_key, None)
                self.metadata_timestamps.pop(old_key, None)
    
    async def get_health(self) -> ServiceHealth:
        """Получить состояние здоровья сервиса"""
        uptime = (datetime.now() - self.start_time).total_seconds()
        error_rate = self.errors_count / max(self.requests_count, 1)
        
        # Проверяем состояние Telegram клиента
        telegram_healthy = self._telegram_ready
        if self.telegram_client and self._telegram_ready:
            try:
                telegram_healthy = await self.telegram_client.is_authenticated()
            except Exception:
                telegram_healthy = False
        
        # Определяем статус
        if not self._telegram_ready:
            status = "degraded"  # Сервис работает, но Telegram не готов
        elif not telegram_healthy:
            status = "unhealthy"
        elif error_rate > 0.5 or await self.flood_handler.should_wait():
            status = "degraded"
        else:
            status = "healthy"
        
        return ServiceHealth(
            service_name="gifts_data_service",
            status=status,
            uptime=uptime,
            last_request=self.last_request_time,
            error_rate=error_rate,
            details={
                "requests_total": self.requests_count,
                "errors_total": self.errors_count,
                "flood_wait_count": self.flood_wait_count,
                "telegram_authenticated": telegram_healthy,
                "metadata_cache_size": len(self.metadata_cache),
                "flood_wait_active": await self.flood_handler.should_wait()
            }
        )
    
    async def clear_metadata_cache(self):
        """Очистить кэш метаданных"""
        self.metadata_cache.clear()
        self.metadata_timestamps.clear()
        logger.info("Metadata cache cleared")
