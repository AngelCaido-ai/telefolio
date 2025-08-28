"""
Pydantic схемы для API
"""
from pydantic import BaseModel, Field
from decimal import Decimal
from datetime import datetime
from typing import Optional, List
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
    CHANGE_PCT_24H = "CHANGE_PCT_24H"


# Схемы пользователя
class UserBase(BaseModel):
    tg_id: str
    base_currency: CurrencyEnum = CurrencyEnum.USD
    default_fee_rate: Decimal = Field(default=Decimal('0.05'), description="Комиссия по умолчанию")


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
    fee_rate: Decimal = Field(description="Комиссия")
    note: Optional[str] = None


class PositionCreate(PositionBase):
    user_id: int


class Position(PositionBase):
    id: int
    user_id: int
    opened_at: datetime
    closed_at: Optional[datetime] = None
    is_closed: bool = False
    created_at: datetime
    updated_at: datetime
    asset: Asset

    class Config:
        from_attributes = True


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


class AlertCreate(AlertBase):
    user_id: int


class Alert(AlertBase):
    id: int
    user_id: int
    is_active: bool = True
    last_triggered_at: Optional[datetime] = None
    trigger_count: int = 0
    created_at: datetime
    updated_at: datetime
    asset: Asset

    class Config:
        from_attributes = True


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


# Стандартные ответы
class StatusResponse(BaseModel):
    status: str
    message: str


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
