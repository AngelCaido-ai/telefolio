"""
Скрипт инициализации базы данных с примерными данными
"""
from decimal import Decimal
from datetime import datetime

from app.database.base import SessionLocal, engine, Base
from app.database.models import (
    Asset, AssetType, AssetDomain, 
    PriceHistory, FxRates, Currency
)

def init_database():
    """Инициализация базы данных с примерными данными"""
    
    # Создаём все таблицы
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    
    try:
        # Проверяем, есть ли уже данные
        if db.query(Asset).count() > 0:
            print("База данных уже содержит данные")
            return
        
        print("Создание примерных активов...")
        
        # Примерные активы
        assets_data = [
            {
                "slug": "delicious_cake",
                "name": "Delicious Cake",
                "type": AssetType.GIFT,
                "domain": AssetDomain.OFFCHAIN_STARS,
                "series": "Food Collection",
                "rarity": "Common",
                "description": "Вкусный торт из коллекции еды"
            },
            {
                "slug": "premium_gift",
                "name": "Premium Gift Box",
                "type": AssetType.GIFT,
                "domain": AssetDomain.OFFCHAIN_STARS,
                "series": "Premium Collection",
                "rarity": "Rare",
                "description": "Премиальная подарочная коробка"
            },
            {
                "slug": "rare_star",
                "name": "Rare Star",
                "type": AssetType.GIFT,
                "domain": AssetDomain.OFFCHAIN_STARS,
                "series": "Celestial Collection",
                "rarity": "Epic",
                "description": "Редкая звезда из небесной коллекции"
            },
            {
                "slug": "legendary_gift",
                "name": "Legendary Dragon",
                "type": AssetType.GIFT,
                "domain": AssetDomain.OFFCHAIN_STARS,
                "series": "Mythical Collection",
                "rarity": "Legendary",
                "description": "Легендарный дракон из мифической коллекции"
            },
            {
                "slug": "common_sticker",
                "name": "Happy Face Sticker",
                "type": AssetType.STICKER,
                "domain": AssetDomain.OFFCHAIN_STARS,
                "series": "Emoji Collection",
                "rarity": "Common",
                "description": "Весёлый стикер из коллекции эмодзи"
            }
        ]
        
        # Создаём активы
        created_assets = []
        for asset_data in assets_data:
            asset = Asset(**asset_data)
            db.add(asset)
            created_assets.append(asset)
        
        db.commit()
        print(f"Создано активов: {len(created_assets)}")
        
        # Обновляем ID активов после коммита
        db.refresh(created_assets[0])
        
        print("Создание примерных цен...")
        
        # Примерные цены для активов
        prices_data = [
            (created_assets[0].id, Decimal("150.00"), Currency.STARS),
            (created_assets[1].id, Decimal("500.00"), Currency.STARS),
            (created_assets[2].id, Decimal("1000.00"), Currency.STARS),
            (created_assets[3].id, Decimal("2500.00"), Currency.STARS),
            (created_assets[4].id, Decimal("50.00"), Currency.STARS),
        ]
        
        for asset_id, price, currency in prices_data:
            price_record = PriceHistory(
                asset_id=asset_id,
                price=price,
                currency=currency,
                source="init_script",
                timestamp=datetime.now()
            )
            db.add(price_record)
        
        db.commit()
        print(f"Создано записей цен: {len(prices_data)}")
        
        print("Создание курсов валют...")
        
        # Примерные курсы валют
        fx_rates_data = [
            (Currency.STARS, Currency.USD, Decimal("0.013")),  # 1 Star = 0.013 USD
            (Currency.TON, Currency.USD, Decimal("2.45")),     # 1 TON = 2.45 USD
            (Currency.USD, Currency.EUR, Decimal("0.92")),     # 1 USD = 0.92 EUR
            (Currency.EUR, Currency.USD, Decimal("1.087")),    # 1 EUR = 1.087 USD
        ]
        
        for base, quote, rate in fx_rates_data:
            fx_rate = FxRates(
                base_currency=base,
                quote_currency=quote,
                rate=rate,
                source="init_script",
                timestamp=datetime.now()
            )
            db.add(fx_rate)
        
        db.commit()
        print(f"Создано курсов валют: {len(fx_rates_data)}")
        
        print("✅ Инициализация базы данных завершена успешно!")
        
    except Exception as e:
        print(f"❌ Ошибка инициализации: {e}")
        db.rollback()
        raise e
        
    finally:
        db.close()


if __name__ == "__main__":
    init_database()
