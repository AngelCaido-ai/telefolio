#!/usr/bin/env python3
"""
Скрипт для массового импорта всех комбинаций моделей и фонов в базу данных
"""
import os
import csv
import glob
import sys
from decimal import Decimal
from datetime import datetime
from typing import Dict, List

# Добавляем путь к приложению
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database.base import SessionLocal
from app.database.models import (
    Asset, AssetType, AssetDomain, PriceHistory, Currency, GiftInitialPrice
)


def convert_combination_to_asset_format(row: Dict[str, str]) -> Dict[str, str]:
    """
    Конвертирует строку из CSV с комбинациями в формат для импорта активов
    
    Из формата:
    Collection,Model Name,Model Rarity,Model RarityPermille,Backdrop Name,Backdrop Rarity,Backdrop RarityPermille,Price (STARS),Total Combinations
    
    В формат:
    type,domain,gift_name,gift_model,gift_background,rarity,price,currency,source
    """
    return {
        'type': 'GIFT',
        'domain': 'OFFCHAIN_STARS',
        'gift_name': row['Collection'],
        'gift_model': row['Model Name'],
        'gift_background': row['Backdrop Name'],
        'rarity': row['Model Rarity'],  # Используем редкость модели как основную
        'price': row['Price (STARS)'],
        'currency': 'STARS',
        'source': 'combinations_import'
    }


def validate_asset_data(row: Dict[str, str]) -> str:
    """Валидация данных актива"""
    required_fields = ['type', 'domain', 'gift_name', 'gift_model', 'gift_background', 'price', 'currency']
    
    for field in required_fields:
        if not row.get(field, '').strip():
            return f"Отсутствует обязательное поле: {field}"
    
    # Проверка цены
    try:
        price = Decimal(row['price'])
        if price <= 0:
            return "Цена должна быть положительным числом"
    except:
        return f"Некорректная цена: {row['price']}"
    
    return ""


def create_asset_from_data(row: Dict[str, str]) -> Asset:
    """Создание объекта Asset из данных"""
    return Asset(
        type=AssetType(row['type']),
        domain=AssetDomain(row['domain']),
        gift_name=row['gift_name'].strip(),
        gift_model=row['gift_model'].strip(),
        gift_background=row['gift_background'].strip(),
        rarity=row.get('rarity', '').strip() or None,
        is_active=True
    )


def create_price_history(asset_id: int, row: Dict[str, str]) -> PriceHistory:
    """Создание записи истории цен"""
    return PriceHistory(
        asset_id=asset_id,
        price=Decimal(row['price']),
        currency=Currency(row['currency']),
        source=row.get('source', 'combinations_import').strip(),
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
        # Обновляем существующую запись только если новая цена меньше
        if price < existing.initial_stars_price:
            existing.initial_stars_price = price
    else:
        # Создаем новую запись
        initial_price = GiftInitialPrice(
            gift_name=gift_name,
            initial_stars_price=price
        )
        db.add(initial_price)


def import_combinations_file(file_path: str, db, stats: Dict[str, int]) -> None:
    """Импорт комбинаций из одного CSV файла"""
    collection_name = os.path.basename(file_path).replace('_full_assets.csv', '').replace('_', ' ')
    print(f"\n🔄 Обрабатываем коллекцию: {collection_name}")
    
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            
            collection_stats = {
                'processed': 0,
                'created': 0,
                'skipped': 0,
                'errors': 0
            }
            
            # Периодический коммит и прогресс-лог
            batch_size = 200
            last_commit_at = 0
            
            for row_num, row in enumerate(reader, start=2):  # Начинаем с 2, так как 1 - заголовок
                try:
                    collection_stats['processed'] += 1
                    stats['processed'] += 1
                    
                    if collection_stats['processed'] % batch_size == 0:
                        print(f"  ⏳ Прогресс: обработано {collection_stats['processed']} строк...")
                        # Пробуем зафиксировать прогресс чаще, чтобы не копить большую транзакцию
                        try:
                            db.commit()
                        except Exception as commit_err:
                            print(f"  ❗ Ошибка коммита в прогрессе: {commit_err}")
                            db.rollback()
                    
                    # Конвертируем формат
                    asset_data = convert_combination_to_asset_format(row)
                    
                    # Валидация данных
                    error = validate_asset_data(asset_data)
                    if error:
                        print(f"❌ Строка {row_num}: {error}")
                        collection_stats['errors'] += 1
                        stats['errors'] += 1
                        continue
                    
                    # Проверка на дубликаты
                    existing = db.query(Asset).filter(
                        Asset.type == AssetType(asset_data['type']),
                        Asset.domain == AssetDomain(asset_data['domain']),
                        Asset.gift_name == asset_data['gift_name'],
                        Asset.gift_model == asset_data['gift_model'],
                        Asset.gift_background == asset_data['gift_background']
                    ).first()
                    
                    if existing:
                        collection_stats['skipped'] += 1
                        stats['skipped'] += 1
                        continue
                    
                    # Создание актива
                    asset = create_asset_from_data(asset_data)
                    db.add(asset)
                    db.flush()  # Получаем ID без коммита
                    
                    # Создание записи цены
                    price_history = create_price_history(asset.id, asset_data)
                    db.add(price_history)
                    
                    # Создание или обновление изначальной цены подарка
                    create_or_update_initial_price(
                        asset.gift_name, 
                        Decimal(asset_data['price']), 
                        db
                    )
                    
                    collection_stats['created'] += 1
                    stats['created'] += 1
                except Exception as row_err:
                    # Локальная обработка ошибок на строке: откатываем и продолжаем
                    print(f"❌ Строка {row_num}: ошибка '{row_err}', откат изменений в текущем батче")
                    try:
                        db.rollback()
                    except Exception:
                        pass
                    collection_stats['errors'] += 1
                    stats['errors'] += 1
                    continue
            
            print(f"  ✅ Обработано: {collection_stats['processed']}")
            print(f"  ➕ Создано: {collection_stats['created']}")
            print(f"  ⏭️  Пропущено: {collection_stats['skipped']}")
            print(f"  ❌ Ошибок: {collection_stats['errors']}")
            
    except Exception as e:
        print(f"❌ Ошибка при обработке файла {file_path}: {e}")
        stats['errors'] += 1


def import_all_combinations(data_dir: str = "data", skip_duplicates: bool = True) -> Dict[str, int]:
    """Импорт всех файлов с комбинациями"""
    stats = {
        'files_processed': 0,
        'processed': 0,
        'created': 0,
        'skipped': 0,
        'errors': 0
    }
    
    # Ищем все файлы с комбинациями
    pattern = os.path.join(data_dir, "*_full_assets.csv")
    csv_files = glob.glob(pattern)
    
    if not csv_files:
        print(f"❌ Не найдено файлов с комбинациями в папке {data_dir}")
        return stats
    
    print(f"🔍 Найдено {len(csv_files)} файлов с комбинациями")
    
    db = SessionLocal()
    
    try:
        for file_path in sorted(csv_files):
            stats['files_processed'] += 1
            try:
                import_combinations_file(file_path, db, stats)
                db.commit()
            except Exception as e:
                print(f"❌ Ошибка при обработке файла {file_path}: {e}")
                db.rollback()
                stats['errors'] += 1
        
        # Завершающий коммит на случай оставшихся изменений
        print(f"\n💾 Сохраняем все изменения в базу данных...")
        db.commit()
        print(f"✅ Все изменения сохранены!")
        
    except Exception as e:
        print(f"❌ Критическая ошибка: {e}")
        db.rollback()
        stats['errors'] += 1
    finally:
        db.close()
    
    return stats


def main():
    """Основная функция"""
    print("🚀 Массовый импорт всех комбинаций в базу данных")
    print("=" * 60)
    
    # Подтверждение через флаг/переменную окружения
    auto_confirm = (
        any(arg in ("--yes", "-y") for arg in sys.argv[1:])
        or os.getenv("IMPORT_YES", "").lower() in ("1", "true", "yes", "y", "да")
    )
    
    # Проверяем наличие папки data
    if not os.path.exists("data"):
        print("❌ Папка 'data' не найдена!")
        return
    
    # Подсчитываем файлы
    csv_files = glob.glob("data/*_full_assets.csv")
    if not csv_files:
        print("❌ Не найдено файлов с комбинациями (*_full_assets.csv) в папке data")
        return
    
    print(f"📁 Найдено файлов для импорта: {len(csv_files)}")
    
    # Примерный подсчет записей
    total_combinations = 0
    for file_path in csv_files:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                line_count = sum(1 for line in f) - 1  # Минус заголовок
                total_combinations += line_count
        except:
            pass
    
    print(f"📊 Примерное количество комбинаций: {total_combinations:,}")
    
    # Подтверждение
    if not auto_confirm:
        response = input(f"\n⚠️  Это добавит {total_combinations:,} активов в базу данных. Продолжить? (y/N): ")
        if response.lower() not in ['y', 'yes', 'да']:
            print("❌ Импорт отменен")
            return
    
    # Запуск импорта
    stats = import_all_combinations()
    
    # Итоговая статистика
    print("\n" + "=" * 60)
    print("📊 ИТОГОВАЯ СТАТИСТИКА ИМПОРТА:")
    print("=" * 60)
    print(f"📁 Обработано файлов: {stats['files_processed']}")
    print(f"📝 Обработано строк: {stats['processed']:,}")
    print(f"➕ Создано активов: {stats['created']:,}")
    print(f"⏭️  Пропущено дубликатов: {stats['skipped']:,}")
    print(f"❌ Ошибок: {stats['errors']:,}")
    
    if stats['created'] > 0:
        print(f"\n✅ Импорт завершен успешно!")
        print(f"🎉 В базу данных добавлено {stats['created']:,} новых активов!")
    else:
        print(f"\n⚠️  Новые активы не были созданы")


if __name__ == '__main__':
    main()
