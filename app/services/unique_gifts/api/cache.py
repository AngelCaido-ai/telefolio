"""
Система кэширования для Unique Gifts API
"""
import json
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from redis import Redis
from redis.exceptions import RedisError

from models import GiftsResponse

logger = logging.getLogger(__name__)


class CacheManager:
    """
    Менеджер кэширования с поддержкой:
    - Response cache (короткий TTL для ответов)
    - Metadata cache (долгий TTL для метаданных)
    - Negative cache (для отсутствующих данных)
    - Stale-while-revalidate
    """
    
    def __init__(
        self,
        redis_client: Optional[Redis] = None,
        redis_url: str = "redis://localhost:6379",
        key_prefix: str = "unique_gifts:"
    ):
        self.redis = redis_client or Redis.from_url(redis_url, decode_responses=True)
        self.key_prefix = key_prefix
        
    def _make_key(self, key_type: str, key: str) -> str:
        """Создать полный ключ для Redis"""
        return f"{self.key_prefix}{key_type}:{key}"
    
    async def get_response(self, cache_key: str, allow_stale: bool = False) -> Optional[GiftsResponse]:
        """
        Получить кэшированный ответ
        
        Args:
            cache_key: Ключ кэша
            allow_stale: Разрешить возврат устаревших данных
            
        Returns:
            Кэшированный ответ или None
        """
        try:
            key = self._make_key("response", cache_key)
            
            # Получаем данные и метаданные
            pipe = self.redis.pipeline()
            pipe.get(key)
            pipe.get(f"{key}:meta")
            results = pipe.execute()
            
            data, meta = results
            
            if not data:
                return None
            
            # Проверяем метаданные на свежесть
            if meta and not allow_stale:
                meta_dict = json.loads(meta)
                expires_at = datetime.fromisoformat(meta_dict["expires_at"])
                
                if datetime.now() > expires_at:
                    # Данные устарели, но можем вернуть если allow_stale
                    if not allow_stale:
                        return None
            
            # Десериализуем ответ
            response_dict = json.loads(data)
            return GiftsResponse(**response_dict)
            
        except (RedisError, json.JSONDecodeError, Exception) as e:
            logger.warning(f"Failed to get cached response: {e}")
            return None
    
    async def set_response(self, cache_key: str, response: GiftsResponse, ttl: int = 60):
        """
        Сохранить ответ в кэш
        
        Args:
            cache_key: Ключ кэша
            response: Ответ для кэширования
            ttl: Время жизни в секундах
        """
        try:
            key = self._make_key("response", cache_key)
            
            # Сериализуем ответ
            response_data = response.model_dump_json()
            
            # Метаданные кэша
            meta = {
                "created_at": datetime.now().isoformat(),
                "expires_at": (datetime.now() + timedelta(seconds=ttl)).isoformat(),
                "ttl": ttl
            }
            meta_data = json.dumps(meta)
            
            # Сохраняем с расширенным TTL для stale-while-revalidate
            extended_ttl = ttl * 3  # Храним в 3 раза дольше для stale режима
            
            pipe = self.redis.pipeline()
            pipe.setex(key, extended_ttl, response_data)
            pipe.setex(f"{key}:meta", extended_ttl, meta_data)
            pipe.execute()
            
        except (RedisError, Exception) as e:
            logger.warning(f"Failed to cache response: {e}")
    
    async def get_metadata(self, key: str) -> Optional[Dict[str, Any]]:
        """
        Получить метаданные из долгоживущего кэша
        
        Args:
            key: Ключ метаданных
            
        Returns:
            Словарь с метаданными или None
        """
        try:
            redis_key = self._make_key("metadata", key)
            data = self.redis.get(redis_key)
            
            if data:
                return json.loads(data)
            
        except (RedisError, json.JSONDecodeError, Exception) as e:
            logger.warning(f"Failed to get metadata: {e}")
        
        return None
    
    async def set_metadata(self, key: str, metadata: Dict[str, Any], ttl: int = 3600):
        """
        Сохранить метаданные в долгоживущий кэш
        
        Args:
            key: Ключ метаданных
            metadata: Данные для сохранения
            ttl: Время жизни в секундах (по умолчанию 1 час)
        """
        try:
            redis_key = self._make_key("metadata", key)
            data = json.dumps(metadata)
            self.redis.setex(redis_key, ttl, data)
            
        except (RedisError, Exception) as e:
            logger.warning(f"Failed to cache metadata: {e}")
    
    async def set_negative_cache(self, key: str, ttl: int = 30):
        """
        Установить negative cache (для отсутствующих данных)
        
        Args:
            key: Ключ для negative cache
            ttl: Короткое время жизни (по умолчанию 30 сек)
        """
        try:
            redis_key = self._make_key("negative", key)
            self.redis.setex(redis_key, ttl, "not_found")
            
        except RedisError as e:
            logger.warning(f"Failed to set negative cache: {e}")
    
    async def is_negative_cached(self, key: str) -> bool:
        """
        Проверить, есть ли negative cache для ключа
        
        Args:
            key: Ключ для проверки
            
        Returns:
            True если данные помечены как отсутствующие
        """
        try:
            redis_key = self._make_key("negative", key)
            return bool(self.redis.get(redis_key))
            
        except RedisError as e:
            logger.warning(f"Failed to check negative cache: {e}")
            return False
    
    async def invalidate_pattern(self, pattern: str):
        """
        Инвалидировать ключи по паттерну
        
        Args:
            pattern: Паттерн для поиска ключей (например, "user:123:*")
        """
        try:
            full_pattern = self._make_key("*", pattern)
            keys = self.redis.keys(full_pattern)
            
            if keys:
                self.redis.delete(*keys)
                logger.info(f"Invalidated {len(keys)} cache keys")
                
        except RedisError as e:
            logger.warning(f"Failed to invalidate cache pattern: {e}")
    
    async def clear_all(self):
        """Очистить весь кэш сервиса"""
        try:
            pattern = f"{self.key_prefix}*"
            keys = self.redis.keys(pattern)
            
            if keys:
                self.redis.delete(*keys)
                logger.info(f"Cleared {len(keys)} cache keys")
                
        except RedisError as e:
            logger.warning(f"Failed to clear cache: {e}")
    
    async def get_cache_stats(self) -> Dict[str, Any]:
        """Получить статистику кэша"""
        try:
            pattern = f"{self.key_prefix}*"
            keys = self.redis.keys(pattern)
            
            stats = {
                "total_keys": len(keys),
                "response_keys": len([k for k in keys if ":response:" in k]),
                "metadata_keys": len([k for k in keys if ":metadata:" in k]),
                "negative_keys": len([k for k in keys if ":negative:" in k]),
                "memory_usage": self.redis.memory_usage_for_keys(keys) if keys else 0
            }
            
            return stats
            
        except RedisError as e:
            logger.warning(f"Failed to get cache stats: {e}")
            return {"error": str(e)}
    
    async def close(self):
        """Закрыть соединение с Redis"""
        try:
            if hasattr(self.redis, 'close'):
                await self.redis.close()
        except Exception as e:
            logger.warning(f"Error closing Redis connection: {e}")


class InMemoryCache(CacheManager):
    """
    Простая реализация кэша в памяти для разработки/тестирования
    """
    
    def __init__(self):
        self.data = {}
        self.meta = {}
    
    async def get_response(self, cache_key: str, allow_stale: bool = False) -> Optional[GiftsResponse]:
        key = f"response:{cache_key}"
        
        if key not in self.data:
            return None
        
        # Проверяем свежесть
        if key in self.meta and not allow_stale:
            expires_at = datetime.fromisoformat(self.meta[key]["expires_at"])
            if datetime.now() > expires_at:
                return None
        
        try:
            return GiftsResponse(**self.data[key])
        except Exception as e:
            logger.warning(f"Failed to deserialize cached response: {e}")
            return None
    
    async def set_response(self, cache_key: str, response: GiftsResponse, ttl: int = 60):
        key = f"response:{cache_key}"
        self.data[key] = response.model_dump()
        self.meta[key] = {
            "created_at": datetime.now().isoformat(),
            "expires_at": (datetime.now() + timedelta(seconds=ttl)).isoformat(),
            "ttl": ttl
        }
    
    async def get_metadata(self, key: str) -> Optional[Dict[str, Any]]:
        return self.data.get(f"metadata:{key}")
    
    async def set_metadata(self, key: str, metadata: Dict[str, Any], ttl: int = 3600):
        self.data[f"metadata:{key}"] = metadata
        self.meta[f"metadata:{key}"] = {
            "expires_at": (datetime.now() + timedelta(seconds=ttl)).isoformat()
        }
    
    async def is_negative_cached(self, key: str) -> bool:
        neg_key = f"negative:{key}"
        if neg_key not in self.meta:
            return False
        
        expires_at = datetime.fromisoformat(self.meta[neg_key]["expires_at"])
        return datetime.now() <= expires_at
    
    async def set_negative_cache(self, key: str, ttl: int = 30):
        neg_key = f"negative:{key}"
        self.data[neg_key] = "not_found"
        self.meta[neg_key] = {
            "expires_at": (datetime.now() + timedelta(seconds=ttl)).isoformat()
        }
    
    async def clear_all(self):
        self.data.clear()
        self.meta.clear()
    
    async def close(self):
        pass
