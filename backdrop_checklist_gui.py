#!/usr/bin/env python3
"""
Графический туду-лист для отслеживания загрузки фонов
"""
import os
import json
import glob
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox
import webbrowser
import threading

class BackdropChecklistGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🎯 Туду-лист загрузки фонов")
        self.root.geometry("1000x700")
        self.root.configure(bg='#f0f0f0')
        
        # Инициализация данных
        self.data_file = "data/backdrop_upload_progress.json"
        self.progress = self.load_progress()
        
        # Создание интерфейса
        self.create_widgets()
        
        # Первоначальное сканирование
        self.refresh_data()
    
    def create_widgets(self):
        """Создаем элементы интерфейса"""
        # Заголовок
        header_frame = tk.Frame(self.root, bg='#2c3e50', height=60)
        header_frame.pack(fill='x', padx=10, pady=10)
        header_frame.pack_propagate(False)
        
        title_label = tk.Label(header_frame, text="📋 ТУДО-ЛИСТ ЗАГРУЗКИ ФОНОВ", 
                              font=('Arial', 16, 'bold'), fg='white', bg='#2c3e50')
        title_label.pack(pady=15)
        
        # Кнопки управления
        button_frame = tk.Frame(self.root, bg='#f0f0f0')
        button_frame.pack(fill='x', padx=10, pady=5)
        
        refresh_btn = tk.Button(button_frame, text="🔄 Обновить", command=self.refresh_data,
                               font=('Arial', 10), bg='#3498db', fg='white', 
                               relief='flat', padx=20, pady=5)
        refresh_btn.pack(side='left', padx=5)
        
        show_progress_btn = tk.Button(button_frame, text="📊 Показать прогресс", 
                                     command=self.show_progress_window,
                                     font=('Arial', 10), bg='#27ae60', fg='white',
                                     relief='flat', padx=20, pady=5)
        show_progress_btn.pack(side='left', padx=5)
        
        create_combinations_btn = tk.Button(button_frame, text="🚀 Создать комбинации",
                                           command=self.create_combinations,
                                           font=('Arial', 10), bg='#e74c3c', fg='white',
                                           relief='flat', padx=20, pady=5)
        create_combinations_btn.pack(side='left', padx=5)
        
        # Статистика
        stats_frame = tk.Frame(self.root, bg='white', relief='groove', bd=2)
        stats_frame.pack(fill='x', padx=10, pady=5)
        
        self.stats_label = tk.Label(stats_frame, text="Загрузка статистики...", 
                                   font=('Arial', 12), bg='white')
        self.stats_label.pack(pady=10)
        
        # Прогресс бар
        progress_frame = tk.Frame(self.root, bg='white')
        progress_frame.pack(fill='x', padx=10, pady=5)
        
        self.progress_bar = ttk.Progressbar(progress_frame, length=800, mode='determinate')
        self.progress_bar.pack(pady=5)
        
        self.progress_label = tk.Label(progress_frame, text="0%", font=('Arial', 10), bg='white')
        self.progress_label.pack()
        
        # Список коллекций
        list_frame = tk.Frame(self.root, bg='white', relief='groove', bd=2)
        list_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        # Создаем Treeview для списка коллекций
        columns = ('Collection', 'Status', 'Models', 'Backdrops', 'File')
        self.tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=20)
        
        # Настройка колонок
        self.tree.heading('Collection', text='Коллекция')
        self.tree.heading('Status', text='Статус')
        self.tree.heading('Models', text='Модели')
        self.tree.heading('Backdrops', text='Фоны')
        self.tree.heading('File', text='Файл')
        
        self.tree.column('Collection', width=200)
        self.tree.column('Status', width=100)
        self.tree.column('Models', width=80)
        self.tree.column('Backdrops', width=80)
        self.tree.column('File', width=200)
        
        # Скроллбары
        scrollbar_y = ttk.Scrollbar(list_frame, orient='vertical', command=self.tree.yview)
        scrollbar_x = ttk.Scrollbar(list_frame, orient='horizontal', command=self.tree.xview)
        self.tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
        
        # Размещение элементов
        self.tree.grid(row=0, column=0, sticky='nsew')
        scrollbar_y.grid(row=0, column=1, sticky='ns')
        scrollbar_x.grid(row=1, column=0, sticky='ew')
        
        list_frame.grid_rowconfigure(0, weight=1)
        list_frame.grid_columnconfigure(0, weight=1)
        
        # Привязываем двойной клик для открытия ссылки
        self.tree.bind('<Double-1>', self.on_double_click)
        
        # Обновляем статистику каждые 5 секунд
        self.root.after(5000, self.auto_refresh)
    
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
        if not os.path.exists('data'):
            return False
        
        model_files = glob.glob('data/*_models.json')
        if not model_files:
            return False
        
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
        for collection_name, info in self.progress["collections"].items():
            backdrop_file = self.find_backdrop_file(collection_name)
            
            if backdrop_file:
                info["status"] = "uploaded"
                info["backdrop_file"] = os.path.basename(backdrop_file)
                info["upload_date"] = datetime.fromtimestamp(
                    os.path.getmtime(backdrop_file)
                ).isoformat()
                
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
        
        pattern = f"data/*{collection_name.replace(' ', '*')}*backdrops*.json"
        files = glob.glob(pattern)
        if files:
            return files[0]
        
        return None
    
    def refresh_data(self):
        """Обновляем данные"""
        def refresh_thread():
            if self.scan_collections():
                self.check_backdrop_files()
                self.save_progress()
                self.update_ui()
            else:
                messagebox.showerror("Ошибка", "Не удалось обновить данные")
        
        threading.Thread(target=refresh_thread, daemon=True).start()
    
    def update_ui(self):
        """Обновляем интерфейс"""
        # Обновляем статистику
        total = self.progress["total_collections"]
        uploaded = self.progress["uploaded_backdrops"]
        percentage = (uploaded / total * 100) if total > 0 else 0
        
        self.stats_label.config(text=f"📊 Прогресс: {uploaded}/{total} коллекций ({percentage:.1f}%)")
        
        # Обновляем прогресс бар
        self.progress_bar['value'] = percentage
        self.progress_label.config(text=f"{percentage:.1f}%")
        
        # Обновляем список коллекций
        self.tree.delete(*self.tree.get_children())
        
        for collection_name, info in self.progress["collections"].items():
            status_icon = "✅" if info["status"] == "uploaded" else "❌"
            status_text = "Загружено" if info["status"] == "uploaded" else "Ожидает"
            
            self.tree.insert('', 'end', values=(
                collection_name,
                f"{status_icon} {status_text}",
                info["models_count"],
                info["backdrop_count"] if info["backdrop_count"] > 0 else "-",
                info["backdrop_file"] or "Не найден"
            ))
    
    def on_double_click(self, event):
        """Обработка двойного клика по коллекции"""
        selection = self.tree.selection()
        if selection:
            item = self.tree.item(selection[0])
            collection_name = item['values'][0]
            
            # Открываем ссылку в браузере
            url = f"https://api.changes.tg/backdrops/{collection_name}"
            webbrowser.open(url)
    
    def show_progress_window(self):
        """Показываем окно с детальным прогрессом"""
        progress_window = tk.Toplevel(self.root)
        progress_window.title("📊 Детальный прогресс")
        progress_window.geometry("800x600")
        
        text_widget = tk.Text(progress_window, wrap='word', font=('Consolas', 10))
        text_widget.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Формируем детальный отчет
        report = f"📋 ПРОГРЕСС ЗАГРУЗКИ ФОНОВ\n"
        report += f"{'='*60}\n"
        report += f"📅 Последнее обновление: {self.progress['last_updated']}\n"
        report += f"📊 Общий прогресс: {self.progress['uploaded_backdrops']}/{self.progress['total_collections']}\n"
        report += f"{'='*60}\n\n"
        
        # Загруженные
        uploaded = [(name, info) for name, info in self.progress["collections"].items() 
                   if info["status"] == "uploaded"]
        if uploaded:
            report += f"✅ ЗАГРУЖЕННЫЕ ФОНЫ ({len(uploaded)}):\n"
            for collection_name, info in uploaded:
                report += f"  🟢 {collection_name}\n"
                report += f"     📁 Файл: {info['backdrop_file']}\n"
                report += f"     📅 Дата: {info['upload_date']}\n"
                report += f"     🎨 Модели: {info['models_count']}, Фоны: {info['backdrop_count']}\n\n"
        
        # Ожидающие
        pending = [(name, info) for name, info in self.progress["collections"].items() 
                  if info["status"] == "pending"]
        if pending:
            report += f"⏳ ОЖИДАЮТ ЗАГРУЗКИ ({len(pending)}):\n"
            for collection_name, info in pending:
                report += f"  🔴 {collection_name}\n"
                report += f"     📁 Ожидаемый файл: '{collection_name} backdrops.json'\n"
                report += f"     🎨 Модели: {info['models_count']}\n"
                report += f"     🔗 Ссылка: https://api.changes.tg/backdrops/{collection_name}\n\n"
        
        text_widget.insert('1.0', report)
        text_widget.config(state='disabled')
    
    def create_combinations(self):
        """Создаем комбинации"""
        if self.progress["uploaded_backdrops"] == self.progress["total_collections"]:
            messagebox.showinfo("Успех", "🎉 Все фоны загружены! Можешь создавать комбинации.\n\nЗапусти: python create_model_backdrop_combinations.py")
        else:
            messagebox.showwarning("Внимание", f"⚠️ Не все фоны загружены!\n\nПрогресс: {self.progress['uploaded_backdrops']}/{self.progress['total_collections']}")
    
    def auto_refresh(self):
        """Автоматическое обновление"""
        self.refresh_data()
        self.root.after(5000, self.auto_refresh)
    
    def run(self):
        """Запускаем приложение"""
        self.root.mainloop()

def main():
    """Основная функция"""
    app = BackdropChecklistGUI()
    app.run()

if __name__ == "__main__":
    main()
