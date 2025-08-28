#!/usr/bin/env python3
"""
Скрипт для первоначальной настройки авторизации Telegram
Запускается локально (не в Docker) для получения токена
"""
import asyncio
import os
from pyrogram import Client
from pyrogram.raw.functions.messages import RequestAppWebView
from pyrogram.raw.types import InputBotAppShortName, InputUser
from urllib.parse import unquote

# Загружаем .env файл
try:
    from dotenv import load_dotenv
    load_dotenv()
    print("✅ .env файл загружен")
except ImportError:
    print("⚠️  python-dotenv не установлен, используем системные переменные окружения")

# Настройки из .env файла
API_ID = int(os.getenv("TELEGRAM_API_ID", "0"))
API_HASH = os.getenv("TELEGRAM_API_HASH", "")

if not API_ID or not API_HASH:
    print("❌ Ошибка: Не установлены TELEGRAM_API_ID и TELEGRAM_API_HASH")
    print("Создайте .env файл с вашими API ключами:")
    print("TELEGRAM_API_ID=your_api_id")
    print("TELEGRAM_API_HASH=your_api_hash")
    exit(1)

async def get_portals_token():
    """Получить токен для Portals API"""
    print("🔐 Начинаем авторизацию в Telegram...")
    print("📱 Вам потребуется ввести номер телефона и код подтверждения")
    
    # Создаем клиент
    client = Client(
        'telefolio_auth', 
        api_id=API_ID, 
        api_hash=API_HASH,
        workdir='./'
    )
    
    try:
        async with client:
            print("✅ Успешно авторизованы в Telegram!")
            
            # Получаем информацию о боте Portals
            print("🔍 Получаем информацию о боте Portals...")
            bot_entity = await client.get_users('portals')
            # Для получения access_hash нужно использовать resolve_peer
            peer = await client.resolve_peer('portals')
            bot = InputUser(user_id=bot_entity.id, access_hash=peer.access_hash)
            
            # Создаем приложение для веб-вью
            bot_app = InputBotAppShortName(bot_id=bot, short_name='market')
            
            # Запрашиваем веб-вью
            print("🌐 Запрашиваем веб-вью от бота Portals...")
            web_view = await client.invoke(
                RequestAppWebView(
                    peer=peer,
                    app=bot_app,
                    platform="android",
                )
            )
            
            # Извлекаем токен из URL
            if 'tgWebAppData=' not in web_view.url:
                raise ValueError("Не удалось найти tgWebAppData в URL веб-вью")
            
            init_data = unquote(
                web_view.url.split('tgWebAppData=', 1)[1].split('&tgWebAppVersion', 1)[0]
            )
            
            token = f'tma {init_data}'
            
            print("🎉 Токен успешно получен!")
            print(f"🔑 Токен: {token}")
            print("\n📝 Сохраните этот токен в .env файл:")
            print(f"PORTALS_AUTH_TOKEN={token}")
            
            return token
            
    except Exception as e:
        print(f"❌ Ошибка при получении токена: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(get_portals_token())
