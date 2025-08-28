"""
Пример использования Portals API сервиса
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


async def example_search_gifts():
    """Пример поиска подарков"""
    logger.info("=== Пример поиска подарков ===")
    
    # Получаем сессию базы данных
    db = next(get_db())
    
    try:
        # Создаем сервис
        portals_service = PortalsService(db)
        
        # Ищем самые дорогие подарки на черном фоне
        search_request = PortalsSearchRequest(
            filter_by_backdrops="Black",
            status="listed",
            sort_by="price desc",
            limit=10
        )
        
        result = await portals_service.search_nfts(search_request)
        
        logger.info(f"Найдено {len(result.results)} подарков из {result.total_count}")
        
        for nft in result.results:
            logger.info(f"- {nft.name}: {nft.price} {nft.currency}")
        
        return result
        
    finally:
        db.close()


async def example_sync_assets():
    """Пример синхронизации активов с базой данных"""
    logger.info("=== Пример синхронизации активов ===")
    
    # Получаем сессию базы данных
    db = next(get_db())
    
    try:
        # Создаем сервис
        portals_service = PortalsService(db)
        
        # Ищем подарки определенной коллекции
        search_request = PortalsSearchRequest(
            filter_by_collections="Stellar Rocket",
            status="listed",
            limit=20
        )
        
        # Синхронизируем с базой данных
        assets = await portals_service.search_and_sync_assets(search_request, sync_to_db=True)
        
        logger.info(f"Синхронизировано {len(assets)} активов")
        
        for asset in assets:
            logger.info(f"- {asset.name} (ID: {asset.id})")
        
        return assets
        
    finally:
        db.close()


async def example_get_collections():
    """Пример получения списка коллекций"""
    logger.info("=== Пример получения коллекций ===")
    
    # Получаем сессию базы данных
    db = next(get_db())
    
    try:
        # Создаем сервис
        portals_service = PortalsService(db)
        
        # Получаем коллекции
        collections = await portals_service.get_collections()
        
        logger.info(f"Найдено {len(collections)} коллекций")
        
        for collection in collections:
            logger.info(f"- {collection.name}: {collection.total_nfts} NFT")
            logger.info(f"  Модели: {', '.join(collection.models[:3])}...")
            logger.info(f"  Фоны: {', '.join(collection.backdrops[:3])}...")
        
        return collections
        
    finally:
        db.close()


async def example_get_market_stats():
    """Пример получения статистики рынка"""
    logger.info("=== Пример получения статистики рынка ===")
    
    # Получаем сессию базы данных
    db = next(get_db())
    
    try:
        # Создаем сервис
        portals_service = PortalsService(db)
        
        # Получаем статистику
        stats = await portals_service.get_market_stats()
        
        logger.info("Статистика рынка:")
        logger.info(f"- Всего на продаже: {stats.total_listed}")
        logger.info(f"- Всего не на продаже: {stats.total_unlisted}")
        logger.info(f"- Средняя цена: {stats.average_price} {stats.price_currency}")
        logger.info(f"- Минимальная цена: {stats.min_price} {stats.price_currency}")
        logger.info(f"- Максимальная цена: {stats.max_price} {stats.price_currency}")
        
        return stats
        
    finally:
        db.close()


async def example_cheap_gifts():
    """Пример поиска дешевых подарков"""
    logger.info("=== Пример поиска дешевых подарков ===")
    
    # Получаем сессию базы данных
    db = next(get_db())
    
    try:
        # Создаем сервис
        portals_service = PortalsService(db)
        
        # Ищем дешевые подарки
        search_request = PortalsSearchRequest(
            max_price=Decimal("50.0"),
            status="listed",
            sort_by="price asc",
            limit=10
        )
        
        result = await portals_service.search_nfts(search_request)
        
        logger.info(f"Найдено {len(result.results)} дешевых подарков")
        
        for nft in result.results:
            logger.info(f"- {nft.name}: {nft.price} {nft.currency}")
        
        return result
        
    finally:
        db.close()


async def main():
    """Главная функция с примерами"""
    logger.info("Запуск примеров использования Portals API")
    
    try:
        # Пример 1: Поиск подарков
        await example_search_gifts()
        
        # Пример 2: Получение коллекций
        await example_get_collections()
        
        # Пример 3: Статистика рынка
        await example_get_market_stats()
        
        # Пример 4: Дешевые подарки
        await example_cheap_gifts()
        
        # Пример 5: Синхронизация активов
        await example_sync_assets()
        
        logger.info("Все примеры выполнены успешно!")
        
    except Exception as e:
        logger.error(f"Ошибка выполнения примеров: {e}")


if __name__ == "__main__":
    asyncio.run(main())
