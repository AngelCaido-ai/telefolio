"""
Задача для автоматического обновления токенов Portals API
"""
import logging
import asyncio
from datetime import datetime, timedelta
from celery import current_app
import redis

from app.jobs.celery import celery_app
from app.providers.portals_token_manager import get_token_manager
from config import settings

logger = logging.getLogger(__name__)


@celery_app.task(name='update_portals_token')
def update_portals_token(force: bool = False):
    """Задача автоматического обновления токена Portals API"""
    
    # Проверяем, не запущена ли уже задача обновления токена
    redis_client = redis.from_url(settings.redis_url)
    lock_key = "portals_token_update_lock"
    lock_timeout = 1800  # 30 минут блокировки
    
    # Пытаемся получить блокировку
    if redis_client.set(lock_key, current_app.current_task.request.id, nx=True, ex=lock_timeout):
        logger.info("🔒 Получена блокировка для обновления токена")
    else:
        logger.warning("⚠️ Задача обновления токена уже выполняется. Пропускаем запуск.")
        return {"status": "skipped", "message": "Task already running (Redis lock)"}
    
    logger.info("🔄 Начинаем автоматическое обновление токена Portals API")
    
    try:
        # Получаем менеджер токенов
        token_manager = get_token_manager()
        
        # Проверяем текущий статус токена
        token_status = token_manager.get_token_status()
        logger.info(f"📊 Статус токена: {token_status}")
        
        # Проверяем, нужен ли новый токен
        if not force and token_status["is_valid"] and not token_status["expires_soon"]:
            logger.info("✅ Текущий токен валиден и не истекает скоро")
            
            # Планируем следующую проверку через 2 часа
            next_check = datetime.now() + timedelta(hours=2)
            logger.info(f"📅 Следующая проверка токена: {next_check}")
            
            # Планируем следующую задачу
            update_portals_token.apply_async(countdown=2*60*60)  # 2 часа
            
            return {
                "status": "success",
                "message": "Token is still valid",
                "next_check": next_check.isoformat(),
                "token_info": token_status["info"]
            }
        
        # Обновляем токен
        logger.info("🔄 Токен требует обновления, получаем новый...")
        
        # Запускаем асинхронное обновление токена
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            new_token = loop.run_until_complete(token_manager.refresh_token(force=force))
            
            # Получаем обновленный статус
            new_status = token_manager.get_token_status()
            
            logger.info("✅ Токен успешно обновлен")
            logger.info(f"📊 Новый статус: {new_status}")
            
            # Планируем следующую проверку через 20 часов (токен действует 23 часа)
            next_check = datetime.now() + timedelta(hours=20)
            logger.info(f"📅 Следующая проверка токена: {next_check}")
            
            # Планируем следующую задачу
            update_portals_token.apply_async(countdown=20*60*60)  # 20 часов
            
            return {
                "status": "success",
                "message": "Token refreshed successfully",
                "next_check": next_check.isoformat(),
                "token_info": new_status["info"]
            }
            
        finally:
            loop.close()
            
    except Exception as e:
        logger.error(f"❌ Критическая ошибка при обновлении токена: {e}")
        
        # Планируем повторную попытку через 1 час в случае ошибки
        retry_time = datetime.now() + timedelta(hours=1)
        logger.info(f"🔄 Повторная попытка обновления токена: {retry_time}")
        
        update_portals_token.apply_async(countdown=60*60)  # 1 час
        
        return {"status": "error", "message": str(e), "retry_at": retry_time.isoformat()}
    
    finally:
        # Освобождаем блокировку Redis
        try:
            redis_client.delete(lock_key)
            logger.info("🔓 Блокировка Redis освобождена")
        except Exception as e:
            logger.error(f"❌ Ошибка при освобождении блокировки Redis: {e}")


@celery_app.task(name='check_portals_token_health')
def check_portals_token_health():
    """Задача проверки здоровья токена Portals API"""
    
    logger.info("🏥 Проверка здоровья токена Portals API")
    
    try:
        # Получаем менеджер токенов
        token_manager = get_token_manager()
        
        # Проверяем статус токена
        token_status = token_manager.get_token_status()
        
        logger.info(f"📊 Статус токена: {token_status}")
        
        # Анализируем здоровье токена
        health_status = {
            "healthy": True,
            "warnings": [],
            "errors": [],
            "recommendations": []
        }
        
        if not token_status["has_token"]:
            health_status["healthy"] = False
            health_status["errors"].append("Токен отсутствует")
            health_status["recommendations"].append("Запустить обновление токена")
        
        elif not token_status["is_valid"]:
            health_status["healthy"] = False
            health_status["errors"].append("Токен невалиден")
            health_status["recommendations"].append("Принудительно обновить токен")
        
        elif token_status["expires_soon"]:
            health_status["healthy"] = False
            health_status["warnings"].append("Токен истекает скоро")
            health_status["recommendations"].append("Обновить токен в ближайшее время")
        
        # Проверяем время последнего использования
        if token_status["info"].get("last_used"):
            try:
                last_used = datetime.fromisoformat(token_status["info"]["last_used"])
                hours_since_last_use = (datetime.now() - last_used).total_seconds() / 3600
                
                if hours_since_last_use > 24:
                    health_status["warnings"].append(f"Токен не использовался {hours_since_last_use:.1f} часов")
                    health_status["recommendations"].append("Проверить активность системы")
                
            except Exception as e:
                logger.warning(f"Не удалось проверить время последнего использования: {e}")
        
        # Логируем результаты проверки
        if health_status["healthy"]:
            logger.info("✅ Токен Portals API здоров")
        else:
            logger.warning("⚠️ Проблемы с токеном Portals API:")
            for error in health_status["errors"]:
                logger.error(f"  ❌ {error}")
            for warning in health_status["warnings"]:
                logger.warning(f"  ⚠️ {warning}")
            for recommendation in health_status["recommendations"]:
                logger.info(f"  💡 Рекомендация: {recommendation}")
        
        # Планируем следующую проверку здоровья через 6 часов
        next_health_check = datetime.now() + timedelta(hours=6)
        logger.info(f"📅 Следующая проверка здоровья токена: {next_health_check}")
        
        check_portals_token_health.apply_async(countdown=6*60*60)  # 6 часов
        
        return {
            "status": "success",
            "health": health_status,
            "token_status": token_status,
            "next_health_check": next_health_check.isoformat()
        }
        
    except Exception as e:
        logger.error(f"❌ Ошибка при проверке здоровья токена: {e}")
        
        # Планируем повторную попытку через 2 часа в случае ошибки
        retry_time = datetime.now() + timedelta(hours=2)
        logger.info(f"🔄 Повторная попытка проверки здоровья токена: {retry_time}")
        
        check_portals_token_health.apply_async(countdown=2*60*60)  # 2 часа
        
        return {"status": "error", "message": str(e), "retry_at": retry_time.isoformat()}


@celery_app.task(name='force_refresh_portals_token')
def force_refresh_portals_token():
    """Принудительное обновление токена Portals API"""
    
    logger.info("🔄 Принудительное обновление токена Portals API")
    
    try:
        # Запускаем обновление токена с принудительным флагом
        result = update_portals_token(force=True)
        
        logger.info("✅ Принудительное обновление токена завершено")
        return result
        
    except Exception as e:
        logger.error(f"❌ Ошибка принудительного обновления токена: {e}")
        return {"status": "error", "message": str(e)}


def schedule_token_tasks():
    """Планирование задач по управлению токенами"""
    logger.info("📅 Планирование задач по управлению токенами Portals API")
    
    try:
        # Планируем первую проверку токена через 5 минут
        update_portals_token.apply_async(countdown=5*60)  # 5 минут
        
        # Планируем первую проверку здоровья через 10 минут
        check_portals_token_health.apply_async(countdown=10*60)  # 10 минут
        
        logger.info("✅ Задачи по управлению токенами запланированы")
        
    except Exception as e:
        logger.error(f"❌ Ошибка планирования задач по управлению токенами: {e}")


# Автоматическое планирование при импорте модуля
if __name__ != "__main__":
    # Планируем задачи только если модуль импортирован в Celery
    try:
        schedule_token_tasks()
    except Exception as e:
        logger.warning(f"Не удалось запланировать задачи по управлению токенами: {e}")
