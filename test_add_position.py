"""
Тестовый файл для проверки работы обработчика добавления позиции
"""
import asyncio
import sys
import os

# Добавляем текущую директорию в путь
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

async def test_import():
    """Тестируем импорт модулей"""
    try:
        print("🔍 Тестируем импорт модулей...")
        
        # Тестируем импорт основных модулей
        from app.bot.handlers.add_position import router
        print("✅ Роутер add_position импортирован успешно")
        
        from app.bot.states import AddPositionStates
        print("✅ Состояния AddPositionStates импортированы успешно")
        
        from app.database.models import User, Position, Asset, Currency
        print("✅ Модели базы данных импортированы успешно")
        
        from app.bot.keyboards import get_main_menu, get_confirmation_keyboard
        print("✅ Клавиатуры импортированы успешно")
        
        print("\n🎉 Все импорты прошли успешно!")
        return True
        
    except Exception as e:
        print(f"❌ Ошибка при импорте: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_router_handlers():
    """Тестируем обработчики роутера"""
    try:
        print("\n🔍 Тестируем обработчики роутера...")
        
        from app.bot.handlers.add_position import router
        
        # Проверяем, что роутер имеет обработчики
        handlers = router.message.handlers
        print(f"✅ Найдено {len(handlers)} обработчиков сообщений")
        
        # Проверяем callback обработчики
        callback_handlers = router.callback_query.handlers
        print(f"✅ Найдено {len(callback_handlers)} callback обработчиков")
        
        # Выводим информацию о обработчиках
        print("\n📋 Обработчики сообщений:")
        for handler in handlers:
            print(f"  - {handler.callback.__name__}")
        
        print("\n📋 Callback обработчики:")
        for handler in callback_handlers:
            print(f"  - {handler.callback.__name__}")
        
        return True
        
    except Exception as e:
        print(f"❌ Ошибка при тестировании роутера: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_states():
    """Тестируем состояния FSM"""
    try:
        print("\n🔍 Тестируем состояния FSM...")
        
        from app.bot.states import AddPositionStates
        
        # Проверяем состояния
        states = [
            AddPositionStates.waiting_for_asset,
            AddPositionStates.waiting_for_quantity,
            AddPositionStates.waiting_for_price,
            AddPositionStates.waiting_for_fee,
            AddPositionStates.confirmation
        ]
        
        print(f"✅ Найдено {len(states)} состояний:")
        for state in states:
            print(f"  - {state}")
        
        return True
        
    except Exception as e:
        print(f"❌ Ошибка при тестировании состояний: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Основная функция тестирования"""
    print("🚀 Запуск тестирования обработчика добавления позиции...\n")
    
    # Тестируем импорты
    if not await test_import():
        return
    
    # Тестируем роутер
    if not await test_router_handlers():
        return
    
    # Тестируем состояния
    if not await test_states():
        return
    
    print("\n🎉 Все тесты прошли успешно!")
    print("\n💡 Для запуска бота используйте:")
    print("   python app/bot/main.py")
    print("\n⚠️  Убедитесь, что:")
    print("   1. Создан файл .env с настройками")
    print("   2. Установлены все зависимости")
    print("   3. Запущены Redis и PostgreSQL")

if __name__ == "__main__":
    asyncio.run(main())
