#!/usr/bin/env python3
"""
Скрипт для генерации CSV файла с активами Stellar Rocket
"""
import csv

# Модели ракет с их редкостью
rocket_models = [
    ("Bitcoin", "Common"),
    ("Mission Uranus", "Common"),
    ("To The Moon", "Common"),
    ("Black Wing", "Rare"),
    ("Gunship", "Rare"),
    ("Jewels", "Rare"),
    ("Mega Death", "Rare"),
    ("Normandy", "Rare"),
    ("Nostromo", "Rare"),
    ("Space Bot", "Rare"),
    ("Space Veggie", "Rare"),
    ("Telegram", "Rare"),
    ("Chrome", "Epic"),
    ("Knowledge", "Epic"),
    ("Pepelatz", "Epic"),
    ("Planet Express", "Epic"),
    ("Police Box", "Epic"),
    ("Submarine", "Epic"),
    ("Alien Pizza", "Legendary"),
    ("Baby Carrot", "Legendary"),
    ("Clever Bird", "Legendary"),
    ("Doomsday", "Legendary"),
    ("Fishing Cat", "Legendary"),
    ("Laika", "Legendary"),
    ("Little Journey", "Legendary"),
    ("Pencil", "Legendary"),
    ("Squirrel", "Legendary"),
    ("Worm Gun", "Legendary"),
    ("Banana", "Legendary"),
    ("Cardboard", "Legendary"),
    ("Checkered", "Legendary"),
    ("First Step", "Legendary"),
    ("Flower Power", "Legendary"),
    ("Jet Bike", "Legendary"),
    ("Lava Lamp", "Legendary"),
    ("Malfunction", "Legendary"),
    ("Rocket Plush", "Legendary"),
    ("Silver Ride", "Legendary"),
    ("Soap Bubbles", "Legendary"),
    ("Astro Peach", "Legendary"),
    ("Fireworks", "Legendary"),
    ("Green Jelly", "Legendary"),
    ("Hornet", "Legendary"),
    ("Lollipop", "Legendary"),
    ("Neon Fuel", "Legendary"),
    ("Popsicle", "Legendary"),
    ("Ruby Sparkle", "Legendary"),
    ("Sky Ghost", "Legendary"),
    ("Unicorn", "Legendary"),
    ("Vintage Toy", "Legendary"),
]

# Фоны
backgrounds = [
    "Black", "Caramel", "Dark Lilac", "Silver Blue", "Camo Green", "Coral Red",
    "Desert Sand", "Onyx Black", "Fire Engine", "Shamrock Green", "Strawberry",
    "Pine Green", "Ranger Green", "Gunmetal", "Lemongrass", "Malachite",
    "Satin Gold", "Copper", "Rifle Green", "Sapphire", "Pacific Cyan",
    "Carrot Juice", "Jade Green", "Fandango", "Chestnut", "Feldgrau",
    "Tomato", "Orange", "Old Gold", "Platinum", "Chocolate", "Cyberpunk",
    "Navy Blue", "Persimmon", "Rosewood", "Midnight Blue", "Cappuccino",
    "Celtic Blue", "Electric Purple", "Electric Indigo", "Burgundy",
    "Hunter Green", "Marine Blue", "French Violet", "Pacific Green",
    "Mint Green", "Neon Blue", "Lavender", "Khaki Green", "Seal Brown",
    "Amber", "Moonstone", "Roman Silver", "Carmine", "Aquamarine",
    "Indigo Dye", "Emerald", "French Blue", "Dark Green", "Mustard",
    "Gunship Green", "Mystic Pearl", "Purple", "Raspberry", "Light Olive",
    "Pure Gold", "Pistachio", "Burnt Sienna", "Steel Grey", "Mexican Pink",
    "Ivory White", "Turquoise", "Deep Cyan", "Sky Blue", "Cobalt Blue",
    "Grape", "Battleship Grey", "Azure Blue", "English Violet", "Tactical Pine"
]

# Функция для определения цены на основе редкости
def get_price_by_rarity(rarity):
    return 225

def generate_csv():
    """Генерация CSV файла с активами Stellar Rocket"""
    
    filename = "stellar_rocket_assets.csv"
    
    with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
        fieldnames = ['type', 'domain', 'gift_name', 'gift_model', 'gift_background', 'rarity', 'price', 'currency', 'source']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        
        # Записываем заголовок
        writer.writeheader()
        
        # Генерируем все комбинации
        total_combinations = 0
        for model, rarity in rocket_models:
            price = get_price_by_rarity(rarity)
            for background in backgrounds:
                writer.writerow({
                    'type': 'GIFT',
                    'domain': 'OFFCHAIN_STARS',
                    'gift_name': 'Stellar Rocket',
                    'gift_model': model,
                    'gift_background': background,
                    'rarity': rarity,
                    'price': price,
                    'currency': 'STARS',
                    'source': 'manual'
                })
                total_combinations += 1
    
    print(f"✅ Создан файл {filename}")
    print(f"📊 Всего комбинаций: {total_combinations}")
    print(f"🚀 Моделей ракет: {len(rocket_models)}")
    print(f"🎨 Фонов: {len(backgrounds)}")
    print(f"📈 Комбинаций на модель: {len(backgrounds)}")

if __name__ == '__main__':
    generate_csv()


