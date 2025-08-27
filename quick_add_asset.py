#!/usr/bin/env python3
import sys
import os
from decimal import Decimal
from datetime import datetime

sys.path.insert(0, '/app')

from app.database.base import SessionLocal
from app.database.models import Asset, AssetType, AssetDomain, PriceHistory, Currency

def quick_add_asset():
    print('⚡ ыстрое добавление актива')
    print('=' * 30)
    
    db = SessionLocal()
    
    try:
        slug = input('Slug (например: golden_star): ').strip()
        name = input('азвание: ').strip()
        price = input('ена в Stars (например: 150.50): ').strip()
        
        if not slug or not name or not price:
            print('❌ се поля обязательны!')
            return
        
        existing = db.query(Asset).filter(Asset.slug == slug).first()
        if existing:
            print(f'❌ ктив с slug {slug} уже существует!')
            return
        
        try:
            price_decimal = Decimal(price)
        except:
            print('❌ екорректная цена!')
            return
        
        asset = Asset(
            slug=slug,
            name=name,
            type=AssetType.GIFT,
            domain=AssetDomain.OFFCHAIN_STARS,
            series='General',
            rarity='Common',
            description=f'ктив {name}',
            is_active=True
        )
        
        db.add(asset)
        db.commit()
        db.refresh(asset)
        
        price_record = PriceHistory(
            asset_id=asset.id,
            price=price_decimal,
            currency=Currency.STARS,
            source='quick_add',
            timestamp=datetime.now()
        )
        
        db.add(price_record)
        db.commit()
        
        print(f'✅ ктив {name} создан с ценой {price} Stars')
        
    except Exception as e:
        print(f'❌ шибка: {e}')
        db.rollback()
    finally:
        db.close()

if __name__ == '__main__':
    quick_add_asset()
