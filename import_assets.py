#!/usr/bin/env python3
"""
Скрипт для массового импорта активов из CSV файла
"""
import sys
import os
import csv
from decimal import Decimal, InvalidOperation
from datetime import datetime
from typing import List, Dict, Optional

# Добавляем путь к приложению
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database.base import SessionLocal
from app.database.models import (
    Asset, AssetType, AssetDomain, PriceHistory, Currency, GiftInitialPrice
)


def validate_asset_data(row: Dict[str, str]) -> Optional[str]:
    """Валидация данных актива"""
    required_fields = ['type', 'domain', 'gift_name', 'price', 'currency']
    
    for field in required_fields:
        if not row.get(field, '').strip():
            return f"Отсутствует обязательное поле: {field}"
    
    # Проверка типа актива
    try:
        AssetType(row['type'])
    except ValueError:
        return f"Некорректный тип актива: {row['type']}"
    
    # Проверка домена
    try:
        AssetDomain(row['domain'])
    except ValueError:
        return f"Некорректный домен: {row['domain']}"
    
    # Проверка валюты
    try:
        Currency(row['currency'])
    except ValueError:
        return f"Некорректная валюта: {row['currency']}"
    
    # Проверка цены
    try:
        Decimal(row['price'])
    except InvalidOperation:
        return f"Некорректная цена: {row['price']}"
    
    return None


def create_asset_from_row(row: Dict[str, str]) -> Asset:
    """Создание объекта Asset из строки CSV"""
    return Asset(
        type=AssetType(row['type']),
        domain=AssetDomain(row['domain']),
        gift_name=row.get('gift_name', '').strip() or None,
        gift_model=row.get('gift_model', '').strip() or None,
        gift_background=row.get('gift_background', '').strip() or None,
        rarity=row.get('rarity', '').strip() or None,
        is_active=True
    )


def create_price_history(asset_id: int, row: Dict[str, str]) -> PriceHistory:
    """Создание записи истории цен"""
    return PriceHistory(
        asset_id=asset_id,
        price=Decimal(row['price']),
        currency=Currency(row['currency']),
        source=row.get('source', 'import').strip(),
        timestamp=datetime.now()
    )


def create_or_update_initial_price(gift_name: str, price: Decimal, db) -> None:
    """Создание или обновление изначальной цены подарка"""
    if not gift_name:
        return
    
    # Проверяем, есть ли уже запись для этого подарка
    existing = db.query(GiftInitialPrice).filter(
        GiftInitialPrice.gift_name == gift_name
    ).first()
    
    if existing:
        # Обновляем существующую запись
        existing.initial_stars_price = price
    else:
        # Создаем новую запись
        initial_price = GiftInitialPrice(
            gift_name=gift_name,
            initial_stars_price=price
        )
        db.add(initial_price)


def import_assets_from_csv(file_path: str, skip_duplicates: bool = True) -> Dict[str, int]:
    """Импорт активов из CSV файла"""
    stats = {
        'processed': 0,
        'created': 0,
        'skipped': 0,
        'errors': 0
    }
    
    db = SessionLocal()
    
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            
            for row_num, row in enumerate(reader, start=2):  # Начинаем с 2, так как 1 - заголовок
                stats['processed'] += 1
                
                # Валидация данных
                error = validate_asset_data(row)
                if error:
                    print(f"❌ Строка {row_num}: {error}")
                    stats['errors'] += 1
                    continue
                
                # Проверка на дубликаты (по комбинации полей)
                existing = db.query(Asset).filter(
                    Asset.type == AssetType(row['type']),
                    Asset.domain == AssetDomain(row['domain']),
                    Asset.gift_name == (row.get('gift_name', '').strip() or None),
                    Asset.gift_model == (row.get('gift_model', '').strip() or None),
                    Asset.gift_background == (row.get('gift_background', '').strip() or None)
                ).first()
                
                if existing:
                    if skip_duplicates:
                        print(f"⏭️  Строка {row_num}: Актив уже существует - {existing.name}")
                        # Обновляем изначальную цену даже для существующих активов
                        if row['currency'] == 'STARS' and existing.gift_name:
                            create_or_update_initial_price(
                                existing.gift_name, 
                                Decimal(row['price']), 
                                db
                            )
                            print(f"💰 Обновлена изначальная цена для '{existing.gift_name}': {row['price']} STARS")
                        stats['skipped'] += 1
                        continue
                    else:
                        print(f"⚠️  Строка {row_num}: Актив уже существует - {existing.name}")
                
                # Создание актива
                asset = create_asset_from_row(row)
                db.add(asset)
                db.flush()  # Получаем ID без коммита
                
                # Создание записи цены
                price_history = create_price_history(asset.id, row)
                db.add(price_history)
                
                # Создание или обновление изначальной цены подарка (только для STARS)
                if row['currency'] == 'STARS' and asset.gift_name:
                    create_or_update_initial_price(
                        asset.gift_name, 
                        Decimal(row['price']), 
                        db
                    )
                
                print(f"✅ Строка {row_num}: Создан актив '{asset.name}' с ценой {row['price']} {row['currency']}")
                stats['created'] += 1
            
            # Коммит всех изменений
            db.commit()
            
    except FileNotFoundError:
        print(f"❌ Файл не найден: {file_path}")
        stats['errors'] += 1
    except Exception as e:
        print(f"❌ Ошибка при обработке файла: {e}")
        db.rollback()
        stats['errors'] += 1
    finally:
        db.close()
    
    return stats


def main():
    """Основная функция"""
    if len(sys.argv) < 2:
        print("Использование: python import_assets.py <путь_к_csv_файлу> [--force]")
        print("\nПример CSV файла:")
        print("type,domain,gift_name,gift_model,gift_background,rarity,price,currency,source")
        print("GIFT,OFFCHAIN_STARS,Golden Star,Classic,Blue,Common,150.50,STARS,manual")
        print("GIFT,OFFCHAIN_STARS,Silver Star,Modern,Red,Rare,250.75,STARS,manual")
        return
    
    file_path = sys.argv[1]
    skip_duplicates = '--force' not in sys.argv
    
    print(f"🚀 Начинаем импорт активов из файла: {file_path}")
    print(f"📋 Режим: {'пропуск дубликатов' if skip_duplicates else 'перезапись дубликатов'}")
    print("=" * 60)
    
    stats = import_assets_from_csv(file_path, skip_duplicates)
    
    print("\n" + "=" * 60)
    print("📊 Статистика импорта:")
    print(f"   Обработано строк: {stats['processed']}")
    print(f"   Создано активов: {stats['created']}")
    print(f"   Пропущено: {stats['skipped']}")
    print(f"   Ошибок: {stats['errors']}")


if __name__ == '__main__':
    main()
