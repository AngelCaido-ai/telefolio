#!/usr/bin/env python3
"""
Скрипт инициализации Telegram userbot сессии для Gifts Data Service

ВНИМАНИЕ: Запускайте этот скрипт только в безопасном окружении!
Сессия содержит чувствительные данные доступа к Telegram аккаунту.
"""

import asyncio
import os
import sys
from pathlib import Path
from telethon import TelegramClient
from telethon.errors import SessionPasswordNeededError
from dotenv import load_dotenv

# Добавляем путь к корню проекта
sys.path.append(str(Path(__file__).parent.parent.parent.parent))

# Загружаем переменные окружения
load_dotenv()


async def init_telegram_session():
    """Инициализация Telegram userbot сессии"""
    
    # Получаем конфигурацию
    api_id = os.getenv('TELEGRAM_API_ID')
    api_hash = os.getenv('TELEGRAM_API_HASH')
    phone = os.getenv('TELEGRAM_PHONE')
    session_file = os.getenv('TELEGRAM_SESSION_FILE', 'sessions/gifts_userbot.session')
    
    # Проверяем наличие обязательных параметров
    if not api_id or not api_hash:
        print("❌ Ошибка: TELEGRAM_API_ID и TELEGRAM_API_HASH должны быть установлены")
        print("   Получите эти данные на https://my.telegram.org")
        return False
    
    try:
        api_id = int(api_id)
    except ValueError:
        print("❌ Ошибка: TELEGRAM_API_ID должен быть числом")
        return False
    
    if not phone:
        phone = input("📱 Введите номер телефона (с кодом страны, например +1234567890): ")
    
    # Создаем директорию для сессий если не существует
    session_path = Path(session_file)
    session_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Обеспечиваем права записи для текущего пользователя
    try:
        os.chmod(session_path.parent, 0o755)
    except OSError:
        pass  # Игнорируем если не удается изменить права
    
    print(f"🚀 Инициализация Telegram userbot сессии...")
    print(f"📄 Файл сессии: {session_file}")
    print(f"📱 Номер телефона: {phone}")
    
    # Создаем клиент
    client = TelegramClient(
        session_file.replace('.session', ''),  # Telethon добавит .session автоматически
        api_id,
        api_hash,
        device_model="Gifts Data Service",
        system_version="1.0",
        app_version="1.0"
    )
    
    try:
        print("🔐 Подключение к Telegram...")
        await client.start(phone=phone)
        
        # Проверяем, нужен ли 2FA пароль
        if not await client.is_user_authorized():
            try:
                await client.send_code_request(phone)
                code = input("📨 Введите код подтверждения из Telegram: ")
                await client.sign_in(phone, code)
            except SessionPasswordNeededError:
                password = input("🔒 Введите пароль двухфакторной аутентификации: ")
                await client.sign_in(password=password)
        
        # Получаем информацию о пользователе
        me = await client.get_me()
        
        print(f"✅ Успешно авторизован как:")
        print(f"   👤 Имя: {me.first_name} {me.last_name or ''}")
        print(f"   📧 Username: @{me.username}")
        print(f"   🆔 ID: {me.id}")
        print(f"   📞 Телефон: {me.phone}")
        
        # Проверяем права доступа
        dialogs = await client.get_dialogs(limit=1)
        print(f"✅ Доступ к диалогам подтвержден ({len(dialogs)} диалогов доступно)")
        
        await client.disconnect()
        
        print(f"🎉 Сессия успешно создана и сохранена в {session_file}")
        print(f"🔒 Убедитесь, что файл сессии защищен и недоступен посторонним!")
        
        # Настройки безопасности для файла сессии
        try:
            os.chmod(session_file, 0o600)  # Только владелец может читать/писать
            print(f"🛡️  Установлены безопасные права доступа к файлу сессии")
        except OSError as e:
            print(f"⚠️  Не удалось установить права доступа: {e}")
        
        return True
        
    except Exception as e:
        print(f"❌ Ошибка при инициализации сессии: {e}")
        return False
    
    finally:
        if client.is_connected():
            await client.disconnect()


async def verify_session():
    """Проверка существующей сессии"""
    
    api_id = os.getenv('TELEGRAM_API_ID')
    api_hash = os.getenv('TELEGRAM_API_HASH')
    session_file = os.getenv('TELEGRAM_SESSION_FILE', 'sessions/gifts_userbot.session')
    
    if not os.path.exists(session_file):
        print(f"❌ Файл сессии {session_file} не найден")
        return False
    
    print(f"🔍 Проверка существующей сессии...")
    
    client = TelegramClient(
        session_file.replace('.session', ''),
        int(api_id),
        api_hash
    )
    
    try:
        await client.start()
        
        if await client.is_user_authorized():
            me = await client.get_me()
            print(f"✅ Сессия действительна для пользователя:")
            print(f"   👤 {me.first_name} {me.last_name or ''} (@{me.username})")
            print(f"   🆔 ID: {me.id}")
            return True
        else:
            print(f"❌ Сессия недействительна - требуется повторная авторизация")
            return False
    
    except Exception as e:
        print(f"❌ Ошибка при проверке сессии: {e}")
        return False
    
    finally:
        if client.is_connected():
            await client.disconnect()


def main():
    """Главная функция"""
    print("=" * 50)
    print("🎁 Инициализация Telegram Userbot для Gifts Service")
    print("=" * 50)
    
    # Проверяем наличие .env файла
    if not os.path.exists('.env'):
        print("⚠️  Файл .env не найден")
        print("   Скопируйте env.example в .env и заполните необходимые поля")
        return
    
    session_file = os.getenv('TELEGRAM_SESSION_FILE', 'sessions/gifts_userbot.session')
    
    # Проверяем существующую сессию
    if os.path.exists(session_file):
        print(f"📁 Найден существующий файл сессии: {session_file}")
        choice = input("🤔 Проверить существующую сессию (v) или создать новую (n)? [v/n]: ").lower()
        
        if choice == 'v' or choice == '':
            if asyncio.run(verify_session()):
                print("🎉 Существующая сессия работает корректно!")
                return
            else:
                print("💥 Существующая сессия не работает, создаем новую...")
    
    # Создаем новую сессию
    if asyncio.run(init_telegram_session()):
        print("\n🎉 Инициализация завершена успешно!")
        print("🚀 Теперь можно запускать Gifts Data Service:")
        print("   docker-compose up gifts-data-service")
    else:
        print("\n💥 Инициализация не удалась!")
        print("🔧 Проверьте настройки и попробуйте снова")


if __name__ == "__main__":
    main()
