#!/usr/bin/env python3
import sys
import os
from decimal import Decimal
from datetime import datetime

sys.path.insert(0, '/app')

from app.database.base import SessionLocal
from app.database.models import Asset, AssetType, AssetDomain, PriceHistory, Currency

def add_asset():
    print('Add new asset to catalog')
    print('=' * 30)
    
    db = SessionLocal()
    
    try:
        slug = input('Slug (e.g. golden_star): ').strip()
        name = input('Name: ').strip()
        price = input('Price in Stars (e.g. 150.50): ').strip()
        
        if not slug or not name or not price:
            print('All fields are required!')
            return
        
        existing = db.query(Asset).filter(Asset.slug == slug).first()
        if existing:
            print(f'Asset with slug {slug} already exists!')
            return
        
        try:
            price_decimal = Decimal(price)
        except:
            print('Invalid price!')
            return
        
        asset = Asset(
            slug=slug,
            name=name,
            type=AssetType.GIFT,
            domain=AssetDomain.OFFCHAIN_STARS,
            series='General',
            rarity='Common',
            description=f'Asset {name}',
            is_active=True
        )
        
        db.add(asset)
        db.commit()
        db.refresh(asset)
        
        price_record = PriceHistory(
            asset_id=asset.id,
            price=price_decimal,
            currency=Currency.STARS,
            source='manual',
            timestamp=datetime.now()
        )
        
        db.add(price_record)
        db.commit()
        
        print(f'Asset {name} created with price {price} Stars')
        
    except Exception as e:
        print(f'Error: {e}')
        db.rollback()
    finally:
        db.close()

if __name__ == '__main__':
    add_asset()
