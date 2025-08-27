"""
Конвертер валют
"""
from decimal import Decimal
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc
from datetime import datetime, timedelta

from app.database.models import FxRates, Currency


class CurrencyConverter:
    """Конвертер валют с кешированием"""
    
    def __init__(self, db: Session):
        self.db = db
        self._cache = {}
        self._cache_ttl = 900  # 15 минут
    
    async def convert(
        self, 
        amount: Decimal, 
        from_currency: Currency, 
        to_currency: Currency
    ) -> Decimal:
        """Конвертировать сумму из одной валюты в другую"""
        if from_currency == to_currency:
            return amount
        
        rate = await self.get_exchange_rate(from_currency, to_currency)
        if rate is None:
            # Если нет прямого курса, пробуем через базовые валюты
            rate = await self.get_cross_rate(from_currency, to_currency)
        
        if rate is None:
            # Если курс не найден, возвращаем исходную сумму
            return amount
        
        return amount * rate
    
    async def get_exchange_rate(
        self, 
        from_currency: Currency, 
        to_currency: Currency
    ) -> Optional[Decimal]:
        """Получить курс обмена между валютами"""
        cache_key = f"{from_currency.value}_{to_currency.value}"
        
        # Проверяем кеш
        if cache_key in self._cache:
            cached_data = self._cache[cache_key]
            if datetime.now() - cached_data['timestamp'] < timedelta(seconds=self._cache_ttl):
                return cached_data['rate']
        
        # Ищем прямой курс
        rate_record = self.db.query(FxRates).filter(
            FxRates.base_currency == from_currency,
            FxRates.quote_currency == to_currency
        ).order_by(desc(FxRates.timestamp)).first()
        
        if rate_record:
            rate = rate_record.rate
            self._cache[cache_key] = {
                'rate': rate,
                'timestamp': datetime.now()
            }
            return rate
        
        # Ищем обратный курс
        reverse_rate = self.db.query(FxRates).filter(
            FxRates.base_currency == to_currency,
            FxRates.quote_currency == from_currency
        ).order_by(desc(FxRates.timestamp)).first()
        
        if reverse_rate and reverse_rate.rate > 0:
            rate = Decimal('1') / reverse_rate.rate
            self._cache[cache_key] = {
                'rate': rate,
                'timestamp': datetime.now()
            }
            return rate
        
        return None
    
    async def get_cross_rate(
        self, 
        from_currency: Currency, 
        to_currency: Currency
    ) -> Optional[Decimal]:
        """Получить кросс-курс через базовые валюты (USD, EUR)"""
        base_currencies = [Currency.USD, Currency.EUR, Currency.STARS]
        
        for base in base_currencies:
            if base == from_currency or base == to_currency:
                continue
            
            # Получаем курсы from -> base и base -> to
            rate1 = await self.get_exchange_rate(from_currency, base)
            rate2 = await self.get_exchange_rate(base, to_currency)
            
            if rate1 is not None and rate2 is not None:
                return rate1 * rate2
        
        return None
    
    def get_supported_currencies(self) -> list[Currency]:
        """Получить список поддерживаемых валют"""
        return [Currency.STARS, Currency.TON, Currency.EUR, Currency.USD]
    
    async def update_rate(
        self,
        base_currency: Currency,
        quote_currency: Currency,
        rate: Decimal,
        source: str = "manual"
    ):
        """Обновить курс валют"""
        fx_rate = FxRates(
            base_currency=base_currency,
            quote_currency=quote_currency,
            rate=rate,
            source=source,
            timestamp=datetime.now()
        )
        
        self.db.add(fx_rate)
        self.db.commit()
        
        # Очищаем кеш для этой пары
        cache_key = f"{base_currency.value}_{quote_currency.value}"
        if cache_key in self._cache:
            del self._cache[cache_key]
    
    def clear_cache(self):
        """Очистить кеш курсов"""
        self._cache.clear()
