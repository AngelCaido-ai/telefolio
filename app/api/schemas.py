"""
Pydantic схемы для API
"""
from pydantic import BaseModel, Field
from decimal import Decimal
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum

from app.database.models import Currency, AssetType, AssetDomain, AlertRuleType


class CurrencyEnum(str, Enum):
    STARS = "STARS"
    TON = "TON"
    USD = "USD"


class AssetTypeEnum(str, Enum):
    GIFT = "GIFT"
    STICKER = "STICKER"


class AssetDomainEnum(str, Enum):
    OFFCHAIN_STARS = "OFFCHAIN_STARS"
    ONCHAIN_TON = "ONCHAIN_TON"


class AlertRuleTypeEnum(str, Enum):
    PRICE_GT = "PRICE_GT"
    PRICE_LT = "PRICE_LT"
    PRICE_GT_PCT = "PRICE_GT_PCT"
    PRICE_LT_PCT = "PRICE_LT_PCT"


# Sale Batch schemas
class SaleBatchItemCreate(BaseModel):
    asset_id: int
    sale_data: Dict[str, Any]


class SaleBatchCreate(BaseModel):
    user_id: int
    items: List[SaleBatchItemCreate]


class SaleBatchItemUpdate(BaseModel):
    buy_price: Optional[Decimal] = None
    quantity: Optional[Decimal] = None
    commission: Optional[Decimal] = None
    purchase_date: Optional[datetime] = None
    note: Optional[str] = None


class SaleBatchItemResponse(BaseModel):
    id: int
    batch_id: int
    asset_id: int
    sale_data: Dict[str, Any]
    buy_price: Optional[Decimal]
    quantity: Optional[Decimal]
    commission: Optional[Decimal]
    purchase_date: Optional[datetime]
    note: Optional[str]
    status: str
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class SaleBatchResponse(BaseModel):
    id: int
    user_id: int
    status: str
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime]
    items: List[SaleBatchItemResponse] = []
    
    class Config:
        from_attributes = True


class SaleBatchSummary(BaseModel):
    batch_id: int
    total_items: int
    filled_items: int
    pending_items: int
    total_potential_pnl: float
    status: str
    created_at: datetime
    updated_at: datetime


# Схемы пользователя
class UserBase(BaseModel):
    tg_id: str
    base_currency: CurrencyEnum = CurrencyEnum.USD



class UserCreate(UserBase):
    pass


class User(UserBase):
    id: int
    notifications_enabled: bool = True
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# Схемы актива
class AssetBase(BaseModel):
    type: AssetTypeEnum
    domain: AssetDomainEnum
    gift_name: Optional[str] = Field(None, description="Название самого подарка")
    gift_model: Optional[str] = Field(None, description="Модель подарка")
    gift_background: Optional[str] = Field(None, description="Фон подарка")
    rarity: Optional[str] = None

    @property
    def name(self) -> str:
        """Генерируем название из полей подарка"""
        parts = [self.gift_name, self.gift_model, self.gift_background]
        return " ".join(filter(None, parts)) or "Неизвестный актив"

    @property
    def slug(self) -> str:
        """Генерируем slug из полей подарка для провайдера цен"""
        parts = [self.gift_name, self.gift_model, self.gift_background]
        return "_".join(filter(None, parts)).lower().replace(" ", "_") or "unknown_asset"


class AssetCreate(AssetBase):
    pass


class Asset(AssetBase):
    id: int
    is_active: bool = True
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# Схемы позиции
class PositionBase(BaseModel):
    asset_id: int
    qty: Decimal = Field(description="Количество")
    buy_price: Decimal = Field(description="Цена покупки")
    buy_currency: CurrencyEnum = CurrencyEnum.STARS

    note: Optional[str] = None


class PositionCreate(PositionBase):
    user_id: int


class Position(PositionBase):
    id: int
    user_id: int
    opened_at: datetime
    closed_at: Optional[datetime] = None
    is_closed: bool = False
    sell_price: Optional[Decimal] = None
    sell_currency: Optional[CurrencyEnum] = None
    realized_pnl: Optional[Decimal] = None
    realized_pnl_currency: Optional[CurrencyEnum] = None
    created_at: datetime
    updated_at: datetime
    asset: Asset

    class Config:
        from_attributes = True


class PositionCloseRequest(BaseModel):
    """Запрос на закрытие позиции"""
    sell_price: Decimal = Field(description="Цена продажи")
    sell_currency: CurrencyEnum = Field(description="Валюта продажи")
    note: Optional[str] = Field(None, description="Заметка к закрытию позиции")


class PositionCloseResponse(BaseModel):
    """Ответ на закрытие позиции"""
    position: Position
    realized_pnl: Decimal
    realized_pnl_currency: CurrencyEnum
    pnl_percentage: Decimal


# Схемы истории цен
class PriceHistoryBase(BaseModel):
    asset_id: int
    price: Decimal
    currency: CurrencyEnum
    source: str


class PriceHistoryCreate(PriceHistoryBase):
    pass


class PriceHistory(PriceHistoryBase):
    id: int
    timestamp: datetime

    class Config:
        from_attributes = True


# Схемы курсов валют
class FxRatesBase(BaseModel):
    base_currency: CurrencyEnum
    quote_currency: CurrencyEnum
    rate: Decimal
    source: str


class FxRatesCreate(FxRatesBase):
    pass


class FxRates(FxRatesBase):
    id: int
    timestamp: datetime

    class Config:
        from_attributes = True


# Схемы алертов
class AlertBase(BaseModel):
    asset_id: int
    rule_type: AlertRuleTypeEnum
    threshold: Decimal
    currency: CurrencyEnum
    base_price: Optional[Decimal] = None
    base_currency: Optional[CurrencyEnum] = None
    auto_delete_after_trigger: bool = False


class AlertCreate(AlertBase):
    user_id: int


class Alert(AlertBase):
    id: int
    user_id: int
    is_active: bool = True
    auto_delete_after_trigger: bool = False
    last_triggered_at: Optional[datetime] = None
    trigger_count: int = 0
    created_at: datetime
    updated_at: datetime
    asset: Asset

    class Config:
        from_attributes = True


class AlertCreateByAsset(BaseModel):
    """Создание алерта по параметрам актива"""
    gift_name: Optional[str] = None
    gift_model: Optional[str] = None
    gift_background: Optional[str] = None
    rule_type: AlertRuleTypeEnum
    threshold: Decimal
    currency: CurrencyEnum
    user_id: int
    auto_delete_after_trigger: bool = False


class AlertUpdate(BaseModel):
    """Обновление алерта"""
    is_active: Optional[bool] = None
    threshold: Optional[Decimal] = None
    auto_delete_after_trigger: Optional[bool] = None


# Схемы для портфеля
class PositionPnL(BaseModel):
    position: Position
    current_price: Decimal
    current_value: Decimal
    total_cost: Decimal
    pnl: Decimal
    pnl_percentage: Decimal


class PortfolioSummary(BaseModel):
    total_value: Decimal
    total_cost: Decimal
    unrealized_pnl: Decimal
    pnl_percentage: Decimal
    positions_count: int
    assets_count: int
    closed_positions_count: int = 0
    total_realized_pnl: Decimal = Decimal('0')
    base_currency: CurrencyEnum


class PortfolioDetails(BaseModel):
    summary: PortfolioSummary
    positions: List[PositionPnL]


# Схемы для экспорта
class ExportRequest(BaseModel):
    export_type: str = Field(description="Тип экспорта: CSV или PNG")
    user_id: int
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None


class ExportResponse(BaseModel):
    export_id: int
    status: str
    file_url: Optional[str] = None
    error_message: Optional[str] = None


# Схемы для поиска
class AssetSearchRequest(BaseModel):
    query: Optional[str] = None
    type: Optional[AssetTypeEnum] = None
    domain: Optional[AssetDomainEnum] = None
    rarity: Optional[str] = None
    limit: int = Field(default=20, le=100)
    offset: int = Field(default=0, ge=0)


class AssetSearchResponse(BaseModel):
    assets: List[Asset]
    total: int
    limit: int
    offset: int


# Схемы для Portals API
class PortalsSearchRequest(BaseModel):
    """Запрос поиска подарков в Portals API"""
    filter_by_collections: Optional[str] = Field(None, description="Названия коллекций через запятую")
    filter_by_models: Optional[str] = Field(None, description="Модели подарков через запятую")
    filter_by_backdrops: Optional[str] = Field(None, description="Фоны подарков через запятую")
    external_collection_number: Optional[int] = Field(None, description="Номер коллекции")
    min_price: Optional[Decimal] = Field(None, description="Минимальная цена")
    max_price: Optional[Decimal] = Field(None, description="Максимальная цена")
    limit: int = Field(default=20, ge=1, le=100, description="Количество результатов")
    offset: int = Field(default=0, ge=0, description="Смещение")
    status: Optional[str] = Field(None, description="Статус: listed, unlisted")
    sort_by: Optional[str] = Field(None, description="Сортировка: price desc, price asc, listed_at desc, etc.")


class PortalsNFT(BaseModel):
    """NFT подарок из Portals API"""
    id: int
    external_collection_number: int
    collection_name: str
    model_name: str
    backdrop_name: str
    price: Decimal
    currency: str = "STARS"
    status: str
    listed_at: Optional[datetime] = None
    model_rarity: Optional[str] = None
    image_url: Optional[str] = None
    metadata: Optional[dict] = None

    @property
    def name(self) -> str:
        """Полное название подарка"""
        return f"{self.collection_name} {self.model_name} {self.backdrop_name}".strip()


class PortalsSearchResponse(BaseModel):
    """Ответ поиска подарков из Portals API"""
    results: List[PortalsNFT]
    total_count: int
    has_more: bool
    next_offset: Optional[int] = None


class PortalsCollection(BaseModel):
    """Коллекция подарков"""
    name: str
    models: List[str]
    backdrops: List[str]
    total_nfts: int


class PortalsStats(BaseModel):
    """Статистика по подаркам"""
    total_listed: int
    total_unlisted: int
    average_price: Decimal
    min_price: Decimal
    max_price: Decimal
    price_currency: str = "STARS"


class PortalsSyncRequest(BaseModel):
    """Запрос синхронизации с Portals API"""
    search_request: PortalsSearchRequest
    sync_to_db: bool = Field(default=True, description="Синхронизировать с базой данных")


class PortalsSyncResponse(BaseModel):
    """Ответ синхронизации с Portals API"""
    synced_assets: List[Asset]
    total_found: int
    sync_status: str


# Стандартные ответы
class StatusResponse(BaseModel):
    status: str
    message: str


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
