#!/usr/bin/env python3
"""
Скрипт для создания комбинаций моделей и фонов для каждой коллекции
"""
import os
import json
import csv
import glob

def get_rarity(rarity_permille):
    """Определяем редкость на основе rarityPermille"""
    if rarity_permille <= 5:
        return "Epic"
    elif rarity_permille <= 15:
        return "Rare"
    else:
        return "Common"

def calculate_price(model_rarity, backdrop_rarity):
    """Рассчитываем цену на основе редкости модели и фона"""
    base_price = 150  # Базовая цена в STARS
    
    # Дополнительная стоимость за редкость модели
    if model_rarity == "Epic":
        base_price += 50
    elif model_rarity == "Rare":
        base_price += 25
    
    # Дополнительная стоимость за редкость фона
    if backdrop_rarity == "Epic":
        base_price += 50
    elif backdrop_rarity == "Rare":
        base_price += 25
    
    return base_price

def find_backdrop_file(collection_name):
    """Ищем файл с фонами для коллекции"""
    # Ищем файлы с фонами в разных форматах
    possible_names = [
        f"{collection_name} backdrops.json",
        f"{collection_name.replace(' ', '_')}_backdrops.json",
        f"{collection_name.replace(' ', '')}backdrops.json",
    ]
    
    for name in possible_names:
        filepath = f"data/{name}"
        if os.path.exists(filepath):
            return filepath
    
    # Если не нашли, ищем по паттерну
    pattern = f"data/*{collection_name.replace(' ', '*')}*backdrops*.json"
    files = glob.glob(pattern)
    if files:
        return files[0]
    
    return None

def create_combinations_for_collection(collection_name, models_file, backdrops_file):
    """Создаем комбинации для одной коллекции"""
    print(f"  Создаем комбинации для: {collection_name}")
    
    # Загружаем модели
    try:
        with open(models_file, 'r', encoding='utf-8') as f:
            models = json.load(f)
        print(f"    Загружено {len(models)} моделей")
    except Exception as e:
        print(f"    ❌ Ошибка загрузки моделей: {e}")
        return False
    
    # Загружаем фоны
    try:
        with open(backdrops_file, 'r', encoding='utf-8') as f:
            backdrops = json.load(f)
        print(f"    Загружено {len(backdrops)} фонов")
    except Exception as e:
        print(f"    ❌ Ошибка загрузки фонов: {e}")
        return False
    
    # Создаем CSV с комбинациями
    safe_name = collection_name.replace(' ', '_')
    csv_filename = f"data/{safe_name}_full_assets.csv"
    
    try:
        with open(csv_filename, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = [
                'Collection', 'Model Name', 'Model Rarity', 'Model RarityPermille',
                'Backdrop Name', 'Backdrop Rarity', 'Backdrop RarityPermille',
                'Price (STARS)', 'Total Combinations'
            ]
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            
            total_combinations = 0
            
            for model in models:
                model_rarity = get_rarity(model.get('rarityPermille', 20))
                
                for backdrop in backdrops:
                    backdrop_rarity = get_rarity(backdrop.get('rarityPermille', 20))
                    price = calculate_price(model_rarity, backdrop_rarity)
                    
                    writer.writerow({
                        'Collection': collection_name,
                        'Model Name': model.get('name', 'Unknown'),
                        'Model Rarity': model_rarity,
                        'Model RarityPermille': model.get('rarityPermille', 20),
                        'Backdrop Name': backdrop.get('name', 'Unknown'),
                        'Backdrop Rarity': backdrop_rarity,
                        'Backdrop RarityPermille': backdrop.get('rarityPermille', 20),
                        'Price (STARS)': price,
                        'Total Combinations': len(models) * len(backdrops)
                    })
                    
                    total_combinations += 1
        
        print(f"    ✅ Создан CSV: {csv_filename}")
        print(f"    📊 Всего комбинаций: {total_combinations}")
        return True
        
    except Exception as e:
        print(f"    ❌ Ошибка создания CSV: {e}")
        return False

def main():
    """Основная функция"""
    print("🔧 Создаем комбинации моделей и фонов...")
    
    if not os.path.exists('data'):
        print("❌ Папка 'data' не найдена. Сначала запусти скрипт скачивания!")
        return
    
    # Ищем все файлы с моделями
    model_files = glob.glob('data/*_models.json')
    if not model_files:
        print("❌ Файлы с моделями не найдены. Сначала запусти скрипт скачивания!")
        return
    
    print(f"📁 Найдено {len(model_files)} файлов с моделями")
    
    # Обрабатываем каждую коллекцию
    successful_collections = 0
    total_combinations = 0
    
    for model_file in model_files:
        # Извлекаем название коллекции из имени файла
        filename = os.path.basename(model_file)
        collection_name = filename.replace('_models.json', '').replace('_', ' ')
        
        print(f"\n--- Обрабатываем коллекцию: {collection_name} ---")
        
        # Ищем файл с фонами
        backdrops_file = find_backdrop_file(collection_name)
        
        if backdrops_file:
            print(f"  Найден файл фонов: {os.path.basename(backdrops_file)}")
            
            # Создаем комбинации
            if create_combinations_for_collection(collection_name, model_file, backdrops_file):
                successful_collections += 1
                # Подсчитываем комбинации
                try:
                    with open(model_file, 'r', encoding='utf-8') as f:
                        models = json.load(f)
                    with open(backdrops_file, 'r', encoding='utf-8') as f:
                        backdrops = json.load(f)
                    total_combinations += len(models) * len(backdrops)
                except:
                    pass
            else:
                print(f"  ❌ Ошибка создания комбинаций")
        else:
            print(f"  ⚠️  Файл с фонами не найден для {collection_name}")
            print(f"     Ожидаемый формат: '{collection_name} backdrops.json'")
    
    # Итоговая статистика
    print(f"\n{'='*60}")
    print("ИТОГОВАЯ СТАТИСТИКА")
    print(f"{'='*60}")
    print(f"Всего коллекций: {len(model_files)}")
    print(f"Успешно обработано: {successful_collections}")
    print(f"Всего комбинаций: {total_combinations}")
    
    if successful_collections > 0:
        print(f"\n✅ Комбинации созданы! CSV файлы сохранены в папке 'data'")
    else:
        print(f"\n❌ Комбинации не созданы. Проверь файлы с фонами!")

if __name__ == "__main__":
    main()
