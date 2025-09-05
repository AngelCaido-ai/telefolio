"""
Задача для обновления цен из Portals API
"""
import logging
from typing import List
from sqlalchemy.orm import Session
from decimal import Decimal

from app.database.base import get_db
from app.database.models import Asset, AssetType, AssetDomain, PriceHistory, Currency
from app.providers.portals_service import PortalsService
from app.providers.portals_models import PortalsSearchRequest
from app.jobs.celery import celery_app
from app.jobs.tasks.rate_limit_utils import rate_limit_analyzer, rate_limit_predictor

logger = logging.getLogger(__name__)


@celery_app.task(name='update_portals_prices_legacy')
def update_portals_prices_legacy():
    """Задача обновления цен из Portals API"""
    
    # Проверяем, не запущена ли уже задача обновления цен
    from celery import current_app
    import redis
    from config import settings
    
    # Создаем блокировку в Redis
    redis_client = redis.from_url(settings.redis_url)
    lock_key = "portals_price_update_lock_legacy"
    lock_timeout = 3600  # 1 час блокировки
    
    # Пытаемся получить блокировку
    if redis_client.set(lock_key, current_app.current_task.request.id, nx=True, ex=lock_timeout):
        logger.info("Получена блокировка для обновления цен")
    else:
        logger.warning("Задача обновления цен уже выполняется. Пропускаем запуск.")
        return {"status": "skipped", "message": "Task already running (Redis lock)"}
    
    logger.info("Начинаем обновление цен из Portals API")
    
    try:
        # Получаем сессию базы данных
        db = next(get_db())
        
        # Получаем все активы типа GIFT из области OFFCHAIN_STARS, отсортированные по приоритету
        assets = db.query(Asset).filter(
            Asset.type == AssetType.GIFT,
            Asset.domain == AssetDomain.OFFCHAIN_STARS,
            Asset.is_active == True
        ).order_by(Asset.order.asc()).all()
        
        if not assets:
            logger.info("Нет активов для обновления цен")
            return {"status": "success", "updated": 0}
        
        logger.info(f"Найдено {len(assets)} активов для обновления цен")
        
        # Логируем информацию о приоритетах
        priority_stats = {}
        for asset in assets:
            priority = asset.order
            if priority not in priority_stats:
                priority_stats[priority] = 0
            priority_stats[priority] += 1
        
        logger.info(f"Распределение по приоритетам: {priority_stats}")
        
        # Создаем сервис Portals
        portals_service = PortalsService(db)
        
        updated_count = 0
        error_count = 0
        
        # Обновляем цены для каждого актива индивидуально с точными фильтрами
        import asyncio
        import time
        
        for i, asset in enumerate(assets):
            try:
                logger.info(f"Обновляем цену для актива (приоритет {asset.order}): {asset.gift_name} {asset.gift_model} {asset.gift_background}")
                
                # Создаем запрос по коллекции, модели и фону (как в giftfolio.py)
                search_request = PortalsSearchRequest(
                    filter_by_collections=asset.gift_name,
                    filter_by_models=asset.gift_model,
                    filter_by_backdrops=asset.gift_background,
                    limit=20,  # Стандартный лимит
                    action_types="buy"  # Получаем только buy действия
                )
                
                search_response = asyncio.run(portals_service.search_nfts(search_request))

                # Собираем все цены по точному совпадению модели и фона
                matching_prices = [
                    nft.price
                    for nft in search_response.nfts
                    if (
                        nft.model_name == asset.gift_model and
                        nft.backdrop_name == asset.gift_background and
                        nft.price and nft.price > 0
                    )
                ]

                if matching_prices:
                    # Считаем среднюю цену (Decimal), округляем до 8 знаков
                    avg_price = (sum(matching_prices) / Decimal(len(matching_prices))).quantize(Decimal("0.00000001"))
                    # Получаем последнюю цену из истории (за последние 5 минут)
                    from datetime import datetime, timedelta
                    five_minutes_ago = datetime.utcnow() - timedelta(minutes=5)
                    
                    last_price_record = db.query(PriceHistory).filter(
                        PriceHistory.asset_id == asset.id,
                        PriceHistory.currency == Currency.TON,
                        PriceHistory.timestamp >= five_minutes_ago
                    ).order_by(PriceHistory.timestamp.desc()).first()
                    
                    # Проверяем, изменилась ли цена (сравниваем с последней записью в TON за последние 5 минут)
                    if not last_price_record:
                        logger.info(f"Нет предыдущих записей для актива {asset.id} за последние 5 минут, создаем новую")
                    elif last_price_record.price != avg_price:
                        logger.info(f"Цена изменилась для актива {asset.id}: {last_price_record.price} -> {avg_price}")
                    else:
                        logger.debug(f"Цена для {asset.gift_name} {asset.gift_model} {asset.gift_background} не изменилась: {avg_price} TON (за последние 5 минут)")
                        continue
                    
                    if not last_price_record or last_price_record.price != avg_price:
                        # Создаем запись в истории цен
                        price_history = PriceHistory(
                            asset_id=asset.id,
                            price=avg_price,
                            currency=Currency.TON,
                            source="portals_api_avg"
                        )
                        db.add(price_history)
                        
                        # Обновляем только updated_at
                        from sqlalchemy import func
                        asset.updated_at = func.now()
                        
                        # Коммитим изменения сразу для каждого актива
                        try:
                            db.commit()
                            logger.info(f"✅ Сохранена средняя цена для {asset.gift_name} {asset.gift_model} {asset.gift_background}: {avg_price} TON")
                            updated_count += 1
                        except Exception as commit_error:
                            logger.error(f"❌ Ошибка сохранения цены для {asset.gift_name}: {commit_error}")
                            db.rollback()
                    else:
                        logger.debug(f"Цена для {asset.gift_name} {asset.gift_model} {asset.gift_background} не изменилась")
                else:
                    logger.warning(f"Не найден NFT для актива: {asset.gift_name} {asset.gift_model} {asset.gift_background}")
                    
            except Exception as e:
                error_message = str(e)
                logger.error(f"Ошибка обновления цены для актива {asset.id}: {error_message}")
                
                # Проверяем, является ли ошибка Rate Limiting (429)
                if "429" in error_message or "Too Many Requests" in error_message:
                    logger.warning("Получена ошибка Rate Limiting (429). Делаем паузу на 60 секунд...")
                    time.sleep(60)  # Пауза 1 минута
                    logger.info("Пауза завершена. Продолжаем обновление цен...")
                # Проверяем 401 Unauthorized / проблемы авторизации токена Portals
                elif (
                    "401" in error_message
                    or "Unauthorized" in error_message
                    or "AUTH_KEY_UNREGISTERED" in error_message
                    or "AUTH_KEY_INVALID" in error_message
                ):
                    logger.warning("⚠️ Обнаружена 401/Unauthorized ошибка Portals API. Инициируем обновление токена и перезапуск задачи.")
                    try:
                        from app.jobs.tasks.portals_token_updater import force_refresh_portals_token
                        # Запускаем синхронно, чтобы быстрее восстановиться
                        force_refresh_portals_token.delay()
                        logger.info("🔄 Задача принудительного обновления токена отправлена")
                    except Exception as send_err:
                        logger.error(f"Не удалось отправить задачу обновления токена: {send_err}")
                    try:
                        # Планируем повторный запуск апдейтера через 2 минуты
                        update_portals_prices_legacy.apply_async(countdown=120)
                        logger.info("🕒 Повторный запуск update_portals_prices_legacy запланирован через 120 сек")
                    except Exception as sched_err:
                        logger.error(f"Не удалось запланировать повторный запуск: {sched_err}")
                    # Прерываем дальнейшие запросы в текущем запуске
                    return {
                        "status": "retry_scheduled",
                        "message": "Token refresh initiated due to 401; retry scheduled in 120s",
                    }
                
                error_count += 1
                continue
            
            # Добавляем задержку между запросами для избежания rate limiting
            if i < len(assets) - 1:  # Не ждем после последнего актива
                time.sleep(2.0)  # 2 секунды задержка между запросами
        
        # Сохраняем изменения в базе данных
        db.commit()
        
        result = {
            "status": "success",
            "updated": updated_count,
            "errors": error_count,
            "total_assets": len(assets)
        }
        
        logger.info(f"Обновление цен завершено. Обновлено: {updated_count}, Ошибок: {error_count}")
        
        # Планируем следующий запуск через 4 часа
        logger.info("Планируем следующий запуск обновления цен через 4 часа...")
        update_portals_prices_legacy.apply_async(countdown=4*60*60)  # 4 часа = 4*60*60 секунд
        
        return result
        
    except Exception as e:
        logger.error(f"Критическая ошибка при обновлении цен: {e}")
        if 'db' in locals():
            db.rollback()
        
        # Планируем следующий запуск через 4 часа даже в случае ошибки
        logger.info("Планируем следующий запуск обновления цен через 4 часа (после ошибки)...")
        update_portals_prices_legacy.apply_async(countdown=4*60*60)  # 4 часа = 4*60*60 секунд
        
        return {"status": "error", "message": str(e)}
    
    finally:
        # Освобождаем блокировку Redis
        try:
            redis_client.delete(lock_key)
            logger.info("Блокировка Redis освобождена")
        except Exception as e:
            logger.error(f"Ошибка при освобождении блокировки Redis: {e}")
        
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