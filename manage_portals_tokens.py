#!/usr/bin/env python3
"""
Скрипт для ручного управления токенами Portals API
"""
import asyncio
import logging
import sys
from datetime import datetime

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Добавляем путь к модулям приложения
sys.path.append('.')

from app.providers.portals_token_manager import get_token_manager


async def show_token_status():
    """Показать статус токена"""
    logger.info("📊 Проверка статуса токена Portals API")
    
    try:
        token_manager = get_token_manager()
        status = token_manager.get_token_status()
        
        print(f"\n{'='*60}")
        print("🔑 СТАТУС ТОКЕНА PORTALS API")
        print(f"{'='*60}")
        
        print(f"✅ Токен присутствует: {'Да' if status['has_token'] else 'Нет'}")
        if status['has_token']:
            print(f"📏 Длина токена: {status['token_length']} символов")
            print(f"🔒 Валидность: {'Да' if status['is_valid'] else 'Нет'}")
            print(f"⏰ Истекает скоро: {'Да' if status['expires_soon'] else 'Нет'}")
        
        if status['info']:
            print(f"\n📋 ДЕТАЛЬНАЯ ИНФОРМАЦИЯ:")
            info = status['info']
            
            if info.get('created_at'):
                created = datetime.fromisoformat(info['created_at'])
                print(f"  🆕 Создан: {created.strftime('%Y-%m-%d %H:%M:%S')}")
            
            if info.get('expires_at'):
                expires = datetime.fromisoformat(info['expires_at'])
                print(f"  ⏰ Истекает: {expires.strftime('%Y-%m-%d %H:%M:%S')}")
                
                # Показываем время до истечения
                now = datetime.now()
                if expires > now:
                    time_left = expires - now
                    hours = time_left.total_seconds() / 3600
                    print(f"  ⏳ Осталось: {hours:.1f} часов")
                else:
                    print(f"  ❌ Истек: {abs((expires - now).total_seconds() / 3600):.1f} часов назад")
            
            if info.get('last_used'):
                last_used = datetime.fromisoformat(info['last_used'])
                print(f"  🕐 Последнее использование: {last_used.strftime('%Y-%m-%d %H:%M:%S')}")
                
                # Показываем время с последнего использования
                now = datetime.now()
                hours_since = (now - last_used).total_seconds() / 3600
                print(f"  ⏱️ Не использовался: {hours_since:.1f} часов")
            
            if info.get('usage_count') is not None:
                print(f"  📊 Количество использований: {info['usage_count']}")
        
        print(f"{'='*60}")
        
        return status
        
    except Exception as e:
        logger.error(f"❌ Ошибка при проверке статуса токена: {e}")
        return None


async def refresh_token(force: bool = False):
    """Обновить токен"""
    action = "принудительно обновить" if force else "обновить"
    logger.info(f"🔄 Начинаем {action} токен Portals API")
    
    try:
        token_manager = get_token_manager()
        
        # Показываем текущий статус
        print("\n📊 ТЕКУЩИЙ СТАТУС:")
        current_status = token_manager.get_token_status()
        print(f"  Токен присутствует: {'Да' if current_status['has_token'] else 'Нет'}")
        print(f"  Валидность: {'Да' if current_status['is_valid'] else 'Нет'}")
        
        # Обновляем токен
        print(f"\n🔄 {action.title()} токен...")
        new_token = await token_manager.refresh_token(force=force)
        
        print("✅ Токен успешно обновлен!")
        
        # Показываем новый статус
        print("\n📊 НОВЫЙ СТАТУС:")
        new_status = token_manager.get_token_status()
        print(f"  Токен присутствует: {'Да' if new_status['has_token'] else 'Нет'}")
        print(f"  Валидность: {'Да' if new_status['is_valid'] else 'Нет'}")
        
        if new_status['info'].get('expires_at'):
            expires = datetime.fromisoformat(new_status['info']['expires_at'])
            print(f"  Истекает: {expires.strftime('%Y-%m-%d %H:%M:%S')}")
        
        return new_token
        
    except Exception as e:
        logger.error(f"❌ Ошибка при обновлении токена: {e}")
        return None


async def test_token():
    """Протестировать токен"""
    logger.info("🧪 Тестирование токена Portals API")
    
    try:
        token_manager = get_token_manager()
        token = token_manager.get_current_token()
        
        if not token:
            print("❌ Токен отсутствует")
            return False
        
        print(f"🔑 Токен найден, длина: {len(token)} символов")
        print(f"📝 Формат: {token[:20]}...")
        
        # Проверяем валидность
        is_valid = token_manager.is_token_valid(token)
        print(f"✅ Валидность: {'Да' if is_valid else 'Нет'}")
        
        if is_valid:
            print("🎉 Токен готов к использованию!")
            return True
        else:
            print("⚠️ Токен невалиден, требуется обновление")
            return False
        
    except Exception as e:
        logger.error(f"❌ Ошибка при тестировании токена: {e}")
        return False


async def cleanup_tokens():
    """Очистить токены"""
    logger.info("🧹 Очистка токенов Portals API")
    
    try:
        token_manager = get_token_manager()
        
        print("🗑️ Удаляем временные файлы токенов...")
        token_manager.cleanup()
        
        print("✅ Очистка завершена")
        
    except Exception as e:
        logger.error(f"❌ Ошибка при очистке токенов: {e}")


def show_help():
    """Показать справку"""
    print(f"\n{'='*60}")
    print("🔧 УПРАВЛЕНИЕ ТОКЕНАМИ PORTALS API")
    print(f"{'='*60}")
    print("Использование:")
    print("  python manage_portals_tokens.py [команда]")
    print("\nКоманды:")
    print("  status     - Показать статус токена")
    print("  refresh    - Обновить токен (если нужно)")
    print("  force      - Принудительно обновить токен")
    print("  test       - Протестировать токен")
    print("  cleanup    - Очистить временные файлы")
    print("  help       - Показать эту справку")
    print(f"\nПримеры:")
    print("  python manage_portals_tokens.py status")
    print("  python manage_portals_tokens.py refresh")
    print("  python manage_portals_tokens.py force")
    print(f"{'='*60}")


async def main():
    """Главная функция"""
    if len(sys.argv) < 2:
        show_help()
        return
    
    command = sys.argv[1].lower()
    
    try:
        if command == "status":
            await show_token_status()
        
        elif command == "refresh":
            await refresh_token(force=False)
        
        elif command == "force":
            await refresh_token(force=True)
        
        elif command == "test":
            await test_token()
        
        elif command == "cleanup":
            await cleanup_tokens()
        
        elif command == "help":
            show_help()
        
        else:
            print(f"❌ Неизвестная команда: {command}")
            show_help()
    
    except KeyboardInterrupt:
        print("\n🛑 Операция прервана пользователем")
    
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")
        print(f"❌ Произошла ошибка: {e}")
    
    finally:
        # Очищаем ресурсы
        try:
            token_manager = get_token_manager()
            await token_manager.close()
        except:
            pass


if __name__ == "__main__":
    asyncio.run(main())
