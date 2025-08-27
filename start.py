"""
Скрипт для запуска всех компонентов Telefolio
"""
import subprocess
import sys
import time
import os
from pathlib import Path

def check_requirements():
    """Проверка требований для запуска"""
    required_files = [
        '.env',
        'requirements.txt',
        'docker-compose.yml'
    ]
    
    missing_files = []
    for file in required_files:
        if not Path(file).exists():
            missing_files.append(file)
    
    if missing_files:
        print(f"❌ Отсутствуют файлы: {', '.join(missing_files)}")
        return False
    
    return True

def start_with_docker():
    """Запуск через Docker Compose"""
    print("🐳 Запуск Telefolio через Docker Compose...")
    
    try:
        # Останавливаем существующие контейнеры
        print("Остановка существующих контейнеров...")
        subprocess.run(["docker-compose", "down"], check=False)
        
        # Запускаем сервисы
        print("Запуск сервисов...")
        result = subprocess.run([
            "docker-compose", "up", "--build", "-d"
        ], check=True, capture_output=True, text=True)
        
        print("✅ Сервисы запущены!")
        print("\n📋 Запущенные сервисы:")
        print("- PostgreSQL: localhost:5432")
        print("- Redis: localhost:6379") 
        print("- FastAPI: http://localhost:8000")
        print("- API Docs: http://localhost:8000/docs")
        print("- Telegram Bot: работает в фоне")
        print("- Celery Worker: работает в фоне")
        print("- Celery Beat: работает в фоне")
        
        # Ждём немного и показываем логи
        print("\n⏳ Ожидание запуска сервисов...")
        time.sleep(10)
        
        print("\n📊 Статус контейнеров:")
        subprocess.run(["docker-compose", "ps"])
        
        print("\n📝 Для просмотра логов используйте:")
        print("  docker-compose logs -f [сервис]")
        print("  Доступные сервисы: postgres, redis, web, bot, worker, scheduler")
        
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка запуска Docker Compose: {e}")
        if e.stderr:
            print(f"Ошибка: {e.stderr}")
        return False
    except FileNotFoundError:
        print("❌ Docker Compose не найден. Установите Docker Desktop.")
        return False

def start_development():
    """Запуск в режиме разработки"""
    print("🔧 Запуск в режиме разработки...")
    print("Эта функция требует ручного запуска компонентов.")
    print("\n📋 Команды для запуска:")
    print("1. База данных: docker run -d -p 5432:5432 -e POSTGRES_DB=telefolio_db postgres:15")
    print("2. Redis: docker run -d -p 6379:6379 redis:7-alpine")
    print("3. API: uvicorn app.main:app --reload")
    print("4. Bot: python -m app.bot.main")
    print("5. Worker: celery -A app.jobs.celery worker --loglevel=info")
    print("6. Beat: celery -A app.jobs.celery beat --loglevel=info")

def initialize_database():
    """Инициализация базы данных"""
    print("🔄 Инициализация базы данных...")
    
    try:
        result = subprocess.run([
            sys.executable, "init_db.py"
        ], check=True, capture_output=True, text=True)
        
        print("✅ База данных инициализирована!")
        if result.stdout:
            print(result.stdout)
            
    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка инициализации базы данных: {e}")
        if e.stderr:
            print(f"Ошибка: {e.stderr}")
        return False
    
    return True

def main():
    """Главная функция"""
    print("🎁 Telefolio - Система учёта портфеля Telegram-подарков")
    print("=" * 60)
    
    if not check_requirements():
        print("\n❌ Проверьте требования и попробуйте снова.")
        sys.exit(1)
    
    print("\n📋 Выберите режим запуска:")
    print("1. Docker Compose (рекомендуется)")
    print("2. Режим разработки")
    print("3. Только инициализация БД")
    print("4. Выход")
    
    choice = input("\nВведите номер (1-4): ").strip()
    
    if choice == "1":
        if start_with_docker():
            print("\n🎉 Telefolio успешно запущен!")
            print("Откройте Telegram и найдите вашего бота для начала работы.")
            
            # Предлагаем инициализировать БД
            init_choice = input("\nИнициализировать БД примерными данными? (y/n): ").lower()
            if init_choice in ['y', 'yes', 'да', 'д']:
                time.sleep(5)  # Ждём полного запуска БД
                initialize_database()
        
    elif choice == "2":
        start_development()
        
    elif choice == "3":
        initialize_database()
        
    elif choice == "4":
        print("👋 До свидания!")
        
    else:
        print("❌ Неверный выбор")

if __name__ == "__main__":
    main()
