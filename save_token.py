#!/usr/bin/env python3
"""
Скрипт для сохранения токена в .env файл
"""
import os
from dotenv import load_dotenv, set_key

# Загружаем .env файл
load_dotenv()

# Получаем токен из переменной окружения (если он был установлен)
token = os.getenv("PORTALS_AUTH_TOKEN")

if not token:
    print("❌ Токен не найден в переменных окружения")
    print("Запустите setup_telegram_auth.py и скопируйте токен вручную")
    exit(1)

print(f"🔑 Токен найден, длина: {len(token)}")
print(f"📄 Первые 100 символов: {token[:100]}")
print(f"📄 Последние 100 символов: {token[-100:]}")

# Сохраняем токен в .env файл
try:
    set_key('.env', 'PORTALS_AUTH_TOKEN', token)
    print("✅ Токен успешно сохранен в .env файл")
except Exception as e:
    print(f"❌ Ошибка сохранения токена: {e}")

# Проверяем, что токен сохранился
load_dotenv(override=True)
saved_token = os.getenv("PORTALS_AUTH_TOKEN")
if saved_token == token:
    print("✅ Токен корректно сохранен и загружен")
else:
    print("❌ Токен не сохранился корректно")
    print(f"Ожидаемая длина: {len(token)}")
    print(f"Сохраненная длина: {len(saved_token) if saved_token else 0}")
