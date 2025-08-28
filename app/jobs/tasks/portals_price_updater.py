"""
Задача для обновления цен из Portals API
"""
import logging
from typing import List
from sqlalchemy.orm import Session

from app.database.base import get_db
from app.database.models import Asset, AssetType, AssetDomain, PriceHistory, Currency
from app.providers.portals_service import PortalsService
from app.providers.portals_models import PortalsSearchRequest
from app.jobs.celery import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name='update_portals_prices')
def update_portals_prices():
    """Задача обновления цен из Portals API"""
    logger.info("Начинаем обновление цен из Portals API")
    
    try:
        # Получаем сессию базы данных
        db = next(get_db())
        
        # Получаем все активы типа GIFT из области OFFCHAIN_STARS
        assets = db.query(Asset).filter(
            Asset.type == AssetType.GIFT,
            Asset.domain == AssetDomain.OFFCHAIN_STARS,
            Asset.is_active == True
        ).all()
        
        if not assets:
            logger.info("Нет активов для обновления цен")
            return {"status": "success", "updated": 0}
        
        logger.info(f"Найдено {len(assets)} активов для обновления цен")
        
        # Создаем сервис Portals
        portals_service = PortalsService(db)
        
        updated_count = 0
        error_count = 0
        
        # Группируем активы по коллекциям для более эффективного поиска
        collections = {}
        for asset in assets:
            collection_name = asset.gift_name
            if collection_name not in collections:
                collections[collection_name] = []
            collections[collection_name].append(asset)
        
        # Обновляем цены для каждой коллекции
        for collection_name, collection_assets in collections.items():
            try:
                logger.info(f"Обновляем цены для коллекции: {collection_name}")
                
                # Создаем запрос для поиска NFT в коллекции
                search_request = PortalsSearchRequest(
                    filter_by_collections=collection_name,
                    limit=100  # Получаем до 100 подарков за раз
                )
                
                import asyncio
                search_response = asyncio.run(portals_service.search_nfts(search_request))
                
                # Создаем словарь для быстрого поиска по модели и фону
                nft_dict = {}
                for nft in search_response.nfts:
                    key = (nft.model_name, nft.backdrop_name)
                    nft_dict[key] = nft
                
                # Обновляем цены для активов в коллекции
                for asset in collection_assets:
                    try:
                        key = (asset.gift_model, asset.gift_background)
                        if key in nft_dict:
                            nft = nft_dict[key]
                            
                            # Проверяем, изменилась ли цена
                            if asset.current_price != nft.price:
                                # Создаем запись в истории цен
                                price_history = PriceHistory(
                                    asset_id=asset.id,
                                    price=nft.price,
                                    currency=Currency.STARS,
                                    source="portals_api"
                                )
                                db.add(price_history)
                                
                                # Обновляем текущую цену актива
                                asset.current_price = nft.price
                                asset.updated_at = db.func.now()
                                
                                updated_count += 1
                                logger.info(f"Обновлена цена для {asset.gift_name} {asset.gift_model} {asset.gift_background}: {nft.price} STARS")
                            else:
                                logger.debug(f"Цена для {asset.gift_name} {asset.gift_model} {asset.gift_background} не изменилась")
                        else:
                            logger.warning(f"Не найден NFT для актива: {asset.gift_name} {asset.gift_model} {asset.gift_background}")
                            
                    except Exception as e:
                        logger.error(f"Ошибка обновления цены для актива {asset.id}: {e}")
                        error_count += 1
                        continue
                
            except Exception as e:
                logger.error(f"Ошибка обновления цен для коллекции {collection_name}: {e}")
                error_count += 1
                continue
        
        # Сохраняем изменения в базе данных
        db.commit()
        
        result = {
            "status": "success",
            "updated": updated_count,
            "errors": error_count,
            "total_assets": len(assets)
        }
        
        logger.info(f"Обновление цен завершено. Обновлено: {updated_count}, Ошибок: {error_count}")
        return result
        
    except Exception as e:
        logger.error(f"Критическая ошибка при обновлении цен: {e}")
        if 'db' in locals():
            db.rollback()
        return {"status": "error", "message": str(e)}
    
    finally:
        if 'db' in locals():
            db.close()


@celery_app.task(name='sync_portals_assets')
def sync_portals_assets(collection_name: str = None, limit: int = 100):
    """Синхронизация активов с Portals API"""
    logger.info(f"Начинаем синхронизацию активов с Portals API. Коллекция: {collection_name}, Лимит: {limit}")
    
    try:
        # Получаем сессию базы данных
        db = next(get_db())
        
        # Создаем сервис Portals
        portals_service = PortalsService(db)
        
        # Создаем запрос для поиска NFT
        search_request = PortalsSearchRequest(
            filter_by_collections=collection_name,
            limit=limit
        )
        
        # Синхронизируем активы
        import asyncio
        assets = asyncio.run(portals_service.search_and_sync_assets(search_request, sync_to_db=True))
        
        logger.info(f"Синхронизация завершена. Синхронизировано: {len(assets)} активов")
        
        return {
            "status": "success",
            "synced": len(assets),
            "collection": collection_name
        }
        
    except Exception as e:
        logger.error(f"Ошибка синхронизации активов: {e}")
        if 'db' in locals():
            db.rollback()
        return {"status": "error", "message": str(e)}
    
    finally:
        if 'db' in locals():
            db.close()