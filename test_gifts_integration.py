#!/usr/bin/env python3
"""
Простой тест интеграции бота с сервисом подарков
"""
import asyncio
import sys
import os

# Добавляем корневую директорию в PATH
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.bot.utils.gifts_api_client import GiftsAPIClient


async def test_gifts_service():
    """Тестирование сервиса подарков"""
    print("🧪 Тестирование интеграции с сервисом подарков...")
    
    # Создаем клиент
    client = GiftsAPIClient(base_url="http://localhost:8002")
    
    try:
        # 1. Проверяем здоровье сервиса
        print("\n1️⃣ Проверка здоровья сервиса...")
        health = await client.get_service_health()
        print(f"   Статус: {health.get('status', 'unknown')}")
        
        if health.get('status') != 'healthy':
            print("   ⚠️  Сервис не в здоровом состоянии")
            print(f"   Детали: {health}")
        
        # 2. Проверяем доступность
        print("\n2️⃣ Проверка доступности...")
        is_available = await client.is_service_available()
        print(f"   Доступен: {'✅ Да' if is_available else '❌ Нет'}")
        
        if not is_available:
            print("   🚫 Сервис недоступен, тестирование остановлено")
            return
        
        # 3. Тестируем получение подарков (тестовый пользователь)
        print("\n3️⃣ Тестирование API подарков...")
        test_user = "testuser"
        gifts_response = await client.get_user_gifts(
            user=test_user,
            limit=5
        )
        
        if gifts_response is None:
            print("   ❌ Не удалось получить подарки")
        else:
            print(f"   ✅ Получено подарков: {len(gifts_response.gifts)}")
            print(f"   📊 Общее количество: {gifts_response.total_count}")
            print(f"   ⚡ Из кэша: {'Да' if gifts_response.cache_hit else 'Нет'}")
            print(f"   ⚠️  Частичные данные: {'Да' if gifts_response.partial else 'Нет'}")
            
            # Показываем первые несколько подарков
            if gifts_response.gifts:
                print("\n   📋 Примеры подарков:")
                for i, gift in enumerate(gifts_response.gifts[:3], 1):
                    print(f"      {i}. {gift.title}")
                    if gift.collection_name:
                        print(f"         📦 {gift.collection_name}")
                    if gift.is_upgraded:
                        print(f"         💎 Апгрейжен")
                    if gift.pinned:
                        print(f"         📌 Закреплен")
        
        # 4. Тестируем фильтрацию по коллекции
        print("\n4️⃣ Тестирование фильтрации по коллекции...")
        gifts_response = await client.get_user_gifts(
            user=test_user,
            collection="Snoop Dogg",
            limit=3
        )
        
        if gifts_response is None:
            print("   ❌ Ошибка фильтрации")
        else:
            print(f"   ✅ Подарков из коллекции 'Snoop Dogg': {len(gifts_response.gifts)}")
        
        # 5. Тестируем форматирование
        print("\n5️⃣ Тестирование форматирования...")
        if gifts_response and gifts_response.gifts:
            formatted = client.format_gifts_list(gifts_response)
            print("   ✅ Форматирование работает")
            print("   📝 Пример форматированного списка:")
            print("   " + "\n   ".join(formatted.split('\n')[:10]))  # Первые 10 строк
        
        print("\n✅ Тестирование завершено успешно!")
        
    except Exception as e:
        print(f"\n❌ Ошибка тестирования: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        await client.close()


async def test_bot_keyboards():
    """Тестирование клавиатур бота"""
    print("\n🔧 Тестирование клавиатур бота...")
    
    try:
        from app.bot.keyboards import (
            get_main_menu, get_gifts_menu_keyboard, 
            get_gifts_filter_keyboard, get_gifts_actions_keyboard
        )
        
        # Проверяем основное меню
        main_menu = get_main_menu()
        print("   ✅ Основное меню создается")
        
        # Проверяем меню подарков
        gifts_menu = get_gifts_menu_keyboard()
        print("   ✅ Меню подарков создается")
        
        # Проверяем фильтры
        filters = get_gifts_filter_keyboard()
        print("   ✅ Фильтры подарков создаются")
        
        # Проверяем действия
        actions = get_gifts_actions_keyboard()
        print("   ✅ Действия с подарками создаются")
        
        print("   ✅ Все клавиатуры работают корректно")
        
    except Exception as e:
        print(f"   ❌ Ошибка клавиатур: {e}")


if __name__ == "__main__":
    print("🚀 Запуск тестов интеграции подарков...")
    
    async def run_tests():
        await test_gifts_service()
        await test_bot_keyboards()
    
    asyncio.run(run_tests())
