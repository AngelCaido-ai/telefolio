#!/usr/bin/env python3
"""
Создание рабочей Telegram сессии для Docker сервиса
"""
import asyncio
import os
from telethon import TelegramClient

# Конфигурация из .env
API_ID = 25742504
API_HASH = "4c1bd1d1bb626e40e0b4cf40c858849d"
PHONE = "+79621663482"
SESSION_PATH = "app/services/unique_gifts/sessions/gifts_userbot"

async def create_session():
    """Создание и проверка сессии"""
    print("🔐 Создание Telegram сессии...")
    
    # Удаляем старые файлы сессии
    try:
        os.remove(f"{SESSION_PATH}.session")
        print("🗑️ Старая сессия удалена")
    except FileNotFoundError:
        pass
    
    # Создаем клиент
    client = TelegramClient(SESSION_PATH, API_ID, API_HASH)
    
    try:
        print(f"📱 Авторизация для номера {PHONE}...")
        await client.start(phone=PHONE)
        
        # Получаем информацию о пользователе
        me = await client.get_me()
        print(f"✅ Авторизован как: {me.first_name} {me.last_name or ''}")
        print(f"🆔 ID: {me.id}")
        print(f"📞 Телефон: {me.phone}")
        
        # Тестируем доступ к диалогам
        dialogs = await client.get_dialogs(limit=5)
        print(f"💬 Доступ к диалогам: {len(dialogs)} диалогов")
        
        await client.disconnect()
        
        # Проверяем что файл создался
        if os.path.exists(f"{SESSION_PATH}.session"):
            file_size = os.path.getsize(f"{SESSION_PATH}.session")
            print(f"💾 Сессия сохранена: {file_size} bytes")
            return True
        else:
            print("❌ Файл сессии не создался")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False

if __name__ == "__main__":
    success = asyncio.run(create_session())
    if success:
        print("\\n🎉 Сессия готова для Docker!")
        print("💡 Перезапустите Data Service: docker-compose restart gifts-data-service")
    else:
        print("\\n💥 Не удалось создать сессию")
