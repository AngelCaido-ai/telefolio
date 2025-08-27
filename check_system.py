#!/usr/bin/env python3
"""
Скрипт для проверки системы Telefolio
"""
import sys
import os
from pathlib import Path


def check_files():
    """Проверяет наличие всех необходимых файлов"""
    print("📁 Проверка файлов проекта...")
    
    required_files = [
        "config.py",
        "requirements.txt",
        "docker-compose.yml",
        "Dockerfile",
        "env.example",
        ".env",
        "README.md",
        "alembic.ini",
        "app/__init__.py",
        "app/main.py",
        "app/bot/main.py",
        "app/database/models.py",
        "app/api/endpoints/portfolio.py",
        "app/jobs/celery.py"
    ]
    
    missing_files = []
    for file_path in required_files:
        if not Path(file_path).exists():
            missing_files.append(file_path)
        else:
            print(f"✅ {file_path}")
    
    if missing_files:
        print(f"\n❌ Отсутствуют файлы: {', '.join(missing_files)}")
        return False
    
    print("✅ Все файлы на месте!")
    return True


def check_config():
    """Проверяет конфигурацию"""
    print("\n🔧 Проверка конфигурации...")
    
    try:
        from config import settings
        
        # Проверяем важные настройки
        issues = []
        
        if settings.bot_token == "your_telegram_bot_token_here":
            issues.append("BOT_TOKEN не настроен")
            
        if settings.api_secret_key == "your_secret_key_here_change_in_production":
            issues.append("API_SECRET_KEY не настроен")
        
        if issues:
            print(f"⚠️  Проблемы с настройками: {', '.join(issues)}")
            print("   Отредактируйте файл .env")
            return False
        else:
            print("✅ Конфигурация настроена корректно!")
            return True
            
    except Exception as e:
        print(f"❌ Ошибка при проверке конфигурации: {e}")
        return False


def check_docker():
    """Проверяет Docker Compose файл"""
    print("\n🐳 Проверка Docker Compose...")
    
    try:
        import yaml
        
        with open("docker-compose.yml", "r") as f:
            compose = yaml.safe_load(f)
        
        required_services = ["postgres", "redis", "web", "bot", "worker", "scheduler"]
        services = list(compose.get("services", {}).keys())
        
        missing_services = set(required_services) - set(services)
        
        if missing_services:
            print(f"❌ Отсутствуют сервисы: {', '.join(missing_services)}")
            return False
        
        print("✅ Docker Compose настроен корректно!")
        return True
        
    except Exception as e:
        print(f"❌ Ошибка при проверке Docker Compose: {e}")
        return False


def main():
    """Основная функция проверки"""
    print("🚀 Проверка системы Telefolio")
    print("=" * 50)
    
    checks = [
        check_files,
        check_config,
        check_docker
    ]
    
    results = []
    for check in checks:
        try:
            result = check()
            results.append(result)
        except Exception as e:
            print(f"❌ Ошибка при выполнении проверки: {e}")
            results.append(False)
    
    print("\n" + "=" * 50)
    print("📊 Результаты проверки:")
    
    if all(results):
        print("🎉 Все проверки пройдены успешно!")
        print("\n✅ Система готова к запуску!")
        print("\nСледующие шаги:")
        print("1. Настройте BOT_TOKEN в файле .env")
        print("2. Настройте API_SECRET_KEY в файле .env")
        print("3. Запустите: docker-compose up --build")
        return True
    else:
        print("❌ Некоторые проверки не пройдены")
        print("Исправьте ошибки и запустите проверку снова")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
