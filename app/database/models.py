"""
Модели базы данных для Telefolio
"""
from sqlalchemy import (
    Column, Integer, String, DateTime, Boolean, 
    ForeignKey, Text, Enum as SQLEnum, Index, JSON
)
from sqlalchemy.types import Numeric
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
from decimal import Decimal as PyDecimal
import enum

from .base import Base


class AssetType(enum.Enum):
    """Типы активов"""
    GIFT = "GIFT"
    STICKER = "STICKER"


class AssetDomain(enum.Enum):
    """Области активов"""
    OFFCHAIN_STARS = "OFFCHAIN_STARS"
    ONCHAIN_TON = "ONCHAIN_TON"


class Currency(enum.Enum):
    """Поддерживаемые валюты"""
    STARS = "STARS"
    TON = "TON"
    USD = "USD"


class AlertRuleType(enum.Enum):
    """Типы правил алертов"""
    PRICE_GT = "PRICE_GT"  # Цена больше
    PRICE_LT = "PRICE_LT"  # Цена меньше
    PRICE_GT_PCT = "PRICE_GT_PCT"  # Цена больше на X%
    PRICE_LT_PCT = "PRICE_LT_PCT"  # Цена меньше на X%
    CHANGE_PCT_24H = "CHANGE_PCT_24H"  # Изменение за 24ч в %


class User(Base):
    """Модель пользователя"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    tg_id = Column(String, unique=True, index=True, nullable=False)
    base_currency = Column(SQLEnum(Currency), default=Currency.USD)

    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Настройки уведомлений
    notifications_enabled = Column(Boolean, default=True)
    
    # Общая прибыль от закрытых позиций
    total_realized_pnl = Column(Numeric(18, 8), default=PyDecimal('0'))  # Общая реализованная прибыль
    total_realized_pnl_currency = Column(SQLEnum(Currency), default=Currency.USD)  # Валюта общей прибыли
    
    # Связи
    positions = relationship("Position", back_populates="user", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="user", cascade="all, delete-orphan")
    sale_batches = relationship("SaleBatch", back_populates="user", cascade="all, delete-orphan")


class Asset(Base):
    """Модель актива (подарок/стикер)"""
    __tablename__ = "assets"

    id = Column(Integer, primary_key=True, index=True)
    type = Column(SQLEnum(AssetType), nullable=False)
    domain = Column(SQLEnum(AssetDomain), nullable=False)
    
    # Поля подарка
    gift_name = Column(String, nullable=True)  # Название самого подарка
    gift_model = Column(String, nullable=True)  # Модель подарка
    gift_background = Column(String, nullable=True)  # Фон подарка
    gift_symbol = Column(String, nullable=True)  # Символ подарка
    gift_number = Column(String, nullable=True)  # Номер подарка (например, 15729, 2617)
    
    # Метаданные
    rarity = Column(String)  # Редкость
    
    # Статусы
    is_active = Column(Boolean, default=True)
    
    # Приоритет при запросе цен (чем больше, тем менее приоритетный)
    order = Column(Integer, default=1, nullable=False)
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Связи
    positions = relationship("Position", back_populates="asset")
    price_history = relationship("PriceHistory", back_populates="asset")
    alerts = relationship("Alert", back_populates="asset")

    @property
    def name(self) -> str:
        """Генерируем название из полей подарка"""
        parts = [self.gift_name, self.gift_model, self.gift_background]
        return " ".join(filter(None, parts)) or "Неизвестный актив"

    @property
    def slug(self) -> str:
        """Генерируем slug из полей подарка для Fragment API"""
        if self.gift_name and self.gift_number:
            # Формируем slug в формате giftname-number (например, lowrider-15729, scaredcat-2617)
            gift_name_clean = self.gift_name.lower().replace(" ", "")
            return f"{gift_name_clean}-{self.gift_number}"
        
        # Fallback на старый формат для провайдера цен
        parts = [self.gift_name, self.gift_model, self.gift_background]
        return "_".join(filter(None, parts)).lower().replace(" ", "_") or "unknown_asset"
    
    def get_current_price(self, currency: Currency = Currency.STARS):
        """Получаем текущую цену актива из истории цен"""
        if not self.price_history:
            return None
        
        # Ищем последнюю запись с нужной валютой
        last_price = None
        for price_record in sorted(self.price_history, key=lambda x: x.timestamp, reverse=True):
            if price_record.currency == currency:
                last_price = price_record.price
                break
        
        return last_price

    # Индексы
    __table_args__ = (
        Index('idx_asset_type_domain', 'type', 'domain'),
        Index('idx_asset_rarity', 'rarity'),
        Index('idx_asset_order', 'order'),
    )


class Position(Base):
    """Модель позиции в портфеле"""
    __tablename__ = "positions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    asset_id = Column(Integer, ForeignKey("assets.id"), nullable=False)
    
    # Количество и цена
    qty = Column(Numeric(18, 8), nullable=False)
    buy_price = Column(Numeric(18, 8), nullable=False)
    buy_currency = Column(SQLEnum(Currency), default=Currency.STARS)

    
    # Цена закрытия (для закрытых позиций)
    sell_price = Column(Numeric(18, 8), nullable=True)
    sell_currency = Column(SQLEnum(Currency), nullable=True)
    
    # Даты
    opened_at = Column(DateTime, default=func.now())
    closed_at = Column(DateTime, nullable=True)
    
    # Метаданные
    note = Column(Text)
    is_closed = Column(Boolean, default=False)
    
    # Прибыль/убыток от закрытой позиции
    realized_pnl = Column(Numeric(18, 8), nullable=True)  # Реализованная прибыль/убыток
    realized_pnl_currency = Column(SQLEnum(Currency), nullable=True)  # Валюта прибыли
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Связи
    user = relationship("User", back_populates="positions")
    asset = relationship("Asset", back_populates="positions")

    # Индексы
    __table_args__ = (
        Index('idx_position_user_asset', 'user_id', 'asset_id'),
        Index('idx_position_opened_at', 'opened_at'),
    )


class PriceHistory(Base):
    """История цен активов"""
    __tablename__ = "price_history"

    id = Column(Integer, primary_key=True, index=True)
    asset_id = Column(Integer, ForeignKey("assets.id"), nullable=False)
    
    # Цена и валюта
    price = Column(Numeric(18, 8), nullable=False)
    currency = Column(SQLEnum(Currency), nullable=False)
    
    # Метаданные
    source = Column(String, nullable=False)  # Источник данных
    timestamp = Column(DateTime, default=func.now())
    
    # Связи
    asset = relationship("Asset", back_populates="price_history")

    # Индексы
    __table_args__ = (
        Index('idx_price_asset_timestamp', 'asset_id', 'timestamp'),
        Index('idx_price_timestamp', 'timestamp'),
    )


class FxRates(Base):
    """Курсы валют"""
    __tablename__ = "fx_rates"

    id = Column(Integer, primary_key=True, index=True)
    base_currency = Column(SQLEnum(Currency), nullable=False)
    quote_currency = Column(SQLEnum(Currency), nullable=False)
    rate = Column(Numeric(18, 8), nullable=False)
    timestamp = Column(DateTime, default=func.now())
    source = Column(String, nullable=False)

    # Индексы
    __table_args__ = (
        Index('idx_fx_base_quote_timestamp', 'base_currency', 'quote_currency', 'timestamp'),
    )


class Alert(Base):
    """Модель алерта"""
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    asset_id = Column(Integer, ForeignKey("assets.id"), nullable=False)
    
    # Правило алерта
    rule_type = Column(SQLEnum(AlertRuleType), nullable=False)
    threshold = Column(Numeric(18, 8), nullable=False)
    currency = Column(SQLEnum(Currency), nullable=False)
    
    # Базовое значение для процентных алертов (цена при создании алерта)
    base_price = Column(Numeric(18, 8), nullable=True)
    base_currency = Column(SQLEnum(Currency), nullable=True)
    
    # Статусы
    is_active = Column(Boolean, default=True)
    auto_delete_after_trigger = Column(Boolean, default=False)  # Автоматически удалять после срабатывания
    
    # История срабатываний
    last_triggered_at = Column(DateTime, nullable=True)
    trigger_count = Column(Integer, default=0)
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Связи
    user = relationship("User", back_populates="alerts")
    asset = relationship("Asset", back_populates="alerts")

    # Индексы
    __table_args__ = (
        Index('idx_alert_user_asset', 'user_id', 'asset_id'),
        Index('idx_alert_active', 'is_active'),
    )


class GiftInitialPrice(Base):
    """Изначальные цены подарков"""
    __tablename__ = "gift_initial_prices"

    id = Column(Integer, primary_key=True, index=True)
    gift_name = Column(String, nullable=False, unique=True)  # Название подарка
    initial_stars_price = Column(Numeric(18, 8), nullable=False)  # Изначальная цена в STARS
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Индексы
    __table_args__ = (
        Index('idx_gift_initial_price_name', 'gift_name'),
    )


class ExportLog(Base):
    """Лог экспортов"""
    __tablename__ = "export_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    export_type = Column(String, nullable=False)  # CSV, PNG
    file_path = Column(String)
    status = Column(String, default="pending")  # pending, completed, failed
    error_message = Column(Text)
    
    created_at = Column(DateTime, default=func.now())
    completed_at = Column(DateTime, nullable=True)

    # Индексы
    __table_args__ = (
        Index('idx_export_user_created', 'user_id', 'created_at'),
    )

class SaleBatch(Base):
    """Пакет продаж для обработки"""
    __tablename__ = "sale_batches"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    status = Column(String, nullable=False, default="pending")  # pending, processing, completed, cancelled
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    completed_at = Column(DateTime, nullable=True)

    # Связи
    user = relationship("User", back_populates="sale_batches")
    items = relationship("SaleBatchItem", back_populates="batch", cascade="all, delete-orphan")

    __table_args__ = (
        Index('idx_sale_batches_user_status', 'user_id', 'status'),
        Index('idx_sale_batches_created', 'created_at'),
    )


class SaleBatchItem(Base):
    """Элемент пакета продаж"""
    __tablename__ = "sale_batch_items"

    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(Integer, ForeignKey("sale_batches.id"), nullable=False)
    asset_id = Column(Integer, ForeignKey("assets.id"), nullable=False)
    
    # Данные продажи (JSON)
    sale_data = Column(JSON, nullable=False)  # market, price, currency, gift_name, etc.
    
    # Данные для заполнения
    buy_price = Column(Numeric(20, 8), nullable=True)
    quantity = Column(Numeric(20, 8), nullable=True, default=1)
    commission = Column(Numeric(20, 8), nullable=True)
    purchase_date = Column(DateTime, nullable=True)
    note = Column(Text, nullable=True)
    
    # Статус обработки
    status = Column(String, nullable=False, default="pending")  # pending, processing, completed
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Связи
    batch = relationship("SaleBatch", back_populates="items")
    asset = relationship("Asset")

    __table_args__ = (
        Index('idx_sale_batch_items_batch_status', 'batch_id', 'status'),
        Index('idx_sale_batch_items_asset', 'asset_id'),
    )