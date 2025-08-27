"""
Задачи обновления цен и курсов валют
"""
from celery import current_app
from sqlalchemy.orm import Session
from decimal import Decimal
from datetime import datetime
import logging
import asyncio

from app.database.base import SessionLocal
from app.database.models import Asset, PriceHistory, FxRates, Currency
from app.providers.stars_provider import StarsOffchainProvider
from app.core.currency_converter import CurrencyConverter

logger = logging.getLogger(__name__)


@current_app.task(bind=True, max_retries=3)
def update_all_prices(self):
    """Обновить цены всех активов"""
    db: Session = SessionLocal()
    
    try:
        # Получаем все активные активы
        assets = db.query(Asset).filter(Asset.is_active == True).all()
        
        provider = StarsOffchainProvider()
        updated_count = 0
        
        for asset in assets:
            try:
                # Получаем цену от провайдера
                price_data = asyncio.run(provider.get_asset_price(asset.slug))
                
                if price_data:
                    # Сохраняем историю цен
                    price_record = PriceHistory(
                        asset_id=asset.id,
                        price=price_data['price'],
                        currency=price_data['currency'],
                        source=price_data['source'],
                        timestamp=datetime.now()
                    )
                    
                    db.add(price_record)
                    updated_count += 1
                    
                    logger.info(f"Обновлена цена для {asset.name}: {price_data['price']} {price_data['currency'].value}")
                
            except Exception as e:
                logger.error(f"Ошибка обновления цены для {asset.name}: {e}")
                continue
        
        db.commit()
        logger.info(f"Обновлено цен: {updated_count} из {len(assets)}")
        
        return {
            'updated_count': updated_count,
            'total_assets': len(assets)
        }
        
    except Exception as e:
        logger.error(f"Ошибка при обновлении цен: {e}")
        db.rollback()
        
        # Повторная попытка
        if self.request.retries < self.max_retries:
            raise self.retry(countdown=60 * (self.request.retries + 1))
        
        raise e
        
    finally:
        db.close()


@current_app.task(bind=True, max_retries=3)
def update_fx_rates(self):
    """Обновить курсы валют"""
    db: Session = SessionLocal()
    
    try:
        converter = CurrencyConverter(db)
        updated_count = 0
        
        # Примерные курсы (в реальном проекте будут получаться от API)
        rates_to_update = [
            (Currency.STARS, Currency.USD, Decimal('0.013')),  # 1 Star = 0.013 USD
            (Currency.TON, Currency.USD, Decimal('2.45')),     # 1 TON = 2.45 USD
            (Currency.USD, Currency.EUR, Decimal('0.92')),     # 1 USD = 0.92 EUR
        ]
        
        for base, quote, rate in rates_to_update:
            try:
                asyncio.run(converter.update_rate(base, quote, rate, "api_provider"))
                updated_count += 1
                logger.info(f"Обновлён курс {base.value}/{quote.value}: {rate}")
                
            except Exception as e:
                logger.error(f"Ошибка обновления курса {base.value}/{quote.value}: {e}")
                continue
        
        logger.info(f"Обновлено курсов: {updated_count}")
        
        return {
            'updated_count': updated_count
        }
        
    except Exception as e:
        logger.error(f"Ошибка при обновлении курсов: {e}")
        
        # Повторная попытка
        if self.request.retries < self.max_retries:
            raise self.retry(countdown=60 * (self.request.retries + 1))
        
        raise e
        
    finally:
        db.close()


@current_app.task(bind=True)
def update_asset_price(self, asset_id: int):
    """Обновить цену конкретного актива"""
    db: Session = SessionLocal()
    
    try:
        asset = db.query(Asset).filter(Asset.id == asset_id).first()
        if not asset:
            logger.error(f"Актив с ID {asset_id} не найден")
            return
        
        provider = StarsOffchainProvider()
        price_data = asyncio.run(provider.get_asset_price(asset.slug))
        
        if price_data:
            price_record = PriceHistory(
                asset_id=asset.id,
                price=price_data['price'],
                currency=price_data['currency'],
                source=price_data['source'],
                timestamp=datetime.now()
            )
            
            db.add(price_record)
            db.commit()
            
            logger.info(f"Обновлена цена для {asset.name}: {price_data['price']} {price_data['currency'].value}")
            
            return {
                'asset_id': asset_id,
                'price': float(price_data['price']),
                'currency': price_data['currency'].value
            }
        
        return None
        
    except Exception as e:
        logger.error(f"Ошибка обновления цены актива {asset_id}: {e}")
        raise e
        
    finally:
        db.close()
