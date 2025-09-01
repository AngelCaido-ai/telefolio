#!/usr/bin/env python3
"""
Скрипт для проверки прогресса генерации коллекций подарков
"""
import os
import json
import csv

def check_progress():
    """Проверяем прогресс генерации коллекций"""
    if not os.path.exists('data'):
        print("Папка 'data' не найдена!")
        return
    
    # Получаем список всех файлов
    files = os.listdir('data')
    
    # Анализируем файлы
    collections = {}
    total_models = 0
    total_backdrops = 0
    total_combinations = 0
    
    for filename in files:
        if filename.endswith('_models.json'):
            collection_name = filename.replace('_models.json', '').replace('_', ' ')
            
            # Читаем количество моделей
            try:
                with open(f'data/{filename}', 'r', encoding='utf-8') as f:
                    models = json.load(f)
                    collections[collection_name] = {
                        'models': len(models),
                        'backdrops': 0,
                        'has_backdrops': False,
                        'csv_type': 'models_only'
                    }
                    total_models += len(models)
            except Exception as e:
                print(f"Ошибка при чтении {filename}: {e}")
        
        elif filename.endswith('_backdrops.json'):
            collection_name = filename.replace('_backdrops.json', '').replace('_', ' ')
            
            # Читаем количество фонов
            try:
                with open(f'data/{filename}', 'r', encoding='utf-8') as f:
                    backdrops = json.load(f)
                    if collection_name in collections:
                        collections[collection_name]['backdrops'] = len(backdrops)
                        collections[collection_name]['has_backdrops'] = True
                        total_backdrops += len(backdrops)
            except Exception as e:
                print(f"Ошибка при чтении {filename}: {e}")
        
        elif filename.endswith('_full_assets.csv'):
            collection_name = filename.replace('_full_assets.csv', '').replace('_', ' ')
            if collection_name in collections:
                collections[collection_name]['csv_type'] = 'full_assets'
                
                # Подсчитываем количество комбинаций
                try:
                    with open(f'data/{filename}', 'r', encoding='utf-8') as f:
                        reader = csv.reader(f)
                        next(reader)  # Пропускаем заголовок
                        row_count = sum(1 for row in reader)
                        collections[collection_name]['combinations'] = row_count
                        total_combinations += row_count
                except Exception as e:
                    print(f"Ошибка при подсчете строк в {filename}: {e}")
        
        elif filename.endswith('_models_only.csv'):
            collection_name = filename.replace('_models_only.csv', '').replace('_', ' ')
            if collection_name in collections:
                collections[collection_name]['csv_type'] = 'models_only'
    
    # Выводим статистику
    print(f"{'='*80}")
    print("ПРОГРЕСС ГЕНЕРАЦИИ КОЛЛЕКЦИЙ ПОДАРКОВ")
    print(f"{'='*80}")
    
    collections_with_backdrops = 0
    collections_models_only = 0
    
    for name, info in sorted(collections.items()):
        if info['has_backdrops']:
            collections_with_backdrops += 1
            print(f"✅ {name}: {info['models']} моделей + {info['backdrops']} фонов = {info.get('combinations', 'N/A')} комбинаций")
        else:
            collections_models_only += 1
            print(f"📋 {name}: {info['models']} моделей (без фонов)")
    
    print(f"\n{'='*80}")
    print("ИТОГОВАЯ СТАТИСТИКА")
    print(f"{'='*80}")
    print(f"Всего коллекций: {len(collections)}")
    print(f"Коллекций с фонами: {collections_with_backdrops}")
    print(f"Коллекций только с моделями: {collections_models_only}")
    print(f"Всего моделей: {total_models}")
    print(f"Всего фонов: {total_backdrops}")
    print(f"Всего комбинаций модель+фон: {total_combinations}")
    print(f"Всего записей: {total_models + total_combinations}")
    
    # Проверяем, какие коллекции могут иметь фоны
    print(f"\n{'='*80}")
    print("КОЛЛЕКЦИИ БЕЗ ФОНОВ (возможно, имеют фоны в API)")
    print(f"{'='*80}")
    
    collections_without_backdrops = [name for name, info in collections.items() if not info['has_backdrops']]
    if collections_without_backdrops:
        for name in collections_without_backdrops[:10]:
            print(f"  - {name}")
        if len(collections_without_backdrops) > 10:
            print(f"  ... и еще {len(collections_without_backdrops) - 10}")
    else:
        print("  Все коллекции имеют фоны!")

if __name__ == "__main__":
    check_progress()
