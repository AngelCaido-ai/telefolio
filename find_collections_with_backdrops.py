#!/usr/bin/env python3
"""
Скрипт для поиска коллекций, которые имеют фоны
"""
import requests
from urllib.parse import quote
import time

BASE_URL = "https://api.changes.tg"

def get_all_collections():
    """Получаем список всех коллекций"""
    try:
        response = requests.get(f"{BASE_URL}/gifts")
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"Ошибка при получении списка коллекций: {e}")
        return []

def check_collection_backdrops(collection_name):
    """Проверяем, есть ли фоны у коллекции"""
    try:
        encoded_name = quote(collection_name)
        url = f"{BASE_URL}/backdrops/{encoded_name}?sorted"
        
        response = requests.get(url)
        
        if response.status_code == 200:
            try:
                backdrops = response.json()
                return True, len(backdrops)
            except:
                return False, 0
        else:
            return False, 0
            
    except Exception as e:
        return False, 0

def main():
    """Ищем коллекции с фонами"""
    print("Ищем коллекции с фонами...")
    
    # Получаем все коллекции
    collections = get_all_collections()
    if not collections:
        print("Не удалось получить список коллекций")
        return
    
    print(f"Найдено {len(collections)} коллекций")
    
    # Проверяем первые 20 коллекций для теста
    test_collections = collections[:20]
    print(f"Тестируем первые {len(test_collections)} коллекций...")
    
    collections_with_backdrops = []
    collections_without_backdrops = []
    
    for i, collection in enumerate(test_collections, 1):
        print(f"[{i}/{len(test_collections)}] Проверяем: {collection}")
        
        has_backdrops, backdrop_count = check_collection_backdrops(collection)
        
        if has_backdrops:
            collections_with_backdrops.append((collection, backdrop_count))
            print(f"  ✅ Найдено {backdrop_count} фонов")
        else:
            collections_without_backdrops.append(collection)
            print(f"  ❌ Фоны не найдены")
        
        # Небольшая задержка
        time.sleep(0.5)
    
    print(f"\n{'='*60}")
    print("РЕЗУЛЬТАТЫ ПОИСКА")
    print(f"{'='*60}")
    
    if collections_with_backdrops:
        print(f"Коллекции С фонами ({len(collections_with_backdrops)}):")
        for collection, count in collections_with_backdrops:
            print(f"  ✅ {collection}: {count} фонов")
    else:
        print("❌ Коллекции с фонами не найдены")
    
    print(f"\nКоллекции БЕЗ фонов ({len(collections_without_backdrops)}):")
    for collection in collections_without_backdrops[:10]:
        print(f"  ❌ {collection}")
    if len(collections_without_backdrops) > 10:
        print(f"  ... и еще {len(collections_without_backdrops) - 10}")
    
    print(f"\nВывод: Если все коллекции возвращают 404 для фонов,")
    print(f"возможно, фоны доступны только для определенных коллекций")
    print(f"или API работает по-другому.")

if __name__ == "__main__":
    main()
