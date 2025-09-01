#!/usr/bin/env python3
"""
Скрипт для сравнения запросов моделей и фонов
"""
import requests
from urllib.parse import quote

BASE_URL = "https://api.changes.tg"

def test_endpoints(collection_name):
    """Тестируем оба endpoint для одной коллекции"""
    print(f"\n--- Тестируем {collection_name} ---")
    
    # Тестируем модели
    try:
        encoded_name = quote(collection_name)
        models_url = f"{BASE_URL}/models/{encoded_name}?sorted"
        print(f"Модели: {models_url}")
        
        response = requests.get(models_url)
        print(f"  Статус: {response.status_code}")
        print(f"  Content-Type: {response.headers.get('Content-Type', 'Unknown')}")
        
        if response.status_code == 200:
            models = response.json()
            print(f"  ✅ Найдено {len(models)} моделей")
        else:
            print(f"  ❌ Ошибка: {response.status_code}")
            
    except Exception as e:
        print(f"  ❌ Ошибка запроса моделей: {e}")
    
    # Тестируем фоны
    try:
        backdrops_url = f"{BASE_URL}/backdrops/{encoded_name}?sorted"
        print(f"Фоны: {backdrops_url}")
        
        response = requests.get(backdrops_url)
        print(f"  Статус: {response.status_code}")
        print(f"  Content-Type: {response.headers.get('Content-Type', 'Unknown')}")
        
        if response.status_code == 200:
            backdrops = response.json()
            print(f"  ✅ Найдено {len(backdrops)} фонов")
        else:
            print(f"  ❌ Ошибка: {response.status_code}")
            # Показываем тело ответа для 404
            if response.status_code == 404:
                try:
                    error_content = response.json()
                    print(f"     Ошибка: {error_content}")
                except:
                    print(f"     Текст ошибки: {response.text[:100]}")
            
    except Exception as e:
        print(f"  ❌ Ошибка запроса фонов: {e}")

def main():
    """Сравниваем endpoint'ы"""
    print("Сравниваем endpoint'ы для моделей и фонов...")
    
    test_collections = [
        "Snoop Dogg",
        "Santa Hat",
        "Signet Ring",
    ]
    
    for collection in test_collections:
        test_endpoints(collection)
    
    print(f"\n{'='*60}")
    print("АНАЛИЗ")
    print(f"{'='*60}")
    print("Если модели работают, а фоны нет - возможно:")
    print("1. Фоны доступны только для определенных коллекций")
    print("2. Нужна авторизация для фонов")
    print("3. Endpoint для фонов работает по-другому")
    print("4. В браузере используется другой механизм")

if __name__ == "__main__":
    main()
