#!/usr/bin/env python3
"""
Скрипт для анализа файлов фонов и сопоставления их с коллекциями
"""
import os
import json
import glob

def analyze_backdrop_files():
    """Анализируем файлы фонов в папке data"""
    print("Анализируем файлы фонов...")
    
    # Ищем все файлы с фонами
    backdrop_files = []
    for pattern in ['data/backdrops*.json', 'data/*backdrops*.json']:
        backdrop_files.extend(glob.glob(pattern))
    
    print(f"Найдено файлов с фонами: {len(backdrop_files)}")
    
    total_backdrops = 0
    collections_with_backdrops = {}
    
    for filepath in backdrop_files:
        filename = os.path.basename(filepath)
        print(f"\nАнализируем файл: {filename}")
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                backdrops = json.load(f)
            
            print(f"  Количество фонов: {len(backdrops)}")
            total_backdrops += len(backdrops)
            
            # Анализируем структуру фонов
            if backdrops:
                first_backdrop = backdrops[0]
                print(f"  Пример фона: {first_backdrop.get('name', 'Unknown')}")
                print(f"  Поля: {list(first_backdrop.keys())}")
                
                # Проверяем, есть ли поле backdropId
                if 'backdropId' in first_backdrop:
                    print(f"  Есть backdropId: {first_backdrop['backdropId']}")
                
                # Проверяем редкость
                rarity = first_backdrop.get('rarityPermille', 'Unknown')
                print(f"  Редкость: {rarity}‰")
            
            # Пытаемся определить, к какой коллекции относятся фоны
            # Поскольку у нас есть файлы с номерами, возможно это разные коллекции
            collection_name = filename.replace('.json', '').replace('backdrops', '').strip()
            if collection_name:
                collections_with_backdrops[collection_name] = len(backdrops)
            
        except Exception as e:
            print(f"  Ошибка при чтении файла: {e}")
    
    print(f"\n{'='*60}")
    print("ИТОГОВАЯ СТАТИСТИКА")
    print(f"{'='*60}")
    print(f"Всего файлов с фонами: {len(backdrop_files)}")
    print(f"Всего фонов: {total_backdrops}")
    
    if collections_with_backdrops:
        print(f"\nКоллекции с фонами:")
        for collection, count in collections_with_backdrops.items():
            print(f"  {collection}: {count} фонов")
    
    # Теперь давайте попробуем понять, как связать фоны с коллекциями
    print(f"\n{'='*60}")
    print("АНАЛИЗ СВЯЗИ ФОНОВ С КОЛЛЕКЦИЯМИ")
    print(f"{'='*60}")
    
    # Проверяем, есть ли в файлах фонов информация о том, к какой коллекции они относятся
    for filepath in backdrop_files[:2]:  # Проверяем первые 2 файла
        filename = os.path.basename(filepath)
        print(f"\nДетальный анализ: {filename}")
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                backdrops = json.load(f)
            
            if backdrops:
                # Показываем первые 3 фона
                for i, backdrop in enumerate(backdrops[:3], 1):
                    print(f"  Фон {i}: {backdrop.get('name', 'Unknown')}")
                    print(f"    Поля: {list(backdrop.keys())}")
                    if 'backdropId' in backdrop:
                        print(f"    ID: {backdrop['backdropId']}")
                    if 'rarityPermille' in backdrop:
                        print(f"    Редкость: {backdrop['rarityPermille']}‰")
                    print()
                
        except Exception as e:
            print(f"  Ошибка: {e}")

def check_collection_backdrops():
    """Проверяем, какие коллекции имеют фоны через API"""
    print(f"\n{'='*60}")
    print("ПРОВЕРКА ФОНОВ КОЛЛЕКЦИЙ ЧЕРЕЗ API")
    print(f"{'='*60}")
    
    # Список коллекций, которые точно имеют фоны
    collections_with_backdrops = [
        "Snoop Dogg",  # У нас есть файл с фонами
        # Добавим другие коллекции, которые могут иметь фоны
    ]
    
    print("Коллекции, которые могут иметь фоны:")
    for collection in collections_with_backdrops:
        print(f"  - {collection}")
    
    print(f"\nРекомендация: Проверить API для каждой коллекции отдельно")
    print(f"Возможно, фоны доступны только для определенных коллекций")

if __name__ == "__main__":
    analyze_backdrop_files()
    check_collection_backdrops()
