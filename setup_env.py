#!/usr/bin/env python3
"""
Скрипт для настройки файла .env из env.example
"""
import os
import shutil
from pathlib import Path


def setup_env():
    """Создает файл .env из env.example если он не существует"""
    env_example = Path("env.example")
    env_file = Path(".env")
    
    if not env_example.exists():
        print("❌ Файл env.example не найден!")
        return False
    
    if env_file.exists():
        print("⚠️  Файл .env уже существует!")
        response = input("Хотите перезаписать его? (y/N): ")
        if response.lower() != 'y':
            print("Отменено.")
            return False
    
    try:
        shutil.copy(env_example, env_file)
        print("✅ Файл .env создан из env.example")
        print("📝 Не забудьте отредактировать .env и указать реальные значения!")
        print("   Особенно важны:")
        print("   - BOT_TOKEN (токен вашего Telegram бота)")
        print("   - API_SECRET_KEY (секретный ключ для API)")
        return True
    except Exception as e:
        print(f"❌ Ошибка при создании .env: {e}")
        return False


if __name__ == "__main__":
    setup_env()
