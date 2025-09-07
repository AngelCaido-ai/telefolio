#!/usr/bin/env python3
"""
Скрипт для добавления тестовой позиции Clover Pin NFT
"""
from decimal import Decimal
from datetime import datetime

from app.database.base import SessionLocal
from app.database.models import (
    User, Asset, AssetType, AssetDomain, Position, 
    PriceHistory, Currency
)

def add_test_clover_pin():
    """Добавляем тестовую позицию Clover Pin NFT"""
    
    db = SessionLocal()
    
    try:
        # Создаем или находим тестового пользователя
        test_user = db.query(User).filter(User.tg_id == "123456789").first()
        if not test_user:
            test_user = User(
                tg_id="123456789",
                base_currency=Currency.USD,
                notifications_enabled=True
            )
            db.add(test_user)
            db.commit()
            db.refresh(test_user)
            print(f"✅ Создан тестовый пользователь: {test_user.tg_id}")
        else:
            print(f"✅ Найден тестовый пользователь: {test_user.tg_id}")
        
        # Создаем актив Clover Pin с реальными данными из Telegram NFT
        clover_asset = db.query(Asset).filter(
            Asset.gift_name == "Clover Pin",
            Asset.gift_model == "Needlework",
            Asset.gift_background == "Pacific Cyan"
        ).first()
        
        if not clover_asset:
            clover_asset = Asset(
                type=AssetType.GIFT,
                domain=AssetDomain.OFFCHAIN_STARS,
                gift_name="Clover Pin",
                gift_model="Needlework",
                gift_background="Pacific Cyan",
                gift_symbol="Jester Hat",  # Добавляем символ из Telegram NFT
                rarity="2%",  # Model rarity
                is_active=True,
                order=1
            )
            db.add(clover_asset)
            db.commit()
            db.refresh(clover_asset)
            print(f"✅ Создан актив Clover Pin: {clover_asset.id}")
        else:
            print(f"✅ Найден актив Clover Pin: {clover_asset.id}")
        
        # Добавляем цену для актива
        existing_price = db.query(PriceHistory).filter(
            PriceHistory.asset_id == clover_asset.id,
            PriceHistory.currency == Currency.STARS
        ).first()
        
        if not existing_price:
            price_record = PriceHistory(
                asset_id=clover_asset.id,
                price=Decimal("150.00"),  # Примерная цена в Stars
                currency=Currency.STARS,
                source="manual",
                timestamp=datetime.now()
            )
            db.add(price_record)
            db.commit()
            print(f"✅ Добавлена цена для Clover Pin: 150 Stars")
        
        # Создаем позицию для пользователя
        existing_position = db.query(Position).filter(
            Position.user_id == test_user.id,
            Position.asset_id == clover_asset.id,
            Position.is_closed == False
        ).first()
        
        if not existing_position:
            position = Position(
                user_id=test_user.id,
                asset_id=clover_asset.id,
                qty=Decimal("1"),  # 1 подарок
                buy_price=Decimal("120.00"),  # Цена покупки в Stars
                buy_currency=Currency.STARS,
                opened_at=datetime.now(),
                is_closed=False,
                note="Тестовая позиция Clover Pin NFT"
            )
            db.add(position)
            db.commit()
            db.refresh(position)
            print(f"✅ Создана позиция Clover Pin: {position.id}")
        else:
            print(f"✅ Позиция Clover Pin уже существует: {existing_position.id}")
        
        print("\n🎉 Тестовая позиция Clover Pin успешно добавлена!")
        print(f"📊 Данные NFT:")
        print(f"   • Название: {clover_asset.gift_name}")
        print(f"   • Модель: {clover_asset.gift_model} ({clover_asset.rarity})")
        print(f"   • Фон: {clover_asset.gift_background}")
        print(f"   • Количество: 1")
        print(f"   • Цена покупки: 120 Stars")
        print(f"   • Текущая цена: 150 Stars")
        print(f"   • Прибыль: +30 Stars (+25%)")
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        db.rollback()
        raise e
        
    finally:
        db.close()

if __name__ == "__main__":
    add_test_clover_pin()
