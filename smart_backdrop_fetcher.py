#!/usr/bin/env python3
"""
Умный скрипт для получения фонов - обрабатывает даже 404 ответы
"""
import requests
from urllib.parse import quote
import json
import time

BASE_URL = "https://api.changes.tg"

def get_backdrops_smart(collection_name):
    """Умное получение фонов - пробуем разные подходы"""
    print(f"Получаем фоны для: {collection_name}")
    
    encoded_name = quote(collection_name)
    
    # Вариант 1: обычный запрос
    try:
        url = f"{BASE_URL}/backdrops/{encoded_name}?sorted"
        print(f"  Пробуем: {url}")
        
        response = requests.get(url)
        print(f"    Статус: {response.status_code}")
        print(f"    Content-Type: {response.headers.get('Content-Type', 'Unknown')}")
        print(f"    Content-Length: {response.headers.get('Content-Length', 'Unknown')}")
        
        # Даже если статус 404, проверяем, есть ли данные в теле
        if response.text and len(response.text.strip()) > 0:
            try:
                # Пытаемся распарсить как JSON
                backdrops = response.json()
                if isinstance(backdrops, list) and len(backdrops) > 0:
                    print(f"    ✅ Найдено {len(backdrops)} фонов (несмотря на статус {response.status_code})")
                    return True, backdrops
                else:
                    print(f"    ❌ Пустой массив фонов")
            except json.JSONDecodeError:
                print(f"    ❌ Не удалось распарсить JSON")
                print(f"    Начало ответа: {repr(response.text[:200])}")
        else:
            print(f"    ❌ Пустой ответ")
            
    except Exception as e:
        print(f"    ❌ Ошибка запроса: {e}")
    
    # Вариант 2: без ?sorted
    try:
        url = f"{BASE_URL}/backdrops/{encoded_name}"
        print(f"  Пробуем без ?sorted: {url}")
        
        response = requests.get(url)
        print(f"    Статус: {response.status_code}")
        print(f"    Content-Type: {response.headers.get('Content-Type', 'Unknown')}")
        
        if response.text and len(response.text.strip()) > 0:
            try:
                backdrops = response.json()
                if isinstance(backdrops, list) and len(backdrops) > 0:
                    print(f"    ✅ Найдено {len(backdrops)} фонов")
                    return True, backdrops
            except json.JSONDecodeError:
                print(f"    ❌ Не удалось распарсить JSON")
                
    except Exception as e:
        print(f"    ❌ Ошибка запроса: {e}")
    
    return False, []

def test_collections():
    """Тестируем несколько коллекций"""
    print("Тестируем умное получение фонов...")
    
    test_collections = [
        "Snoop Dogg",
        "Santa Hat",
        "Signet Ring",
        "Precious Peach",
    ]
    
    collections_with_backdrops = []
    
    for collection in test_collections:
        print(f"\n{'='*50}")
        has_backdrops, backdrops = get_backdrops_smart(collection)
        
        if has_backdrops:
            collections_with_backdrops.append((collection, len(backdrops)))
            # Сохраняем фоны в файл
            filename = f"data/{collection.replace(' ', '_')}_backdrops.json"
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(backdrops, f, indent=2, ensure_ascii=False)
                print(f"  💾 Фоны сохранены в {filename}")
            except Exception as e:
                print(f"  ❌ Ошибка сохранения: {e}")
        else:
            print(f"  ❌ Фоны не найдены")
        
        time.sleep(1)  # Небольшая задержка
    
    print(f"\n{'='*60}")
    print("ИТОГОВЫЕ РЕЗУЛЬТАТЫ")
    print(f"{'='*60}")
    
    if collections_with_backdrops:
        print(f"✅ Найдены коллекции с фонами:")
        for collection, count in collections_with_backdrops:
            print(f"  - {collection}: {count} фонов")
    else:
        print("❌ Коллекции с фонами не найдены")
        print("\n💡 Возможные причины:")
        print("1. API действительно не имеет фонов для этих коллекций")
        print("2. Нужна авторизация")
        print("3. Endpoint работает по-другому")

if __name__ == "__main__":
    test_collections()
