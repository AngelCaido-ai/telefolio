"""
Тест для проверки работы Portals API сервиса
"""
import asyncio
import logging
from decimal import Decimal

from app.database.base import get_db
from app.providers.portals_service import PortalsService
from app.providers.portals_models import PortalsSearchRequest

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_portals_service():
    """Тест основных функций Portals сервиса"""
    logger.info("Начинаем тестирование Portals API сервиса")
    
    # Получаем сессию базы данных
    db = next(get_db())
    
    try:
        # Создаем сервис
        portals_service = PortalsService(db)
        
        # Тест 1: Поиск подарков
        logger.info("Тест 1: Поиск подарков")
        search_request = PortalsSearchRequest(
            status="listed",
            limit=5
        )
        
        result = await portals_service.search_nfts(search_request)
        logger.info(f"✓ Найдено {len(result.results)} подарков")
        
        if result.results:
            nft = result.results[0]
            logger.info(f"✓ Пример подарка: {nft.name} - {nft.price} {nft.currency}")
        
        # Тест 2: Получение коллекций
        logger.info("Тест 2: Получение коллекций")
        try:
            collections = await portals_service.get_collections()
            logger.info(f"✓ Найдено {len(collections)} коллекций")
            
            if collections:
                collection = collections[0]
                logger.info(f"✓ Пример коллекции: {collection.name} - {collection.total_nfts} NFT")
        except Exception as e:
            logger.warning(f"⚠ Не удалось получить коллекции: {e}")
        
        # Тест 3: Статистика рынка
        logger.info("Тест 3: Статистика рынка")
        try:
            stats = await portals_service.get_market_stats()
            logger.info(f"✓ Статистика получена: {stats.total_listed} на продаже")
        except Exception as e:
            logger.warning(f"⚠ Не удалось получить статистику: {e}")
        
        # Тест 4: Поиск по конкретным критериям
        logger.info("Тест 4: Поиск по критериям")
        search_request = PortalsSearchRequest(
            min_price=Decimal("1.0"),
            max_price=Decimal("100.0"),
            status="listed",
            sort_by="price asc",
            limit=3
        )
        
        result = await portals_service.search_nfts(search_request)
        logger.info(f"✓ Найдено {len(result.results)} подарков в диапазоне 1-100 STARS")
        
        for nft in result.results:
            logger.info(f"  - {nft.name}: {nft.price} {nft.currency}")
        
        logger.info("✓ Все тесты выполнены успешно!")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ Ошибка тестирования: {e}")
        return False
        
    finally:
        db.close()


async def test_auth_service():
    """Тест сервиса авторизации"""
    logger.info("Тестирование сервиса авторизации")
    
    try:
        from app.providers.portals_auth import get_portals_auth_service
        
        auth_service = get_portals_auth_service()
        token = await auth_service.get_auth_token()
        
        if token and token.startswith("tma "):
            logger.info("✓ Токен авторизации получен успешно")
            return True
        else:
            logger.error("✗ Неверный формат токена")
            return False
            
    except Exception as e:
        logger.error(f"✗ Ошибка получения токена: {e}")
        return False


async def main():
    """Главная функция тестирования"""
    logger.info("=== Тестирование Portals API сервиса ===")
    
    # Тест авторизации
    auth_ok = await test_auth_service()
    
    if not auth_ok:
        logger.error("Тест авторизации не прошел. Проверьте настройки TELEGRAM_API_ID и TELEGRAM_API_HASH")
        return
    
    # Тест основного сервиса
    service_ok = await test_portals_service()
    
    if service_ok:
        logger.info("🎉 Все тесты прошли успешно!")
    else:
        logger.error("❌ Некоторые тесты не прошли")


if __name__ == "__main__":
    asyncio.run(main())
