#!/usr/bin/env python3
"""
Инициализация Telegram сессии для сервиса подарков
"""
import asyncio
import os
from telethon import TelegramClient
from telethon.errors import SessionPasswordNeededError

# Данные из .env файла
API_ID = 25742504
API_HASH = "4c1bd1d1bb626e40e0b4cf40c858849d"
PHONE = "+79621663482"
SESSION_FILE = "app/services/unique_gifts/sessions/gifts_userbot.session"

async def init_session():
    """Инициализация Telegram сессии"""
    print("🔑 Инициализация Telegram сессии...")
    
    # Создаем клиент
    client = TelegramClient(SESSION_FILE, API_ID, API_HASH)
    
    try:
        print("📞 Подключение к Telegram...")
        await client.start()
        
        # Проверяем, нужна ли авторизация
        if not await client.is_user_authorized():
            print(f"📱 Отправка кода на номер {PHONE}...")
            await client.send_code_request(PHONE)
            
            # Запрашиваем код
            code = input("💬 Введите код из SMS: ").strip()
            
            try:
                await client.sign_in(PHONE, code)
                print("✅ Авторизация успешна!")
            except SessionPasswordNeededError:
                # Нужен двухфакторный пароль
                password = input("🔒 Введите пароль двухфакторной аутентификации: ").strip()
                await client.sign_in(password=password)
                print("✅ Авторизация с паролем успешна!")
        else:
            print("✅ Уже авторизован!")
        
        # Получаем информацию о пользователе
        me = await client.get_me()
        print(f"👤 Авторизован как: {me.first_name} {me.last_name or ''} (@{me.username or 'без username'})")
        
        print(f"💾 Сессия сохранена в: {SESSION_FILE}")
        
    except Exception as e:
        print(f"❌ Ошибка инициализации: {e}")
        return False
    finally:
        await client.disconnect()
    
    return True

def main():
    """Главная функция"""
    print("🚀 Инициализация Telegram сессии для сервиса подарков")
    print("=" * 60)
    
    # Создаем директорию для сессии если нужно
    session_dir = os.path.dirname(SESSION_FILE)
    os.makedirs(session_dir, exist_ok=True)
    
    # Запускаем инициализацию
    success = asyncio.run(init_session())
    
    if success:
        print("\\n🎉 Сессия успешно инициализирована!")
        print("📝 Теперь можно перезапустить Docker сервисы:")
        print("   cd app/services/unique_gifts")
        print("   docker-compose restart gifts-data-service")
    else:
        print("\\n❌ Не удалось инициализировать сессию")

if __name__ == "__main__":
    main()
