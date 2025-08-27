#!/usr/bin/env python3
import sys
import os
from decimal import Decimal
from datetime import datetime

sys.path.insert(0, '/app')

from app.database.base import SessionLocal
from app.database.models import Asset, User, Position, Currency

def test_bot_functionality():
    print('Testing bot functionality with existing assets')
    print('=' * 50)
    
    db = SessionLocal()
    
    try:
        # 1. Check available assets
        assets = db.query(Asset).filter(Asset.is_active == True).all()
        print(f'Found {len(assets)} active assets:')
        for asset in assets:
            print(f'  - {asset.name} (slug: {asset.slug}, rarity: {asset.rarity})')
        
        if not assets:
            print('No active assets found! Please add some assets first.')
            return
        
        # 2. Check or create test user
        test_user = db.query(User).filter(User.tg_id == 'test_user_123').first()
        if not test_user:
            test_user = User(
                tg_id='test_user_123',
                base_currency=Currency.EUR,
                default_fee_rate=Decimal('0.05')
            )
            db.add(test_user)
            db.commit()
            db.refresh(test_user)
            print(f'Created test user with ID: {test_user.id}')
        else:
            print(f'Using existing test user with ID: {test_user.id}')
        
        # 3. Test adding a position
        asset = assets[0]  # Use first available asset
        print(f'\nTesting position creation for asset: {asset.name}')
        
        # Check if position already exists
        existing_position = db.query(Position).filter(
            Position.user_id == test_user.id,
            Position.asset_id == asset.id,
            Position.is_closed == False
        ).first()
        
        if existing_position:
            print(f'Position already exists for this asset (ID: {existing_position.id})')
        else:
            # Create test position
            position = Position(
                user_id=test_user.id,
                asset_id=asset.id,
                qty=Decimal('1.0'),
                buy_price=Decimal('100.0'),
                buy_currency=Currency.STARS,
                fee_rate=Decimal('0.05')
            )
            db.add(position)
            db.commit()
            db.refresh(position)
            print(f'Created test position with ID: {position.id}')
        
        # 4. Show user positions
        positions = db.query(Position).filter(
            Position.user_id == test_user.id,
            Position.is_closed == False
        ).all()
        
        print(f'\nUser has {len(positions)} active positions:')
        for pos in positions:
            asset_info = db.query(Asset).filter(Asset.id == pos.asset_id).first()
            print(f'  - {asset_info.name}: {pos.qty} units at {pos.buy_price} {pos.buy_currency.value}')
        
        print('\nBot functionality test completed successfully!')
        
    except Exception as e:
        print(f'Error during testing: {e}')
        db.rollback()
    finally:
        db.close()

if __name__ == '__main__':
    test_bot_functionality()
