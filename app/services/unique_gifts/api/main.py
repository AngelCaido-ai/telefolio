"""
Основной класс Unique Gifts API сервиса
"""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from decimal import Decimal

from models import (
    GiftsRequest, GiftsResponse, UniqueGift, GiftCollection, 
    CacheKey, RawGift, ServiceHealth
)
from .cache import CacheManager
from .processor import GiftProcessor
from .data_client import DataServiceClient
from exceptions import ServiceUnavailableError, ValidationError

logger = logging.getLogger(__name__)


class UniqueGiftsAPI:
    """
    Основной сервис для получения уникальных подарков пользователей.
    
    Выполняет следующие функции:
    1. Получение данных от Data Service
    2. Нормализация и дедупликация
    3. Фильтрация по коллекциям
    4. Кэширование результатов
    5. Обработка ошибок и деградация
    """
    
    def __init__(
        self,
        data_service_url: str,
        cache_manager: Optional[CacheManager] = None,
        response_cache_ttl: int = 60,
        metadata_cache_ttl: int = 3600
    ):
        self.data_client = DataServiceClient(data_service_url)
        self.cache_manager = cache_manager or CacheManager()
        self.processor = GiftProcessor()
        self.response_cache_ttl = response_cache_ttl
        self.metadata_cache_ttl = metadata_cache_ttl
        
        # Статистика сервиса
        self.start_time = datetime.now()
        self.request_count = 0
        self.error_count = 0
        self.cache_hits = 0
        self.total_response_time = 0.0
        
    async def get_user_gifts(self, request: GiftsRequest) -> GiftsResponse:
        """
        Получить уникальные подарки пользователя
        
        Args:
            request: Параметры запроса
            
        Returns:
            Ответ с уникальными подарками
        """
        start_time = datetime.now()
        self.request_count += 1
        
        try:
            # 1. Проверяем кэш
            cache_key = self._build_cache_key(request)
            cached_response = await self._get_cached_response(cache_key)
            
            if cached_response:
                self.cache_hits += 1
                cached_response.cache_hit = True
                return cached_response
            
            # 2. Получаем данные от Data Service
            raw_gifts = await self._fetch_raw_gifts(request)
            
            # 3. Обрабатываем и нормализуем данные
            unique_gifts = await self._process_gifts(raw_gifts, request)
            
            # 4. Формируем ответ
            response = GiftsResponse(
                gifts=unique_gifts,
                total_count=len(unique_gifts),
                has_more=len(unique_gifts) >= request.limit,
                next_offset=request.offset + len(unique_gifts) if len(unique_gifts) >= request.limit else None,
                partial=False,
                cache_hit=False
            )
            
            # 5. Сохраняем в кэш
            await self._cache_response(cache_key, response)
            
            return response
            
        except ServiceUnavailableError as e:
            # Пытаемся вернуть устаревший кэш
            logger.warning(f"Data service unavailable: {e}")
            stale_response = await self._get_stale_cached_response(cache_key)
            
            if stale_response:
                stale_response.partial = True
                stale_response.cache_hit = True
                return stale_response
            
            # Возвращаем пустой ответ
            return GiftsResponse(
                gifts=[],
                total_count=0,
                has_more=False,
                partial=True
            )
            
        except Exception as e:
            self.error_count += 1
            logger.error(f"Error processing gifts request: {e}")
            
            # Пытаемся вернуть кэш при любой ошибке
            cached_response = await self._get_cached_response(cache_key, allow_stale=True)
            if cached_response:
                cached_response.partial = True
                return cached_response
            
            raise
            
        finally:
            # Обновляем статистику
            response_time = (datetime.now() - start_time).total_seconds()
            self.total_response_time += response_time
    
    async def _fetch_raw_gifts(self, request: GiftsRequest) -> List[RawGift]:
        """Получить сырые данные подарков от Data Service"""
        tasks = []
        
        # Получаем обычные видимые подарки
        tasks.append(
            self.data_client.get_chat_gifts(
                user=request.user,
                visibility="shown",
                exclude_upgraded=True,
                limit=1000  # Получаем все для правильной дедупликации
            )
        )
        
        # Получаем апгрейженные подарки
        tasks.append(
            self.data_client.get_chat_gifts(
                user=request.user,
                visibility="shown",
                only_upgraded=True,
                limit=1000
            )
        )
        
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        
        all_gifts = []
        for response in responses:
            if isinstance(response, Exception):
                logger.warning(f"Failed to fetch gifts: {response}")
                continue
            all_gifts.extend(response.gifts)
        
        if not all_gifts and any(isinstance(r, Exception) for r in responses):
            raise ServiceUnavailableError("Failed to fetch gifts from data service")
        
        return all_gifts
    
    async def _process_gifts(self, raw_gifts: List[RawGift], request: GiftsRequest) -> List[UniqueGift]:
        """Обработать и дедуплицировать подарки"""
        # 1. Дедупликация по model_id
        unique_gifts_map = {}
        
        for gift in raw_gifts:
            key = self._build_uniqueness_key(gift)
            
            if key in unique_gifts_map:
                # Выбираем лучший экземпляр по приоритету
                existing = unique_gifts_map[key]
                if self._is_better_gift(gift, existing):
                    unique_gifts_map[key] = gift
            else:
                unique_gifts_map[key] = gift
        
        # 2. Фильтрация по коллекции
        filtered_gifts = []
        for gift in unique_gifts_map.values():
            if await self._matches_collection_filter(gift, request.collection):
                filtered_gifts.append(gift)
        
        # 3. Сортировка (pinned → upgraded → по названию)
        filtered_gifts.sort(key=lambda g: (
            not g.pinned,  # pinned в начале
            not g.is_upgraded,  # upgraded после pinned
            g.gift_name.lower() if g.gift_name else ""
        ))
        
        # 4. Пагинация
        start_idx = request.offset
        end_idx = start_idx + request.limit
        paginated_gifts = filtered_gifts[start_idx:end_idx]
        
        # 5. Преобразование в UniqueGift
        result = []
        for gift in paginated_gifts:
            unique_gift = await self._convert_to_unique_gift(gift)
            result.append(unique_gift)
        
        return result
    
    def _build_uniqueness_key(self, gift: RawGift) -> str:
        """Построить ключ уникальности для подарка"""
        if gift.is_upgraded and gift.model_id:
            return f"model:{gift.model_id}"
        
        # Для обычных подарков используем комбинацию полей
        parts = [gift.gift_name or "unknown"]
        if gift.model:
            parts.append(gift.model)
        if gift.backdrop:
            parts.append(gift.backdrop)
        
        return f"base:{':'.join(parts).lower()}"
    
    def _is_better_gift(self, new_gift: RawGift, existing_gift: RawGift) -> bool:
        """Определить, является ли новый подарок лучше существующего"""
        # Приоритет: pinned → upgraded → свежее received_at
        
        if new_gift.pinned and not existing_gift.pinned:
            return True
        if existing_gift.pinned and not new_gift.pinned:
            return False
        
        if new_gift.is_upgraded and not existing_gift.is_upgraded:
            return True
        if existing_gift.is_upgraded and not new_gift.is_upgraded:
            return False
        
        # Если равные по приоритету, выбираем более свежий
        if new_gift.received_at and existing_gift.received_at:
            return new_gift.received_at > existing_gift.received_at
        
        return bool(new_gift.received_at and not existing_gift.received_at)
    
    async def _matches_collection_filter(self, gift: RawGift, collection_filter: Optional[str]) -> bool:
        """Проверить, соответствует ли подарок фильтру коллекции"""
        if not collection_filter:
            return True
        
        filter_lower = collection_filter.lower().strip()
        
        # Проверяем по имени коллекции
        if gift.collection_name:
            if filter_lower in gift.collection_name.lower():
                return True
        
        # Проверяем по slug коллекции
        if gift.collection_slug:
            if filter_lower in gift.collection_slug.lower():
                return True
        
        # Проверяем по названию подарка (fallback)
        if gift.gift_name:
            if filter_lower in gift.gift_name.lower():
                return True
        
        return False
    
    async def _convert_to_unique_gift(self, raw_gift: RawGift) -> UniqueGift:
        """Преобразовать сырой подарок в UniqueGift"""
        collection = None
        if raw_gift.collection_name or raw_gift.collection_slug:
            collection = GiftCollection(
                name=raw_gift.collection_name or raw_gift.collection_slug or "",
                slug=raw_gift.collection_slug or raw_gift.collection_name or ""
            )
        
        title = raw_gift.gift_name or "Unknown Gift"
        if raw_gift.model:
            title += f" {raw_gift.model}"
        if raw_gift.backdrop:
            title += f" {raw_gift.backdrop}"
        
        return UniqueGift(
            unique_key=self._build_uniqueness_key(raw_gift),
            title=title,
            is_upgraded=raw_gift.is_upgraded,
            model_id=raw_gift.model_id or raw_gift.id,
            collection=collection,
            media=raw_gift.metadata.get("media") if raw_gift.metadata else None,
            received_at=raw_gift.received_at,
            pinned=raw_gift.pinned,
            price=raw_gift.price,
            currency=raw_gift.currency
        )
    
    def _build_cache_key(self, request: GiftsRequest) -> CacheKey:
        """Построить ключ для кэширования"""
        return CacheKey(
            viewer=request.viewer or "anonymous",
            user=request.user,
            collection_filter=request.collection
        )
    
    async def _get_cached_response(self, cache_key: CacheKey, allow_stale: bool = False) -> Optional[GiftsResponse]:
        """Получить ответ из кэша"""
        if not self.cache_manager:
            return None
        
        try:
            return await self.cache_manager.get_response(cache_key.to_string(), allow_stale=allow_stale)
        except Exception as e:
            logger.warning(f"Cache get failed: {e}")
            return None
    
    async def _get_stale_cached_response(self, cache_key: CacheKey) -> Optional[GiftsResponse]:
        """Получить устаревший ответ из кэша (для деградации)"""
        return await self._get_cached_response(cache_key, allow_stale=True)
    
    async def _cache_response(self, cache_key: CacheKey, response: GiftsResponse):
        """Сохранить ответ в кэш"""
        if not self.cache_manager:
            return
        
        try:
            await self.cache_manager.set_response(
                cache_key.to_string(), 
                response, 
                ttl=self.response_cache_ttl
            )
        except Exception as e:
            logger.warning(f"Cache set failed: {e}")
    
    async def get_health(self) -> ServiceHealth:
        """Получить состояние здоровья сервиса"""
        uptime = (datetime.now() - self.start_time).total_seconds()
        error_rate = self.error_count / max(self.request_count, 1)
        avg_response_time = self.total_response_time / max(self.request_count, 1)
        
        # Проверяем доступность Data Service
        data_service_healthy = await self.data_client.health_check()
        
        if error_rate > 0.5:
            status = "unhealthy"
        elif error_rate > 0.1 or not data_service_healthy:
            status = "degraded"
        else:
            status = "healthy"
        
        return ServiceHealth(
            service_name="unique_gifts_api",
            status=status,
            uptime=uptime,
            error_rate=error_rate,
            avg_response_time=avg_response_time,
            details={
                "requests_total": self.request_count,
                "errors_total": self.error_count,
                "cache_hits": self.cache_hits,
                "cache_hit_rate": self.cache_hits / max(self.request_count, 1),
                "data_service_healthy": data_service_healthy
            }
        )
    
    async def clear_cache(self):
        """Очистить кэш сервиса"""
        if self.cache_manager:
            await self.cache_manager.clear_all()
    
    async def close(self):
        """Закрыть соединения сервиса"""
        await self.data_client.close()
        if self.cache_manager:
            await self.cache_manager.close()
