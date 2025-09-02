#!/usr/bin/env python3
"""
Генератор encryption ключа для сервиса подарков
"""
import base64
import os

# Генерируем 32 случайных байта
key_bytes = os.urandom(32)

# Кодируем в base64
key_base64 = base64.urlsafe_b64encode(key_bytes).decode()

print(f"Сгенерированный encryption ключ:")
print(key_base64)

# Также генерируем JWT секрет
jwt_secret = base64.urlsafe_b64encode(os.urandom(32)).decode()
print(f"\nСгенерированный JWT секрет:")
print(jwt_secret)
