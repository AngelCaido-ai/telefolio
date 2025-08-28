#!/usr/bin/env python3
"""
Тест токена Portals API
"""
import requests
import os
from dotenv import load_dotenv

# Загружаем .env файл
load_dotenv()

# Получаем токен
token = os.getenv("PORTALS_AUTH_TOKEN")
if not token:
    print("❌ Токен не найден в .env файле")
    exit(1)

# Оставляем префикс "tma " если он есть
# if token.startswith("tma "):
#     token = token[4:]

print(f"🔑 Токен: {token[:50]}...")

# Тестируем запрос к Portals API
url = "https://portals-market.com/api/market/actions/"
headers = {'Authorization': token}
params = {
    'filter_by_collections': 'Berry Box',
    'limit': 20,
    'offset': 0,
    'action_types': 'buy'
}

print(f"🌐 URL: {url}")
print(f"📋 Параметры: {params}")
print(f"🔐 Заголовки: {headers}")

try:
    response = requests.get(url, params=params, headers=headers, timeout=30)
    print(f"📊 Статус: {response.status_code}")
    print(f"📄 Заголовки ответа: {dict(response.headers)}")
    
    if response.status_code == 200:
        print("✅ Успешно!")
        data = response.json()
        print(f"📦 Данные: {data}")
    else:
        print(f"❌ Ошибка: {response.status_code}")
        print(f"📄 Текст ответа: {response.text}")
        
except Exception as e:
    print(f"❌ Исключение: {e}")
