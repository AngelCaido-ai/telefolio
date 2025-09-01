#!/usr/bin/env python3
"""
Скрипт для тестирования API фонов для разных коллекций
"""
import requests
from urllib.parse import quote

BASE_URL = "https://api.changes.tg"

def test_collection_backdrops(collection_name):
    """Тестируем получение фонов для конкретной коллекции"""
    try:
        encoded_name = quote(collection_name)
        url = f"{BASE_URL}/backdrops/{encoded_name}?sorted"
        print(f"Тестируем: {url}")
        
        response = requests.get(url)
        
        if response.status_code == 200:
            try:
                backdrops = response.json()
                print(f"✅ {collection_name}: найдено {len(backdrops)} фонов")
                if backdrops:
                    print(f"   Первый фон: {backdrops[0].get('name', 'Unknown')}")
                return True, backdrops
            except Exception as e:
                print(f"❌ {collection_name}: ошибка парсинга JSON: {e}")
                return False, []
        elif response.status_code == 404:
            print(f"❌ {collection_name}: фоны не найдены (404)")
            return False, []
        else:
            print(f"❌ {collection_name}: HTTP ошибка {response.status_code}")
            return False, []
            
    except Exception as e:
        print(f"❌ {collection_name}: ошибка запроса: {e}")
        return False, []

def main():
    """Тестируем фоны для разных коллекций"""
    print("Тестируем API фонов для разных коллекций...")
    
    # Тестируем коллекции, которые могут иметь фоны
    test_collections = [
        "Snoop Dogg",
        "Santa Hat", 
        "Signet Ring",
        "Precious Peach",
        "Plush Pepe",
        "Spiced Wine",
        "Stellar Rocket",  # Возможно, имеет фоны
        "Jolly Chimp",     # Возможно, имеет фоны
    ]
    
    collections_with_backdrops = []
    collections_without_backdrops = []
    
    for collection in test_collections:
        print(f"\n--- Тестируем {collection} ---")
        has_backdrops, backdrops = test_collection_backdrops(collection)
        
        if has_backdrops:
            collections_with_backdrops.append(collection)
        else:
            collections_without_backdrops.append(collection)
    
    print(f"\n{'='*60}")
    print("ИТОГОВЫЕ РЕЗУЛЬТАТЫ")
    print(f"{'='*60}")
    print(f"Коллекции С фонами ({len(collections_with_backdrops)}):")
    for coll in collections_with_backdrops:
        print(f"  ✅ {coll}")
    
    print(f"\nКоллекции БЕЗ фонов ({len(collections_without_backdrops)}):")
    for coll in collections_without_backdrops:
        print(f"  ❌ {coll}")
    
    print(f"\nВывод: Некоторые коллекции имеют фоны, некоторые - нет.")
    print(f"Нужно проверять каждую коллекцию индивидуально.")

if __name__ == "__main__":
    main()
