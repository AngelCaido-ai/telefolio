"""
HTTP клиент для работы с Unique Gifts API
"""
import aiohttp
import asyncio
import logging
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class UniqueGift:
    """Уникальный подарок пользователя"""
    unique_key: str
    title: str
    is_upgraded: bool
    model_id: str
    collection_name: Optional[str] = None
    collection_slug: Optional[str] = None
    media_image_url: Optional[str] = None
    media_video_url: Optional[str] = None
    received_at: Optional[datetime] = None
    pinned: bool = False
    price: Optional[float] = None
    currency: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'UniqueGift':
        """Создать объект из словаря API ответа"""
        collection = data.get('collection', {})
        media = data.get('media', {})
        
        received_at = None
        if data.get('received_at'):
            try:
                received_at = datetime.fromisoformat(data['received_at'].replace('Z', '+00:00'))
            except (ValueError, AttributeError):
                pass
        
        return cls(
            unique_key=data['unique_key'],
            title=data['title'],
            is_upgraded=data['is_upgraded'],
            model_id=data['model_id'],
            collection_name=collection.get('name') if collection else None,
            collection_slug=collection.get('slug') if collection else None,
            media_image_url=media.get('image_url') if media else None,
            media_video_url=media.get('video_url') if media else None,
            received_at=received_at,
            pinned=data.get('pinned', False),
            price=data.get('price'),
            currency=data.get('currency')
        )


@dataclass
class GiftsResponse:
    """Ответ API со списком подарков"""
    gifts: List[UniqueGift]
    total_count: int
    has_more: bool
    next_offset: Optional[int] = None
    partial: bool = False
    cache_hit: bool = False

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'GiftsResponse':
        """Создать объект из словаря API ответа"""
        gifts = [UniqueGift.from_dict(gift_data) for gift_data in data.get('gifts', [])]
        
        return cls(
            gifts=gifts,
            total_count=data.get('total_count', 0),
            has_more=data.get('has_more', False),
            next_offset=data.get('next_offset'),
            partial=data.get('partial', False),
            cache_hit=data.get('cache_hit', False)
        )


class GiftsAPIClient:
    """
    HTTP клиент для работы с Unique Gifts API
    
    Обеспечивает:
    - Получение подарков пользователей
    - Обработку ошибок и таймаутов
    - Retry логику
    - Валидацию ответов
    """
    
    def __init__(
        self,
        base_url: str = "http://localhost:8000",
        timeout: int = 30,
        max_retries: int = 2
    ):
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.max_retries = max_retries
        self._session: Optional[aiohttp.ClientSession] = None
    
    @property
    def session(self) -> aiohttp.ClientSession:
        """Получить HTTP сессию (lazy initialization)"""
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=self.timeout)
            self._session = aiohttp.ClientSession(
                timeout=timeout,
                headers={
                    "User-Agent": "TelegramBot/1.0",
                    "Accept": "application/json"
                }
            )
        return self._session
    
    async def get_user_gifts(
        self,
        user: str,
        collection: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
        viewer: Optional[str] = None
    ) -> Optional[GiftsResponse]:
        """
        Получить подарки пользователя
        
        Args:
            user: ID или username пользователя
            collection: Фильтр по коллекции (название или slug)
            limit: Количество результатов (1-100)
            offset: Смещение для пагинации
            viewer: ID пользователя, который просматривает
            
        Returns:
            Ответ с подарками или None при ошибке
        """
        params = {
            "limit": min(limit, 100),
            "offset": max(offset, 0)
        }
        
        if collection:
            params["collection"] = collection
        
        if viewer:
            params["viewer"] = viewer
        
        url = f"{self.base_url}/users/{user}/gifts"
        
        for attempt in range(self.max_retries + 1):
            try:
                async with self.session.get(url, params=params) as response:
                    
                    # Логируем запрос
                    logger.info(f"GET {url} -> {response.status}")
                    
                    if response.status == 200:
                        data = await response.json()
                        return GiftsResponse.from_dict(data)
                    
                    elif response.status == 206:  # Partial Content
                        data = await response.json()
                        gifts_response = GiftsResponse.from_dict(data)
                        logger.warning(f"Partial response received for user {user}")
                        return gifts_response
                    
                    elif response.status == 404:
                        logger.warning(f"User not found: {user}")
                        return None
                    
                    elif response.status == 503:
                        # Service Unavailable - retry
                        if attempt < self.max_retries:
                            await asyncio.sleep(1.0 * (attempt + 1))
                            continue
                        logger.error(f"Service unavailable after {self.max_retries} retries")
                        return None
                    
                    else:
                        error_text = await response.text()
                        logger.error(f"HTTP {response.status}: {error_text}")
                        return None
            
            except asyncio.TimeoutError:
                logger.warning(f"Request timeout (attempt {attempt + 1})")
                if attempt < self.max_retries:
                    await asyncio.sleep(0.5 * (attempt + 1))
                    continue
                return None
            
            except aiohttp.ClientError as e:
                logger.error(f"HTTP client error: {e}")
                if attempt < self.max_retries:
                    await asyncio.sleep(0.5 * (attempt + 1))
                    continue
                return None
            
            except Exception as e:
                logger.error(f"Unexpected error: {e}")
                return None
        
        return None
    
    async def get_service_health(self) -> Dict[str, Any]:
        """
        Проверить здоровье сервиса
        
        Returns:
            Статус сервиса или пустой словарь при ошибке
        """
        try:
            url = f"{self.base_url}/health"
            
            async with self.session.get(url, timeout=aiohttp.ClientTimeout(total=5)) as response:
                if response.status in [200, 206, 503]:
                    return await response.json()
                else:
                    return {"status": "error", "details": f"HTTP {response.status}"}
        
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {"status": "error", "details": str(e)}
    
    async def is_service_available(self) -> bool:
        """
        Проверить доступность сервиса
        
        Returns:
            True если сервис доступен
        """
        health = await self.get_service_health()
        return health.get("status") in ["healthy", "degraded"]
    
    async def get_collections_list(self) -> List[str]:
        """
        Получить список доступных коллекций
        
        Пока что возвращает фиксированный список, 
        в будущем можно добавить отдельный API эндпойнт
        
        Returns:
            Список названий коллекций
        """
        # Популярные коллекции подарков Telegram
        return [
            "Snoop Dogg",
            "Goblins",
            "Pepe",
            "Stellar Rocket",
            "Christmas",
            "New Year",
            "Halloween",
            "Easter",
            "Valentine",
            "Birthday"
        ]
    
    def format_gift_info(self, gift: UniqueGift, show_details: bool = True) -> str:
        """
        Форматировать информацию о подарке для отображения
        
        Args:
            gift: Объект подарка
            show_details: Показывать ли детальную информацию
            
        Returns:
            Отформатированная строка
        """
        # Базовая информация
        result = f"🎁 <b>{gift.title}</b>\n"
        
        # Статусы
        status_parts = []
        if gift.pinned:
            status_parts.append("📌 Закреплен")
        if gift.is_upgraded:
            status_parts.append("💎 Апгрейжен")
        
        if status_parts:
            result += f"   {' | '.join(status_parts)}\n"
        
        # Коллекция
        if gift.collection_name:
            result += f"   📦 <i>{gift.collection_name}</i>\n"
        
        # Цена
        if gift.price and gift.currency:
            price_emoji = "💰" if gift.currency == "STARS" else "💎" if gift.currency == "TON" else "💵"
            result += f"   {price_emoji} {gift.price:,.0f} {gift.currency}\n"
        
        # Детальная информация
        if show_details:
            if gift.received_at:
                date_str = gift.received_at.strftime("%d.%m.%Y")
                result += f"   📅 Получен: {date_str}\n"
            
            result += f"   🆔 <code>{gift.model_id}</code>\n"
        
        return result.rstrip()
    
    def format_gifts_list(
        self, 
        gifts_response: GiftsResponse, 
        current_offset: int = 0,
        max_display: int = 10
    ) -> str:
        """
        Форматировать список подарков для отображения
        
        Args:
            gifts_response: Ответ API с подарками
            current_offset: Текущее смещение
            max_display: Максимальное количество подарков для отображения
            
        Returns:
            Отформатированная строка
        """
        if not gifts_response.gifts:
            return "🤷‍♂️ Подарки не найдены"
        
        # Заголовок
        result = f"🎁 <b>Ваши подарки</b>\n"
        
        # Статистика
        total = gifts_response.total_count
        shown_from = current_offset + 1
        shown_to = min(current_offset + len(gifts_response.gifts), total)
        
        result += f"📊 Показано {shown_from}-{shown_to} из {total}\n"
        
        # Информация о кэше и частичных данных
        info_parts = []
        if gifts_response.cache_hit:
            info_parts.append("⚡ из кэша")
        if gifts_response.partial:
            info_parts.append("⚠️ частичные данные")
        
        if info_parts:
            result += f"ℹ️ {' | '.join(info_parts)}\n"
        
        result += "\n"
        
        # Список подарков
        for i, gift in enumerate(gifts_response.gifts[:max_display], 1):
            result += f"{i}. {self.format_gift_info(gift, show_details=False)}\n\n"
        
        # Если есть еще подарки
        if len(gifts_response.gifts) > max_display:
            remaining = len(gifts_response.gifts) - max_display
            result += f"... и еще {remaining} подарков\n"
        
        return result.rstrip()
    
    async def close(self):
        """Закрыть HTTP сессию"""
        if self._session and not self._session.closed:
            await self._session.close()
