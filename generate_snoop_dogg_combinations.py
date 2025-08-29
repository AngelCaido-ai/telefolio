#!/usr/bin/env python3
"""
Скрипт для генерации всех комбинаций моделей Snoop Dogg с фонами
"""
import json
import csv

# Читаем модели Snoop Dogg
snoop_models = [
    "Funky Homie", "Club Dawg", "Y2K Skin", "Old School", "Black Diamond",
    "Afro Disco", "Goldizzle", "Huggy Bear", "Black Gold", "Double G",
    "Shower Cap", "AI Dogg", "Blonde", "Chill Homie", "King Snoop",
    "Bollywood", "Streetwise", "Beanie", "Chow Wow", "Retro Vibe",
    "Purple Hoodie", "Red Fur Coat", "Captain Mack", "Team USA", "Long Beach",
    "Barks Lightyear", "Peach Mode", "Emerald", "Silver", "Label Lord",
    "Cold Topaz", "Chrome", "Doggfather", "Barks A Locks", "King Ruby",
    "Doberman", "Dapper Doggo", "Green Light", "Backspin", "Super Bowl",
    "Plastic Beach", "Olympics", "Yap Yap", "Woofee", "Fish Hat",
    "Iconic Dude", "Groove Pup", "Sapphire", "Bow Wizzle", "Horseman"
]

# Читаем фоны из JSON
with open('snoop dogg backdrop.json', 'r', encoding='utf-8') as f:
    backdrops = json.load(f)

# Определяем редкость на основе rarityPermille
def get_rarity(rarity_permille):
    if rarity_permille <= 5:
        return "Epic"
    elif rarity_permille <= 15:
        return "Rare"
    else:
        return "Common"

# Генерируем CSV
with open('snoop_dogg_full_assets.csv', 'w', newline='', encoding='utf-8') as csvfile:
    writer = csv.writer(csvfile)
    
    # Заголовок
    writer.writerow(['type', 'domain', 'gift_name', 'gift_model', 'gift_background', 'rarity', 'price', 'currency', 'source'])
    
    # Генерируем все комбинации
    for model in snoop_models:
        for backdrop in backdrops:
            backdrop_name = backdrop['name']
            backdrop_rarity = get_rarity(backdrop['rarityPermille'])
            
            # Цена зависит от редкости модели и фона
            if model in ["Goldizzle", "King Snoop", "Doggfather"]:  # Epic модели
                price = 200
            elif model in ["AI Dogg", "Red Fur Coat", "Label Lord", "Doberman", "Plastic Beach", "Horseman"]:  # Rare модели
                price = 175
            else:  # Common модели
                price = 150
            
            # Дополнительная цена за редкие фоны
            if backdrop_rarity == "Epic":
                price += 50
            elif backdrop_rarity == "Rare":
                price += 25
            
            writer.writerow([
                'GIFT',
                'OFFCHAIN_STARS',
                'Snoop Dogg',
                model,
                backdrop_name,
                backdrop_rarity,
                price,
                'STARS',
                'manual'
            ])

print(f"Создано {len(snoop_models)} моделей × {len(backdrops)} фонов = {len(snoop_models) * len(backdrops)} комбинаций")
print("Файл сохранен как: snoop_dogg_full_assets.csv")
