#!/usr/bin/env python3
"""
Скрипт для сохранения токена в файл
"""
import os
from dotenv import load_dotenv

# Загружаем .env файл
load_dotenv()

# Получаем токен
token = os.getenv("PORTALS_AUTH_TOKEN")
if not token:
    print("❌ Токен не найден в .env файле")
    exit(1)

print(f"🔑 Токен найден, длина: {len(token)}")

# Сохраняем токен в файл
with open('portals_token.txt', 'w', encoding='utf-8') as f:
    f.write(token)

print("✅ Токен сохранен в файл portals_token.txt")

# Проверяем, что файл создался
if os.path.exists('portals_token.txt'):
    with open('portals_token.txt', 'r', encoding='utf-8') as f:
        saved_token = f.read()
    if saved_token == token:
        print("✅ Токен корректно сохранен в файл")
    else:
        print("❌ Токен не сохранился корректно в файл")
else:
    print("❌ Файл не создался")
