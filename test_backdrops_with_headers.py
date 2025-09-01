#!/usr/bin/env python3
"""
Скрипт для тестирования API фонов с правильными заголовками браузера
"""
import requests
from urllib.parse import quote

BASE_URL = "https://api.changes.tg"

def test_collection_backdrops_with_headers(collection_name):
    """Тестируем получение фонов с заголовками браузера"""
    try:
        encoded_name = quote(collection_name)
        url = f"{BASE_URL}/backdrops/{encoded_name}?sorted"
        print(f"Тестируем: {url}")
        
        # Заголовки, которые использует браузер
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        
        response = requests.get(url, headers=headers)
        
        print(f"  Статус: {response.status_code}")
        print(f"  Content-Type: {response.headers.get('Content-Type', 'Unknown')}")
        print(f"  Content-Length: {response.headers.get('Content-Length', 'Unknown')}")
        
        if response.status_code == 200:
            try:
                backdrops = response.json()
                print(f"  ✅ {collection_name}: найдено {len(backdrops)} фонов")
                if backdrops:
                    print(f"     Первый фон: {backdrops[0].get('name', 'Unknown')}")
                return True, backdrops
            except Exception as e:
                print(f"  ❌ {collection_name}: ошибка парсинга JSON: {e}")
                # Показываем первые 200 символов ответа
                content = response.text[:200]
                print(f"     Начало ответа: {repr(content)}")
                return False, []
        elif response.status_code == 404:
            print(f"  ❌ {collection_name}: фоны не найдены (404)")
            return False, []
        else:
            print(f"  ❌ {collection_name}: HTTP ошибка {response.status_code}")
            return False, []
            
    except Exception as e:
        print(f"  ❌ {collection_name}: ошибка запроса: {e}")
        return False, []

def main():
    """Тестируем фоны для разных коллекций с заголовками браузера"""
    print("Тестируем API фонов с заголовками браузера...")
    
    # Тестируем коллекции
    test_collections = [
        "Snoop Dogg",
        "Santa Hat", 
        "Signet Ring",
        "Precious Peach",
    ]
    
    collections_with_backdrops = []
    collections_without_backdrops = []
    
    for collection in test_collections:
        print(f"\n--- Тестируем {collection} ---")
        has_backdrops, backdrops = test_collection_backdrops_with_headers(collection)
        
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
    
    if not collections_with_backdrops:
        print(f"\n💡 Возможно, нужно использовать другой подход:")
        print(f"   - Проверить, нужны ли другие заголовки")
        print(f"   - Возможно, API требует авторизацию")
        print(f"   - Или нужно использовать другой endpoint")

if __name__ == "__main__":
    main()
