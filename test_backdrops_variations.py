#!/usr/bin/env python3
"""
Скрипт для тестирования разных вариантов запроса фонов
"""
import requests
from urllib.parse import quote

BASE_URL = "https://api.changes.tg"

def test_backdrop_variations(collection_name):
    """Тестируем разные варианты запроса фонов"""
    print(f"\n--- Тестируем {collection_name} ---")
    
    encoded_name = quote(collection_name)
    
    # Вариант 1: без ?sorted
    try:
        url1 = f"{BASE_URL}/backdrops/{encoded_name}"
        print(f"Вариант 1 (без ?sorted): {url1}")
        
        response = requests.get(url1)
        print(f"  Статус: {response.status_code}")
        print(f"  Content-Type: {response.headers.get('Content-Type', 'Unknown')}")
        
        if response.status_code == 200:
            try:
                backdrops = response.json()
                print(f"  ✅ Найдено {len(backdrops)} фонов")
                return True, backdrops
            except:
                print(f"  ❌ Ошибка парсинга JSON")
        else:
            print(f"  ❌ Ошибка: {response.status_code}")
            
    except Exception as e:
        print(f"  ❌ Ошибка запроса: {e}")
    
    # Вариант 2: с session
    try:
        url2 = f"{BASE_URL}/backdrops/{encoded_name}?sorted"
        print(f"Вариант 2 (с session): {url2}")
        
        session = requests.Session()
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'en-US,en;q=0.9',
        })
        
        response = session.get(url2)
        print(f"  Статус: {response.status_code}")
        print(f"  Content-Type: {response.headers.get('Content-Type', 'Unknown')}")
        
        if response.status_code == 200:
            try:
                backdrops = response.json()
                print(f"  ✅ Найдено {len(backdrops)} фонов")
                return True, backdrops
            except:
                print(f"  ❌ Ошибка парсинга JSON")
        else:
            print(f"  ❌ Ошибка: {response.status_code}")
            
    except Exception as e:
        print(f"  ❌ Ошибка запроса: {e}")
    
    # Вариант 3: попробуем другой endpoint
    try:
        url3 = f"{BASE_URL}/gifts/{encoded_name}/backdrops"
        print(f"Вариант 3 (альтернативный endpoint): {url3}")
        
        response = requests.get(url3)
        print(f"  Статус: {response.status_code}")
        print(f"  Content-Type: {response.headers.get('Content-Type', 'Unknown')}")
        
        if response.status_code == 200:
            try:
                backdrops = response.json()
                print(f"  ✅ Найдено {len(backdrops)} фонов")
                return True, backdrops
            except:
                print(f"  ❌ Ошибка парсинга JSON")
        else:
            print(f"  ❌ Ошибка: {response.status_code}")
            
    except Exception as e:
        print(f"  ❌ Ошибка запроса: {e}")
    
    return False, []

def main():
    """Тестируем разные варианты"""
    print("Тестируем разные варианты запроса фонов...")
    
    test_collections = [
        "Snoop Dogg",
        "Santa Hat",
    ]
    
    collections_with_backdrops = []
    
    for collection in test_collections:
        has_backdrops, backdrops = test_backdrop_variations(collection)
        if has_backdrops:
            collections_with_backdrops.append(collection)
    
    print(f"\n{'='*60}")
    print("ИТОГОВЫЕ РЕЗУЛЬТАТЫ")
    print(f"{'='*60}")
    
    if collections_with_backdrops:
        print(f"✅ Найдены коллекции с фонами: {collections_with_backdrops}")
    else:
        print("❌ Коллекции с фонами не найдены")
        print("\n💡 Возможные причины:")
        print("1. Endpoint для фонов работает по-другому")
        print("2. Нужна авторизация")
        print("3. В браузере используется другой механизм")
        print("4. Фоны доступны только для определенных коллекций")

if __name__ == "__main__":
    main()
