#!/usr/bin/env python3
"""
Скрипт для скачивания всех коллекций и их моделей
"""
import requests
from urllib.parse import quote
import json
import os
import time

BASE_URL = "https://api.changes.tg"

def get_all_collections():
    """Получаем список всех коллекций"""
    try:
        print("Получаем список всех коллекций...")
        response = requests.get(f"{BASE_URL}/gifts")
        response.raise_for_status()
        collections = response.json()
        print(f"✅ Найдено {len(collections)} коллекций")
        return collections
    except Exception as e:
        print(f"❌ Ошибка при получении списка коллекций: {e}")
        return []

def get_collection_models(collection_name):
    """Получаем модели для конкретной коллекции"""
    try:
        encoded_name = quote(collection_name)
        url = f"{BASE_URL}/models/{encoded_name}?sorted"
        
        response = requests.get(url)
        response.raise_for_status()
        
        models = response.json()
        return models
    except Exception as e:
        print(f"  ❌ Ошибка при получении моделей для {collection_name}: {e}")
        return []

def save_collection_data(collection_name, models):
    """Сохраняем данные коллекции в файлы"""
    safe_name = collection_name.replace(' ', '_')
    
    # Сохраняем модели
    models_filename = f"data/{safe_name}_models.json"
    try:
        with open(models_filename, 'w', encoding='utf-8') as f:
            json.dump(models, f, indent=2, ensure_ascii=False)
        print(f"  💾 Модели сохранены: {models_filename}")
        return True
    except Exception as e:
        print(f"  ❌ Ошибка сохранения моделей: {e}")
        return False

def main():
    """Основная функция"""
    print("🚀 Начинаем скачивание всех коллекций и моделей...")
    
    # Создаем папку data если её нет
    if not os.path.exists('data'):
        os.makedirs('data')
        print("📁 Создана папка 'data'")
    
    # Получаем все коллекции
    collections = get_all_collections()
    if not collections:
        print("❌ Не удалось получить список коллекций")
        return
    
    # Показываем первые несколько коллекций
    print(f"\nПервые 10 коллекций:")
    for i, coll in enumerate(collections[:10], 1):
        print(f"  {i}. {coll}")
    if len(collections) > 10:
        print(f"  ... и еще {len(collections) - 10}")
    
    # Спрашиваем пользователя
    response = input(f"\nСкачать все {len(collections)} коллекций? (y/n): ").lower().strip()
    if response not in ['y', 'yes', 'да', 'д']:
        print("❌ Скачивание отменено")
        return
    
    # Скачиваем каждую коллекцию
    print(f"\n{'='*60}")
    print("СКАЧИВАНИЕ КОЛЛЕКЦИЙ")
    print(f"{'='*60}")
    
    successful_collections = 0
    total_models = 0
    
    for i, collection_name in enumerate(collections, 1):
        print(f"\n[{i}/{len(collections)}] Обрабатываем: {collection_name}")
        
        # Получаем модели
        models = get_collection_models(collection_name)
        
        if models:
            # Сохраняем данные
            if save_collection_data(collection_name, models):
                successful_collections += 1
                total_models += len(models)
                print(f"  ✅ {collection_name}: {len(models)} моделей")
            else:
                print(f"  ❌ {collection_name}: ошибка сохранения")
        else:
            print(f"  ❌ {collection_name}: модели не найдены")
        
        # Небольшая задержка
        time.sleep(0.5)
    
    # Итоговая статистика
    print(f"\n{'='*60}")
    print("ИТОГОВАЯ СТАТИСТИКА")
    print(f"{'='*60}")
    print(f"Всего коллекций: {len(collections)}")
    print(f"Успешно обработано: {successful_collections}")
    print(f"Всего моделей: {total_models}")
    print(f"\n✅ Скачивание завершено! Все файлы сохранены в папке 'data'")
    print(f"\n📝 Следующий шаг: скачай фоны вручную в формате:")
    print(f"   - {collections[0]} backdrops.json")
    print(f"   - {collections[1]} backdrops.json")
    print(f"   - и т.д.")
    print(f"\n🔧 После этого запусти скрипт для создания комбинаций")

if __name__ == "__main__":
    main()
