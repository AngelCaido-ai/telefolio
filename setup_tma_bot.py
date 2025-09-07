#!/usr/bin/env python3
"""
Скрипт для настройки Telegram бота для TMA
"""
import asyncio
import aiohttp
import json
from config import settings

async def setup_bot():
    """Настройка бота для TMA"""
    
    if not settings.bot_token:
        print("❌ Токен бота не найден в настройках")
        return
    
    bot_token = settings.bot_token
    base_url = f"https://api.telegram.org/bot{bot_token}"
    
    async with aiohttp.ClientSession() as session:
        # 1. Установка команд бота
        commands = [
            {"command": "start", "description": "Запустить бота"},
            {"command": "portfolio", "description": "Просмотр портфеля"},
            {"command": "alerts", "description": "Управление уведомлениями"},
            {"command": "settings", "description": "Настройки"},
            {"command": "help", "description": "Помощь"}
        ]
        
        print("🔧 Настройка команд бота...")
        async with session.post(f"{base_url}/setMyCommands", json={"commands": commands}) as resp:
            if resp.status == 200:
                print("✅ Команды бота настроены")
            else:
                print(f"❌ Ошибка настройки команд: {await resp.text()}")
        
        # 2. Установка кнопки меню
        menu_button = {
            "type": "web_app",
            "text": "Portfolio",
            "web_app": {
                "url": "http://localhost:3000"  # Замените на ваш домен
            }
        }
        
        print("🔧 Настройка кнопки меню...")
        async with session.post(f"{base_url}/setChatMenuButton", json=menu_button) as resp:
            if resp.status == 200:
                print("✅ Кнопка меню настроена")
            else:
                print(f"❌ Ошибка настройки кнопки меню: {await resp.text()}")
        
        # 3. Установка описания бота
        description = """
🎁 Telefolio - Управление портфелем Telegram NFT подарков

Основные функции:
• 📊 Просмотр портфеля
• 📈 Отслеживание прибыли
• 🔔 Уведомления о ценах
• 📱 Удобный веб-интерфейс

Используйте кнопку меню для доступа к веб-приложению.
        """.strip()
        
        print("🔧 Настройка описания бота...")
        async with session.post(f"{base_url}/setMyDescription", json={"description": description}) as resp:
            if resp.status == 200:
                print("✅ Описание бота настроено")
            else:
                print(f"❌ Ошибка настройки описания: {await resp.text()}")
        
        # 4. Установка короткого описания
        short_description = "Управление портфелем Telegram NFT подарков"
        
        print("🔧 Настройка короткого описания...")
        async with session.post(f"{base_url}/setMyShortDescription", json={"short_description": short_description}) as resp:
            if resp.status == 200:
                print("✅ Короткое описание настроено")
            else:
                print(f"❌ Ошибка настройки короткого описания: {await resp.text()}")
        
        # 5. Получение информации о боте
        print("🔧 Получение информации о боте...")
        async with session.get(f"{base_url}/getMe") as resp:
            if resp.status == 200:
                bot_info = await resp.json()
                bot_username = bot_info["result"]["username"]
                print(f"✅ Бот настроен: @{bot_username}")
                print(f"🌐 WebApp URL: http://localhost:3000")
                print(f"📱 Откройте бота в Telegram и нажмите кнопку меню")
            else:
                print(f"❌ Ошибка получения информации о боте: {await resp.text()}")

if __name__ == "__main__":
    print("🚀 Настройка Telegram бота для TMA...")
    asyncio.run(setup_bot())
    print("🎉 Настройка завершена!")
