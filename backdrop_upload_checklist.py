#!/usr/bin/env python3
"""
Интерактивный туду-лист для отслеживания загрузки фонов
"""
import os
import json
import glob
from datetime import datetime

class BackdropChecklist:
    def __init__(self):
        self.data_file = "data/backdrop_upload_progress.json"
        self.progress = self.load_progress()
    
    def load_progress(self):
        """Загружаем прогресс из файла"""
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                pass
        return {
            "last_updated": datetime.now().isoformat(),
            "collections": {},
            "total_collections": 0,
            "uploaded_backdrops": 0
        }
    
    def save_progress(self):
        """Сохраняем прогресс в файл"""
        self.progress["last_updated"] = datetime.now().isoformat()
        os.makedirs(os.path.dirname(self.data_file), exist_ok=True)
        with open(self.data_file, 'w', encoding='utf-8') as f:
            json.dump(self.progress, f, indent=2, ensure_ascii=False)
    
    def scan_collections(self):
        """Сканируем папку data и находим все коллекции"""
        print("🔍 Сканируем папку data для поиска коллекций...")
        
        if not os.path.exists('data'):
            print("❌ Папка 'data' не найдена!")
            return False
        
        # Ищем файлы с моделями
        model_files = glob.glob('data/*_models.json')
        if not model_files:
            print("❌ Файлы с моделями не найдены! Сначала запусти скрипт скачивания.")
            return False
        
        print(f"✅ Найдено {len(model_files)} коллекций")
        
        # Обрабатываем каждую коллекцию
        for model_file in model_files:
            filename = os.path.basename(model_file)
            collection_name = filename.replace('_models.json', '').replace('_', ' ')
            
            if collection_name not in self.progress["collections"]:
                self.progress["collections"][collection_name] = {
                    "status": "pending",
                    "backdrop_file": None,
                    "upload_date": None,
                    "models_count": 0,
                    "backdrop_count": 0
                }
            
            # Подсчитываем количество моделей
            try:
                with open(model_file, 'r', encoding='utf-8') as f:
                    models = json.load(f)
                    self.progress["collections"][collection_name]["models_count"] = len(models)
            except:
                pass
        
        self.progress["total_collections"] = len(self.progress["collections"])
        return True
    
    def check_backdrop_files(self):
        """Проверяем, какие фоны уже загружены"""
        print("🔍 Проверяем загруженные фоны...")
        
        for collection_name, info in self.progress["collections"].items():
            # Ищем файл с фонами
            backdrop_file = self.find_backdrop_file(collection_name)
            
            if backdrop_file:
                info["status"] = "uploaded"
                info["backdrop_file"] = os.path.basename(backdrop_file)
                info["upload_date"] = datetime.fromtimestamp(
                    os.path.getmtime(backdrop_file)
                ).isoformat()
                
                # Подсчитываем количество фонов
                try:
                    with open(backdrop_file, 'r', encoding='utf-8') as f:
                        backdrops = json.load(f)
                        info["backdrop_count"] = len(backdrops)
                except:
                    pass
            else:
                info["status"] = "pending"
                info["backdrop_file"] = None
                info["upload_date"] = None
                info["backdrop_count"] = 0
        
        # Подсчитываем общую статистику
        self.progress["uploaded_backdrops"] = sum(
            1 for info in self.progress["collections"].values() 
            if info["status"] == "uploaded"
        )
    
    def find_backdrop_file(self, collection_name):
        """Ищем файл с фонами для коллекции"""
        possible_names = [
            f"{collection_name} backdrops.json",
            f"{collection_name.replace(' ', '_')}_backdrops.json",
            f"{collection_name.replace(' ', '')}backdrops.json",
        ]
        
        for name in possible_names:
            filepath = f"data/{name}"
            if os.path.exists(filepath):
                return filepath
        
        # Если не нашли, ищем по паттерну
        pattern = f"data/*{collection_name.replace(' ', '*')}*backdrops*.json"
        files = glob.glob(pattern)
        if files:
            return files[0]
        
        return None
    
    def show_progress(self):
        """Показываем текущий прогресс"""
        print(f"\n{'='*80}")
        print("📋 ПРОГРЕСС ЗАГРУЗКИ ФОНОВ")
        print(f"{'='*80}")
        print(f"📅 Последнее обновление: {self.progress['last_updated']}")
        print(f"📊 Общий прогресс: {self.progress['uploaded_backdrops']}/{self.progress['total_collections']} ({self.progress['uploaded_backdrops']/self.progress['total_collections']*100:.1f}%)")
        print(f"{'='*80}")
        
        # Группируем по статусу
        uploaded = []
        pending = []
        
        for collection_name, info in self.progress["collections"].items():
            if info["status"] == "uploaded":
                uploaded.append((collection_name, info))
            else:
                pending.append((collection_name, info))
        
        # Показываем загруженные
        if uploaded:
            print(f"\n✅ ЗАГРУЖЕННЫЕ ФОНЫ ({len(uploaded)}):")
            for collection_name, info in uploaded:
                print(f"  🟢 {collection_name}")
                print(f"     📁 Файл: {info['backdrop_file']}")
                print(f"     📅 Дата: {info['upload_date']}")
                print(f"     🎨 Модели: {info['models_count']}, Фоны: {info['backdrop_count']}")
                print()
        
        # Показываем ожидающие
        if pending:
            print(f"\n⏳ ОЖИДАЮТ ЗАГРУЗКИ ({len(pending)}):")
            for collection_name, info in pending:
                print(f"  🔴 {collection_name}")
                print(f"     📁 Ожидаемый файл: '{collection_name} backdrops.json'")
                print(f"     🎨 Модели: {info['models_count']}")
                print(f"     🔗 Ссылка: https://api.changes.tg/backdrops/{collection_name}")
                print()
        
        # Показываем инструкции
        if pending:
            print(f"\n📝 ИНСТРУКЦИИ ПО ЗАГРУЗКЕ:")
            print(f"1. Перейди по ссылке для каждой коллекции")
            print(f"2. Файл скачается как 'backdrops.json'")
            print(f"3. Переименуй его в '{pending[0][0]} backdrops.json'")
            print(f"4. Помести в папку 'data/'")
            print(f"5. Запусти этот скрипт снова для обновления прогресса")
    
    def refresh(self):
        """Обновляем прогресс"""
        print("🔄 Обновляем прогресс...")
        
        if self.scan_collections():
            self.check_backdrop_files()
            self.save_progress()
            print("✅ Прогресс обновлен!")
        else:
            print("❌ Не удалось обновить прогресс")
    
    def run(self):
        """Запускаем туду-лист"""
        print("🎯 ТУДО-ЛИСТ ЗАГРУЗКИ ФОНОВ")
        print("="*50)
        
        while True:
            print(f"\n{'='*50}")
            print("📋 МЕНЮ:")
            print("1. 🔄 Обновить прогресс")
            print("2. 📊 Показать прогресс")
            print("3. 🚀 Создать комбинации (если все загружено)")
            print("4. ❌ Выход")
            print(f"{'='*50}")
            
            choice = input("Выбери действие (1-4): ").strip()
            
            if choice == "1":
                self.refresh()
                self.show_progress()
            elif choice == "2":
                self.show_progress()
            elif choice == "3":
                if self.progress["uploaded_backdrops"] == self.progress["total_collections"]:
                    print("🎉 Все фоны загружены! Можешь создавать комбинации.")
                    print("Запусти: python create_model_backdrop_combinations.py")
                else:
                    print(f"⚠️  Не все фоны загружены! Прогресс: {self.progress['uploaded_backdrops']}/{self.progress['total_collections']}")
            elif choice == "4":
                print("👋 До свидания!")
                break
            else:
                print("❌ Неверный выбор. Попробуй снова.")

def main():
    """Основная функция"""
    checklist = BackdropChecklist()
    
    # Первоначальное сканирование
    if checklist.scan_collections():
        checklist.check_backdrop_files()
        checklist.save_progress()
        checklist.show_progress()
        checklist.run()
    else:
        print("❌ Не удалось инициализировать туду-лист")

if __name__ == "__main__":
    main()
