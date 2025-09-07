#!/usr/bin/env python3
"""
Скрипт для демонстрации кнопки веб-приложения
"""
import asyncio
import aiohttp
from config import settings

async def show_web_app_button():
    """Показать информацию о кнопке веб-приложения"""
    
    if not settings.bot_token:
        print("❌ Токен бота не найден в настройках")
        return
    
    bot_token = settings.bot_token
    base_url = f"https://api.telegram.org/bot{bot_token}"
    
    async with aiohttp.ClientSession() as session:
        print("🤖 Информация о боте и кнопке веб-приложения")
        print("=" * 50)
        
        # Получаем информацию о боте
        async with session.get(f"{base_url}/getMe") as resp:
            if resp.status == 200:
                bot_info = await resp.json()
                bot_username = bot_info["result"]["username"]
                bot_name = bot_info["result"]["first_name"]
                print(f"✅ Бот: @{bot_username} ({bot_name})")
            else:
                print(f"❌ Ошибка получения информации о боте")
                return
        
        print(f"🌐 URL веб-приложения: http://localhost:3000")
        print()
        
        print("📱 ГДЕ НАЙТИ КНОПКУ ВЕБ-ПРИЛОЖЕНИЯ:")
        print("=" * 50)
        
        print("1️⃣ ГЛАВНОЕ МЕНЮ (ReplyKeyboard):")
        print("   - Откройте бота: @newbottest83838200_bot")
        print("   - Нажмите /start")
        print("   - В главном меню будет БОЛЬШАЯ кнопка:")
        print("   ┌─────────────────────────────────────┐")
        print("   │  🚀 Открыть веб-приложение         │")
        print("   └─────────────────────────────────────┘")
        print("   - Эта кнопка занимает всю ширину")
        print("   - Находится в самом верху меню")
        print()
        
        print("2️⃣ МЕНЮ ПОРТФЕЛЯ (InlineKeyboard):")
        print("   - Нажмите кнопку '📊 Портфель' в главном меню")
        print("   - В появившемся меню будет кнопка:")
        print("   ┌─────────────────────────────────────┐")
        print("   │  🚀 Открыть веб-приложение         │")
        print("   └─────────────────────────────────────┘")
        print("   - Находится в верхней части меню")
        print()
        
        print("3️⃣ МЕНЮ АЛЕРТОВ (InlineKeyboard):")
        print("   - Нажмите кнопку '🔔 Алерты' в главном меню")
        print("   - В появившемся меню будет кнопка:")
        print("   ┌─────────────────────────────────────┐")
        print("   │  🚀 Открыть веб-приложение         │")
        print("   └─────────────────────────────────────┘")
        print("   - Находится в верхней части меню")
        print()
        
        print("🔍 ЕСЛИ КНОПКА НЕ ВИДНА:")
        print("=" * 50)
        print("1. Убедитесь, что бот запущен:")
        print("   docker-compose ps bot")
        print()
        print("2. Перезапустите бота:")
        print("   docker-compose restart bot")
        print()
        print("3. Очистите кэш Telegram:")
        print("   - Закройте и откройте Telegram")
        print("   - Или перезапустите приложение")
        print()
        print("4. Проверьте, что веб-приложение доступно:")
        print("   http://localhost:3000")
        print()
        
        print("🧪 ТЕСТИРОВАНИЕ:")
        print("=" * 50)
        print("1. Откройте бота: @newbottest83838200_bot")
        print("2. Нажмите /start")
        print("3. Найдите большую кнопку '🚀 Открыть веб-приложение'")
        print("4. Нажмите на неё")
        print("5. Должно открыться веб-приложение с портфелем")

if __name__ == "__main__":
    print("🚀 Демонстрация кнопки веб-приложения...")
    asyncio.run(show_web_app_button())
    print("\n🎉 Готово!")
