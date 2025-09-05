"""
Задача для обновления цен из Portals API с мониторингом rate limiting
"""
import logging
from typing import List
from sqlalchemy.orm import Session
from decimal import Decimal
import time
from datetime import datetime, timedelta

from app.database.base import get_db
from app.database.models import Asset, AssetType, AssetDomain, PriceHistory, Currency
from app.providers.portals_service import PortalsService
from app.providers.portals_models import PortalsSearchRequest
from app.jobs.celery import celery_app
from app.jobs.tasks.rate_limit_utils import rate_limit_analyzer, rate_limit_predictor

logger = logging.getLogger(__name__)


class RateLimitMonitor:
    """Монитор для отслеживания rate limiting от Portals API"""
    
    def __init__(self):
        self.request_count = 0
        self.last_429_time = None
        self.recovery_time = None
        self.total_429_errors = 0
        self.requests_before_429 = []
        self.recovery_times = []
        self.current_session_start = None
        self.session_request_count = 0
        
    def start_session(self):
        """Начать новую сессию запросов"""
        self.current_session_start = time.time()
        self.session_request_count = 0
        logger.info("🔄 Начинаем новую сессию запросов к Portals API")
    
    def record_request(self):
        """Записать выполненный запрос"""
        self.request_count += 1
        self.session_request_count += 1
        
        # Логируем каждые 10 запросов
        if self.session_request_count % 10 == 0:
            logger.info(f"📊 Выполнено запросов в текущей сессии: {self.session_request_count}")
    
    def record_429_error(self):
        """Записать получение 429 ошибки"""
        current_time = time.time()
        self.last_429_time = current_time
        self.total_429_errors += 1
        
        # Записываем количество запросов до 429 ошибки
        requests_before = self.session_request_count
        self.requests_before_429.append(requests_before)
        
        # Вычисляем среднее количество запросов до 429
        avg_requests_before_429 = sum(self.requests_before_429) / len(self.requests_before_429)
        
        logger.warning(f"🚨 Получена 429 ошибка после {requests_before} запросов в сессии")
        logger.warning(f"📈 Статистика 429 ошибок: всего {self.total_429_errors}, среднее количество запросов до ошибки: {avg_requests_before_429:.1f}")
        
        # Добавляем данные в предиктор
        if self.recovery_times:
            rate_limit_predictor.add_data_point(requests_before, self.recovery_times[-1])
        
        # Сбрасываем счетчик сессии
        self.session_request_count = 0
    
    def wait_for_recovery(self, base_wait_time: int = 60):
        """Ожидание восстановления после 429 ошибки"""
        if not self.last_429_time:
            return
        
        current_time = time.time()
        time_since_429 = current_time - self.last_429_time
        
        # Адаптивное время ожидания на основе истории восстановления
        if self.recovery_times:
            avg_recovery_time = sum(self.recovery_times) / len(self.recovery_times)
            wait_time = max(base_wait_time, int(avg_recovery_time * 1.2))  # 20% запас
        else:
            wait_time = base_wait_time
        
        logger.info(f"⏳ Ожидаем восстановления после 429 ошибки. Время ожидания: {wait_time} секунд")
        logger.info(f"📊 Время с последней 429 ошибки: {time_since_429:.1f} секунд")
        
        time.sleep(wait_time)
        
        # Записываем время восстановления
        recovery_time = time.time() - self.last_429_time
        self.recovery_times.append(recovery_time)
        
        avg_recovery = sum(self.recovery_times) / len(self.recovery_times)
        logger.info(f"✅ Восстановление завершено. Время восстановления: {recovery_time:.1f} сек, среднее: {avg_recovery:.1f} сек")
        
        # Сбрасываем время последней 429 ошибки
        self.last_429_time = None
    
    def get_adaptive_delay(self, base_delay: float = 3.0) -> float:
        """Получить адаптивную задержку между запросами"""
        if not self.requests_before_429:
            return base_delay
        
        # Если получаем 429 ошибки, увеличиваем задержку
        avg_requests_before_429 = sum(self.requests_before_429) / len(self.requests_before_429)
        
        if avg_requests_before_429 < 20:
            # Меньше 20 запросов до 429 - увеличиваем задержку
            adaptive_delay = base_delay * 2.0
        elif avg_requests_before_429 < 50:
            # 20-50 запросов до 429 - умеренная задержка
            adaptive_delay = base_delay * 1.5
        else:
            # Больше 50 запросов - стандартная задержка
            adaptive_delay = base_delay
        
        return adaptive_delay
    
    def get_summary(self) -> dict:
        """Получить сводку по rate limiting"""
        return {
            "total_requests": self.request_count,
            "total_429_errors": self.total_429_errors,
            "avg_requests_before_429": sum(self.requests_before_429) / len(self.requests_before_429) if self.requests_before_429 else 0,
            "avg_recovery_time": sum(self.recovery_times) / len(self.recovery_times) if self.recovery_times else 0,
            "requests_before_429_history": self.requests_before_429,
            "recovery_times_history": self.recovery_times
        }


# Глобальный монитор rate limiting
rate_limit_monitor = RateLimitMonitor()


@celery_app.task(name='update_portals_prices')
def update_portals_prices():
    """Задача обновления цен из Portals API"""
    
    # Проверяем, не запущена ли уже задача обновления цен
    from celery import current_app
    import redis
    from config import settings
    
    # Создаем блокировку в Redis
    redis_client = redis.from_url(settings.redis_url)
    lock_key = "portals_price_update_lock"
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
        
        # Начинаем новую сессию мониторинга
        rate_limit_monitor.start_session()
        
        # Обновляем цены для каждого актива индивидуально с точными фильтрами
        import asyncio
        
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
                
                # Записываем запрос в монитор
                rate_limit_monitor.record_request()
                
                # Получаем предсказание для текущего состояния
                prediction = rate_limit_predictor.predict_next_429(rate_limit_monitor.session_request_count)
                if prediction["confidence"] != "low" and prediction["remaining_requests"] < 10:
                    logger.warning(f"⚠️  {prediction['message']} (уверенность: {prediction['confidence']})")
                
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
                    rate_limit_monitor.record_429_error()
                    rate_limit_monitor.wait_for_recovery()
                # Проверяем 401 Unauthorized / проблемы авторизации токена Portals
                elif (
                    "401" in error_message
                    or "Unauthorized" in error_message
                    or "AUTH_KEY_UNREGISTERED" in error_message
                    or "AUTH_KEY_INVALID" in error_message
                ):
                    logger.warning("⚠️ Обнаружена 401/Unauthorized ошибка Portals API. Инициируем обновление токена и перезапуск задачи.")
                    try:
                        # Запускаем фоновое принудительное обновление токена
                        celery_app.send_task('force_refresh_portals_token')
                        logger.info("🔄 Задача принудительного обновления токена отправлена")
                    except Exception as send_err:
                        logger.error(f"Не удалось отправить задачу обновления токена: {send_err}")
                    try:
                        # Планируем повторный запуск апдейтера через 2 минуты
                        update_portals_prices.apply_async(countdown=120)
                        logger.info("🕒 Повторный запуск update_portals_prices запланирован через 120 сек")
                    except Exception as sched_err:
                        logger.error(f"Не удалось запланировать повторный запуск: {sched_err}")
                    # Прерываем дальнейшие запросы в текущем запуске
                    return {
                        "status": "retry_scheduled",
                        "message": "Token refresh initiated due to 401; retry scheduled in 120s",
                    }
                else:
                    error_count += 1
                    continue
            
            # Добавляем адаптивную задержку между запросами
            if i < len(assets) - 1:  # Не ждем после последнего актива
                adaptive_delay = rate_limit_monitor.get_adaptive_delay()
                logger.debug(f"⏱️ Задержка между запросами: {adaptive_delay:.1f} секунд")
                time.sleep(adaptive_delay)
        
        # Сохраняем изменения в базе данных
        db.commit()
        
        # Получаем сводку по rate limiting
        rate_limit_summary = rate_limit_monitor.get_summary()
        
        # Анализируем производительность
        performance_analysis = rate_limit_analyzer.analyze_performance(rate_limit_summary)
        
        # Генерируем отчет
        report = rate_limit_analyzer.generate_report(rate_limit_summary, performance_analysis)
        logger.info(f"📊 Отчет по rate limiting:\n{report}")
        
        result = {
            "status": "success",
            "updated": updated_count,
            "errors": error_count,
            "total_assets": len(assets),
            "rate_limiting_stats": rate_limit_summary,
            "performance_analysis": performance_analysis
        }
        
        logger.info(f"Обновление цен завершено. Обновлено: {updated_count}, Ошибок: {error_count}")
        logger.info(f"📊 Статистика rate limiting: {rate_limit_summary}")
        
        # Планируем следующий запуск через 4 часа
        logger.info("Планируем следующий запуск обновления цен через 4 часа...")
        update_portals_prices.apply_async(countdown=4*60*60)  # 4 часа = 4*60*60 секунд
        
        return result
        
    except Exception as e:
        logger.error(f"Критическая ошибка при обновлении цен: {e}")
        if 'db' in locals():
            db.rollback()
        
        # Планируем следующий запуск через 4 часа даже в случае ошибки
        logger.info("Планируем следующий запуск обновления цен через 4 часа (после ошибки)...")
        update_portals_prices.apply_async(countdown=4*60*60)  # 4 часа = 4*60*60 секунд
        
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


@celery_app.task(name='get_rate_limiting_stats')
def get_rate_limiting_stats():
    """Задача для получения статистики по rate limiting"""
    summary = rate_limit_monitor.get_summary()
    logger.info(f"📊 Статистика rate limiting: {summary}")
    return summary


@celery_app.task(name='monitor_rate_limiting_realtime')
def monitor_rate_limiting_realtime():
    """Задача для мониторинга rate limiting в реальном времени"""
    logger.info("🔍 Запускаем мониторинг rate limiting в реальном времени")
    
    # Получаем текущую статистику
    current_stats = rate_limit_monitor.get_summary()
    
    # Анализируем текущее состояние
    if current_stats["total_429_errors"] > 0:
        avg_requests = current_stats["avg_requests_before_429"]
        avg_recovery = current_stats["avg_recovery_time"]
        
        logger.info(f"📊 Анализ rate limiting:")
        logger.info(f"   • Всего 429 ошибок: {current_stats['total_429_errors']}")
        logger.info(f"   • Среднее количество запросов до 429: {avg_requests:.1f}")
        logger.info(f"   • Среднее время восстановления: {avg_recovery:.1f} секунд")
        
        # Рекомендации по настройке
        if avg_requests < 20:
            logger.warning("⚠️  Рекомендация: Увеличить задержку между запросами до 4+ секунд")
        elif avg_requests < 50:
            logger.warning("⚠️  Рекомендация: Увеличить задержку между запросами до 3+ секунд")
        else:
            logger.info("✅ Текущие настройки задержек оптимальны")
            
        if avg_recovery > 120:
            logger.warning("⚠️  Рекомендация: Увеличить базовое время ожидания после 429 ошибки")
        else:
            logger.info("✅ Время восстановления в норме")
    else:
        logger.info("✅ 429 ошибок не обнаружено. Система работает стабильно.")
    
    return {
        "status": "success",
        "stats": current_stats,
        "timestamp": datetime.utcnow().isoformat()
    }


@celery_app.task(name='reset_rate_limiting_stats')
def reset_rate_limiting_stats():
    """Задача для сброса статистики rate limiting"""
    logger.info("🔄 Сбрасываем статистику rate limiting")
    
    # Сбрасываем все счетчики
    rate_limit_monitor.request_count = 0
    rate_limit_monitor.total_429_errors = 0
    rate_limit_monitor.requests_before_429.clear()
    rate_limit_monitor.recovery_times.clear()
    rate_limit_monitor.session_request_count = 0
    rate_limit_monitor.current_session_start = None
    rate_limit_monitor.last_429_time = None
    
    logger.info("✅ Статистика rate limiting сброшена")
    
    return {
        "status": "success",
        "message": "Rate limiting statistics reset",
        "timestamp": datetime.utcnow().isoformat()
    }


@celery_app.task(name='generate_rate_limiting_report')
def generate_rate_limiting_report():
    """Задача для генерации отчета по rate limiting"""
    logger.info("📊 Генерируем отчет по rate limiting")
    
    # Получаем статистику
    stats = rate_limit_monitor.get_summary()
    
    # Анализируем производительность
    analysis = rate_limit_analyzer.analyze_performance(stats)
    
    # Генерируем отчет
    report = rate_limit_analyzer.generate_report(stats, analysis)
    
    # Экспортируем в JSON
    export_filename = rate_limit_analyzer.export_stats_to_json(stats)
    
    logger.info(f"📊 Отчет по rate limiting:\n{report}")
    
    return {
        "status": "success",
        "report": report,
        "analysis": analysis,
        "export_file": export_filename,
        "timestamp": datetime.utcnow().isoformat()
    }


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
