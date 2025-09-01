#!/usr/bin/env python3
"""
Скрипт для генерации всех комбинаций моделей Snoop Dogg с фонами используя API
"""
import json
import csv
import requests
from urllib.parse import quote

# Базовый URL API
BASE_URL = "https://api.changes.tg"

def get_snoop_dogg_models():
    """Получаем модели Snoop Dogg с API"""
    try:
        response = requests.get(f"{BASE_URL}/models/Snoop%20Dogg?sorted")
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"Ошибка при получении моделей Snoop Dogg: {e}")
        return []

def get_snoop_dogg_backdrops():
    """Получаем фоны Snoop Dogg с API"""
    try:
        response = requests.get(f"{BASE_URL}/backdrops/snoop%20dogg")
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"Ошибка при получении фонов Snoop Dogg: {e}")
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

def main():
    """Основная функция"""
    print("Получаем данные Snoop Dogg с API...")
    
    # Получаем модели и фоны
    models = get_snoop_dogg_models()
    backdrops = get_snoop_dogg_backdrops()
    
    if not models or not backdrops:
        print("Не удалось получить данные с API")
        return
    
    print(f"Получено {len(models)} моделей и {len(backdrops)} фонов")
    
    # Создаем папку data если её нет
    import os
    os.makedirs('data', exist_ok=True)
    
    # Сохраняем сырые данные
    with open('data/Snoop_Dogg_models.json', 'w', encoding='utf-8') as f:
        json.dump(models, f, indent=2, ensure_ascii=False)
    
    with open('data/Snoop_Dogg_backdrops.json', 'w', encoding='utf-8') as f:
        json.dump(backdrops, f, indent=2, ensure_ascii=False)
    
    # Генерируем CSV
    csv_filename = 'data/Snoop_Dogg_full_assets.csv'
    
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
                    'Snoop Dogg',
                    model_name,
                    backdrop_name,
                    backdrop_rarity,
                    price,
                    'STARS',
                    'api'
                ])
    
    print(f"\nСоздан файл: {csv_filename}")
    print(f"Создано {len(models)} моделей × {len(backdrops)} фонов = {len(models) * len(backdrops)} комбинаций")
    print("Сырые данные сохранены в JSON файлы в папке data/")

if __name__ == "__main__":
    main()
