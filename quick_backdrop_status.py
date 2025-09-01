#!/usr/bin/env python3
"""
Быстрый просмотр статуса загрузки фонов
"""
import os
import glob

def quick_status():
    """Быстрый просмотр статуса"""
    print("🔍 Быстрая проверка статуса фонов...")
    
    if not os.path.exists('data'):
        print("❌ Папка 'data' не найдена!")
        return
    
    # Ищем файлы с моделями
    model_files = glob.glob('data/*_models.json')
    if not model_files:
        print("❌ Файлы с моделями не найдены!")
        return
    
    print(f"📁 Найдено {len(model_files)} коллекций")
    print(f"{'='*60}")
    
    total_models = 0
    total_backdrops = 0
    collections_with_backdrops = 0
    
    for model_file in model_files:
        filename = os.path.basename(model_file)
        collection_name = filename.replace('_models.json', '').replace('_', ' ')
        
        # Подсчитываем модели
        try:
            with open(model_file, 'r', encoding='utf-8') as f:
                import json
                models = json.load(f)
                models_count = len(models)
                total_models += models_count
        except:
            models_count = 0
        
        # Ищем фоны
        backdrop_file = None
        possible_names = [
            f"{collection_name} backdrops.json",
            f"{collection_name.replace(' ', '_')}_backdrops.json",
        ]
        
        for name in possible_names:
            filepath = f"data/{name}"
            if os.path.exists(filepath):
                backdrop_file = filepath
                break
        
        if backdrop_file:
            # Подсчитываем фоны
            try:
                with open(backdrop_file, 'r', encoding='utf-8') as f:
                    backdrops = json.load(f)
                    backdrops_count = len(backdrops)
                    total_backdrops += backdrops_count
            except:
                backdrops_count = 0
            
            status = "✅"
            collections_with_backdrops += 1
            print(f"{status} {collection_name}")
            print(f"    🎨 Модели: {models_count}, Фоны: {backdrops_count}")
            print(f"    📁 Файл: {os.path.basename(backdrop_file)}")
        else:
            status = "❌"
            print(f"{status} {collection_name}")
            print(f"    🎨 Модели: {models_count}")
            print(f"    🔗 Ссылка: https://api.changes.tg/backdrops/{collection_name}")
            print(f"    📁 Ожидаемый файл: '{collection_name} backdrops.json'")
        
        print()
    
    # Итоговая статистика
    print(f"{'='*60}")
    print("📊 ИТОГОВАЯ СТАТИСТИКА")
    print(f"{'='*60}")
    print(f"Всего коллекций: {len(model_files)}")
    print(f"С фонами: {collections_with_backdrops}")
    print(f"Без фонов: {len(model_files) - collections_with_backdrops}")
    print(f"Всего моделей: {total_models}")
    print(f"Всего фонов: {total_backdrops}")
    
    if collections_with_backdrops == len(model_files):
        print(f"\n🎉 Все фоны загружены! Можешь создавать комбинации:")
        print(f"python create_model_backdrop_combinations.py")
    else:
        print(f"\n⏳ Прогресс: {collections_with_backdrops}/{len(model_files)} ({collections_with_backdrops/len(model_files)*100:.1f}%)")
        print(f"Продолжай загружать фоны!")

if __name__ == "__main__":
    quick_status()
