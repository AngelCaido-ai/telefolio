"""
Расчёты портфеля и PnL
"""
from decimal import Decimal
from typing import Dict, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.database.models import User, Position, Asset, PriceHistory, FxRates, Currency
from app.core.currency_converter import CurrencyConverter


class PortfolioCalculator:
    """Калькулятор портфеля"""
    
    def __init__(self, db: Session):
        self.db = db
        self.converter = CurrencyConverter(db)
    
    async def calculate_portfolio(self, user: User) -> Dict:
        """Рассчитать весь портфель пользователя"""
        positions = self.db.query(Position).filter(
            Position.user_id == user.id,
            Position.is_closed == False
        ).join(Asset).all()
        
        if not positions:
            return {
                'total_value': Decimal('0'),
                'total_cost': Decimal('0'),
                'unrealized_pnl': Decimal('0'),
                'pnl_percentage': Decimal('0'),
                'top_positions': []
            }
        
        portfolio_data = {
            'total_value': Decimal('0'),
            'total_cost': Decimal('0'),
            'unrealized_pnl': Decimal('0'),
            'top_positions': []
        }
        
        for position in positions:
            position_pnl = await self.calculate_position_pnl(position, user.base_currency)
            
            portfolio_data['total_value'] += position_pnl['current_value']
            portfolio_data['total_cost'] += position_pnl['total_cost']
            portfolio_data['unrealized_pnl'] += position_pnl['pnl']
            
            portfolio_data['top_positions'].append({
                'asset_name': position.asset.name,
                'asset_id': position.asset.id,
                'position_id': position.id,
                'current_value': position_pnl['current_value'],
                'pnl': position_pnl['pnl'],
                'pnl_percentage': position_pnl['pnl_percentage'],
                'quantity': position.qty
            })
        
        # Рассчитываем общий процент PnL
        if portfolio_data['total_cost'] > 0:
            portfolio_data['pnl_percentage'] = (
                portfolio_data['unrealized_pnl'] / portfolio_data['total_cost'] * 100
            )
        else:
            portfolio_data['pnl_percentage'] = Decimal('0')
        
        return portfolio_data
    
    async def calculate_position_pnl(self, position: Position, target_currency: Currency) -> Dict:
        """Рассчитать PnL для конкретной позиции"""
        # Получаем текущую цену актива
        current_price = await self.get_current_price(position.asset, target_currency)
        
        if current_price is None:
            current_price = Decimal('0')
        
        # Конвертируем цену покупки в целевую валюту
        buy_price_converted = await self.converter.convert(
            position.buy_price,
            position.buy_currency,
            target_currency
        )
        # Фолбэк: если конвертация не удалась, используем безопасные значения,
        # чтобы не падать при умножении и форматировании
        if buy_price_converted is None:
            if position.buy_currency == target_currency:
                buy_price_converted = position.buy_price
            else:
                buy_price_converted = Decimal('0')
        
        # Рассчитываем общую стоимость (цена уже включает комиссию)
        total_cost = buy_price_converted * position.qty
        
        # Текущая стоимость позиции
        current_value = current_price * position.qty
        
        # PnL
        pnl = current_value - total_cost
        
        # Процент PnL
        pnl_percentage = Decimal('0')
        if total_cost > 0:
            pnl_percentage = (pnl / total_cost) * 100
        
        return {
            'current_price': current_price,
            'current_value': current_value,
            'total_cost': total_cost,
            'pnl': pnl,
            'pnl_percentage': pnl_percentage
        }
    
    async def get_current_price(self, asset: Asset, currency: Currency) -> Optional[Decimal]:
        """Получить текущую цену актива в указанной валюте"""
        # Сначала ищем цену в нужной валюте
        price_record = self.db.query(PriceHistory).filter(
            PriceHistory.asset_id == asset.id,
            PriceHistory.currency == currency
        ).order_by(desc(PriceHistory.timestamp)).first()
        
        if price_record:
            return price_record.price
        
        # Если нет цены в нужной валюте, ищем в любой и конвертируем
        latest_price = self.db.query(PriceHistory).filter(
            PriceHistory.asset_id == asset.id
        ).order_by(desc(PriceHistory.timestamp)).first()
        
        if not latest_price:
            return None
        
        # Конвертируем в нужную валюту
        converted_price = await self.converter.convert(
            latest_price.price,
            latest_price.currency,
            currency
        )
        
        return converted_price
    
    def get_portfolio_summary(self, user: User) -> Dict:
        """Получить краткую сводку портфеля"""
        positions_count = self.db.query(Position).filter(
            Position.user_id == user.id,
            Position.is_closed == False
        ).count()
        
        assets_count = self.db.query(Position.asset_id).filter(
            Position.user_id == user.id,
            Position.is_closed == False
        ).distinct().count()
        
        # Добавляем информацию о закрытых позициях
        closed_positions_count = self.db.query(Position).filter(
            Position.user_id == user.id,
            Position.is_closed == True
        ).count()
        
        return {
            'positions_count': positions_count,
            'assets_count': assets_count,
            'closed_positions_count': closed_positions_count,
            'total_realized_pnl': user.total_realized_pnl or Decimal('0'),
            'base_currency': user.base_currency.value
        }
