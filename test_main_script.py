#!/usr/bin/env python3
"""
Тестовая версия основного скрипта (только первые 3 коллекции)
"""
import json
import csv
import requests
import time
import os
from urllib.parse import quote

# Создаем папку data если её нет
os.makedirs('data', exist_ok=True)

# Базовый URL API
BASE_URL = "https://api.changes.tg"

def get_gift_collections():
    """Получаем список всех коллекций подарков"""
    try:
        response = requests.get(f"{BASE_URL}/gifts")
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"Ошибка при получении списка коллекций: {e}")
        return []

def get_gift_models(gift_name):
    """Получаем модели для конкретной коллекции"""
    try:
        encoded_name = quote(gift_name)
        response = requests.get(f"{BASE_URL}/models/{encoded_name}?sorted")
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"  Ошибка при получении моделей для {gift_name}: {e}")
        return []

def get_gift_backdrops(gift_name):
    """Получаем фоны для конкретной коллекции"""
    try:
        encoded_name = quote(gift_name)
        response = requests.get(f"{BASE_URL}/backdrops/{encoded_name}?sorted")
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            print(f"  Фоны для {gift_name} не найдены (404)")
            return []
        else:
            print(f"  HTTP ошибка при получении фонов для {gift_name}: {e}")
            return []
    except Exception as e:
        print(f"  Ошибка при получении фонов для {gift_name}: {e}")
        return []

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
    base_price = 150
    
    # Дополнительная цена за редкие модели
    if model_rarity == "Epic":
        base_price += 50
    elif model_rarity == "Rare":
        base_price += 25
    
    # Дополнительная цена за редкие фоны
    if backdrop_rarity == "Epic":
        base_price += 50
    elif backdrop_rarity == "Rare":
        base_price += 25
    
    return base_price

def generate_collection_csv(gift_name, models, backdrops):
    """Генерируем CSV файл для конкретной коллекции с комбинациями модель+фон"""
    if not models or not backdrops:
        print(f"Пропускаем {gift_name}: нет моделей или фонов")
        return
    
    # Создаем безопасное имя файла
    safe_filename = gift_name.replace(' ', '_').replace('/', '_').replace('\\', '_')
    csv_filename = f"data/{safe_filename}_full_assets.csv"
    
    with open(csv_filename, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        
        # Заголовок
        writer.writerow(['type', 'domain', 'gift_name', 'gift_model', 'gift_background', 'rarity', 'price', 'currency', 'source'])
        
        # Генерируем все комбинации
        for model in models:
            model_name = model.get('name', 'Unknown')
            model_rarity = get_rarity(model.get('rarityPermille', 30))
            
            for backdrop in backdrops:
                backdrop_name = backdrop.get('name', 'Unknown')
                backdrop_rarity = get_rarity(backdrop.get('rarityPermille', 30))
                
                # Рассчитываем цену
                price = calculate_price(model_rarity, backdrop_rarity)
                
                writer.writerow([
                    'GIFT',
                    'OFFCHAIN_STARS',
                    gift_name,
                    model_name,
                    backdrop_name,
                    backdrop_rarity,
                    price,
                    'STARS',
                    'api'
                ])
    
    print(f"Создан файл: {csv_filename}")
    print(f"  Моделей: {len(models)}")
    print(f"  Фонов: {len(backdrops)}")
    print(f"  Комбинаций: {len(models) * len(backdrops)}")

def generate_collection_csv_models_only(gift_name, models):
    """Генерируем CSV файл для коллекции только с моделями (без фонов)"""
    if not models:
        print(f"Пропускаем {gift_name}: нет моделей")
        return
    
    # Создаем безопасное имя файла
    safe_filename = gift_name.replace(' ', '_').replace('/', '_').replace('\\', '_')
    csv_filename = f"data/{safe_filename}_models_only.csv"
    
    with open(csv_filename, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        
        # Заголовок
        writer.writerow(['type', 'domain', 'gift_name', 'gift_model', 'rarity', 'price', 'currency', 'source'])
        
        # Генерируем записи только для моделей
        for model in models:
            model_name = model.get('name', 'Unknown')
            model_rarity = get_rarity(model.get('rarityPermille', 30))
            
            # Рассчитываем цену только на основе редкости модели
            if model_rarity == "Epic":
                price = 200
            elif model_rarity == "Rare":
                price = 175
            else:
                price = 150
            
            writer.writerow([
                'GIFT',
                'OFFCHAIN_STARS',
                gift_name,
                model_name,
                model_rarity,
                price,
                'STARS',
                'api'
            ])
    
    print(f"Создан файл: {csv_filename}")
    print(f"  Моделей: {len(models)}")
    print(f"  Фонов: нет")
    print(f"  Записей: {len(models)}")

def save_collection_data(gift_name, models, backdrops):
    """Сохраняем сырые данные коллекции в JSON файлы"""
    safe_filename = gift_name.replace(' ', '_').replace('/', '_').replace('\\', '_')
    
    # Сохраняем модели
    models_filename = f"data/{safe_filename}_models.json"
    with open(models_filename, 'w', encoding='utf-8') as f:
        json.dump(models, f, indent=2, ensure_ascii=False)
    
    # Сохраняем фоны (если есть)
    if backdrops:
        backdrops_filename = f"data/{safe_filename}_backdrops.json"
        with open(backdrops_filename, 'w', encoding='utf-8') as f:
            json.dump(backdrops, f, indent=2, ensure_ascii=False)

def main():
    """Основная функция - тестируем только первые 3 коллекции"""
    print("Тестируем основной скрипт генерации коллекций (первые 3)...")
    
    # Получаем список всех коллекций
    gift_collections = get_gift_collections()
    print(f"Найдено {len(gift_collections)} коллекций подарков")
    
    if not gift_collections:
        print("Не удалось получить список коллекций")
        return
    
    # Обрабатываем только первые 3 коллекции для теста
    test_collections = gift_collections[:3]
    print(f"Тестируем первые {len(test_collections)} коллекций:")
    for i, gift in enumerate(test_collections, 1):
        print(f"  {i}. {gift}")
    
    # Счетчики для статистики
    total_models = 0
    total_backdrops = 0
    total_combinations = 0
    collections_with_backdrops = 0
    collections_models_only = 0
    
    # Обрабатываем каждую тестовую коллекцию
    for i, gift_name in enumerate(test_collections, 1):
        print(f"\n[{i}/{len(test_collections)}] Обрабатываем коллекцию: {gift_name}")
        
        # Получаем модели и фоны
        models = get_gift_models(gift_name)
        backdrops = get_gift_backdrops(gift_name)
        
        if models:
            # Сохраняем сырые данные
            save_collection_data(gift_name, models, backdrops)
            
            if backdrops:
                # Генерируем CSV с комбинациями модель+фон
                generate_collection_csv(gift_name, models, backdrops)
                collections_with_backdrops += 1
                total_combinations += len(models) * len(backdrops)
            else:
                # Генерируем CSV только с моделями (без фонов)
                generate_collection_csv_models_only(gift_name, models)
                collections_models_only += 1
            
            total_models += len(models)
            if backdrops:
                total_backdrops += len(backdrops)
            
            # Небольшая задержка чтобы не перегружать API
            time.sleep(1)
        else:
            print(f"  Пропускаем {gift_name}: нет моделей")
    
    # Выводим итоговую статистику
    print(f"\n{'='*60}")
    print("ИТОГОВАЯ СТАТИСТИКА")
    print(f"{'='*60}")
    print(f"Всего коллекций: {len(test_collections)}")
    print(f"Коллекций с фонами: {collections_with_backdrops}")
    print(f"Коллекций только с моделями: {collections_models_only}")
    print(f"Всего моделей: {total_models}")
    print(f"Всего фонов: {total_backdrops}")
    print(f"Всего комбинаций модель+фон: {total_combinations}")
    print(f"Всего записей: {total_models + total_combinations}")
    print(f"\nТестирование завершено! Файлы сохранены в папке 'data'")

if __name__ == "__main__":
    main()
