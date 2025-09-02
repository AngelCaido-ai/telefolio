"""
Модели данных для сервиса уникальных подарков
"""
from datetime import datetime
from decimal import Decimal
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class GiftCollection(BaseModel):
    """Информация о коллекции подарка"""
    name: str
    slug: str


class UniqueGift(BaseModel):
    """Уникальный подарок пользователя"""
    unique_key: str = Field(description="Уникальный ключ подарка")
    title: str = Field(description="Название подарка")
    is_upgraded: bool = Field(default=False, description="Является ли подарок апгрейженным")
    model_id: str = Field(description="ID модели подарка")
    collection: Optional[GiftCollection] = Field(None, description="Информация о коллекции")
    media: Optional[Dict[str, Any]] = Field(None, description="Медиа файлы подарка")
    received_at: Optional[datetime] = Field(None, description="Время получения подарка")
    pinned: bool = Field(default=False, description="Закреплен ли подарок")
    price: Optional[Decimal] = Field(None, description="Текущая цена подарка")
    currency: Optional[str] = Field(None, description="Валюта цены")


class RawGift(BaseModel):
    """Сырые данные подарка от Telegram API"""
    id: str
    gift_name: str
    model: Optional[str] = None
    backdrop: Optional[str] = None
    is_upgraded: bool = False
    visibility: str = "shown"
    model_id: Optional[str] = None
    collection_name: Optional[str] = None
    collection_slug: Optional[str] = None
    received_at: Optional[datetime] = None
    pinned: bool = False
    price: Optional[Decimal] = None
    currency: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class GiftsRequest(BaseModel):
    """Запрос получения подарков пользователя"""
    user: str = Field(description="ID или username пользователя")
    collection: Optional[str] = Field(None, description="Фильтр по коллекции (name или slug)")
    limit: int = Field(default=20, ge=1, le=100, description="Количество результатов")
    offset: int = Field(default=0, ge=0, description="Смещение для пагинации")
    viewer: Optional[str] = Field(None, description="ID пользователя, который просматривает")


class GiftsResponse(BaseModel):
    """Ответ с уникальными подарками пользователя"""
    gifts: List[UniqueGift]
    total_count: int
    has_more: bool
    next_offset: Optional[int] = None
    partial: bool = Field(default=False, description="Частичные данные (при ошибках)")
    cache_hit: bool = Field(default=False, description="Данные из кэша")


class RawGiftsRequest(BaseModel):
    """Запрос к Data Service для получения сырых данных"""
    user: str = Field(description="ID или username пользователя")
    visibility: str = Field(default="shown", description="Видимость подарков")
    exclude_upgraded: bool = Field(default=False, description="Исключить апгрейженные")
    only_upgraded: bool = Field(default=False, description="Только апгрейженные")
    limit: int = Field(default=100, ge=1, le=1000)
    offset: int = Field(default=0, ge=0)


class RawGiftsResponse(BaseModel):
    """Ответ Data Service с сырыми данными"""
    gifts: List[RawGift]
    total_count: int
    has_more: bool
    next_offset: Optional[int] = None
    source: str = Field(description="Источник данных")
    cached: bool = Field(default=False)


class UpgradedGiftRequest(BaseModel):
    """Запрос детализации апгрейженного подарка"""
    slug: str = Field(description="Slug подарка для детализации")


class UpgradedGiftResponse(BaseModel):
    """Ответ с детализацией апгрейженного подарка"""
    gift: Optional[RawGift] = None
    found: bool = False
    cached: bool = Field(default=False)


class GiftsCountRequest(BaseModel):
    """Запрос количества подарков пользователя"""
    user: str = Field(description="ID или username пользователя")
    visibility: str = Field(default="shown")


class GiftsCountResponse(BaseModel):
    """Ответ с количеством подарков"""
    total_count: int
    visible_count: int
    upgraded_count: int


class CacheKey(BaseModel):
    """Ключ для кэширования"""
    viewer: str
    user: str
    collection_filter: Optional[str] = None
    
    def to_string(self) -> str:
        """Преобразование в строку для Redis"""
        parts = [f"viewer:{self.viewer}", f"user:{self.user}"]
        if self.collection_filter:
            parts.append(f"collection:{self.collection_filter}")
        return ":".join(parts)


class ServiceHealth(BaseModel):
    """Состояние здоровья сервиса"""
    service_name: str
    status: str  # "healthy", "degraded", "unhealthy"
    uptime: float
    last_request: Optional[datetime] = None
    error_rate: float = 0.0
    avg_response_time: float = 0.0
    details: Optional[Dict[str, Any]] = None
