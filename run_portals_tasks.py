"""
Скрипт для запуска задач Portals API
"""
import asyncio
import logging
from app.jobs.celery import celery_app

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def run_update_prices():
    """Запустить обновление цен"""
    logger.info("Запуск задачи обновления цен из Portals API")
    
    # Запускаем задачу асинхронно
    result = celery_app.send_task('update_portals_prices')
    
    logger.info(f"Задача запущена с ID: {result.id}")
    logger.info("Ожидание завершения...")
    
    # Ждем результат
    result_value = result.get(timeout=300)  # 5 минут таймаут
    logger.info(f"Результат: {result_value}")
    
    return result_value


def run_sync_assets(collection_name=None, limit=100):
    """Запустить синхронизацию активов"""
    logger.info(f"Запуск синхронизации активов. Коллекция: {collection_name}, Лимит: {limit}")
    
    # Запускаем задачу
    result = celery_app.send_task('sync_portals_assets', args=[collection_name, limit])
    
    logger.info(f"Задача запущена с ID: {result.id}")
    logger.info("Ожидание завершения...")
    
    # Ждем результат
    result_value = result.get(timeout=300)  # 5 минут таймаут
    logger.info(f"Результат: {result_value}")
    
    return result_value


def check_task_status(task_id):
    """Проверить статус задачи"""
    result = celery_app.AsyncResult(task_id)
    
    logger.info(f"Статус задачи {task_id}: {result.status}")
    
    if result.ready():
        if result.successful():
            logger.info(f"Задача выполнена успешно: {result.result}")
        else:
            logger.error(f"Задача завершилась с ошибкой: {result.result}")
    else:
        logger.info("Задача еще выполняется")
    
    return result


def main():
    """Главная функция"""
    import sys
    
    if len(sys.argv) < 2:
        print("Использование:")
        print("  python run_portals_tasks.py update_prices")
        print("  python run_portals_tasks.py sync_assets [collection_name] [limit]")
        print("  python run_portals_tasks.py status <task_id>")
        return
    
    command = sys.argv[1]
    
    if command == "update_prices":
        run_update_prices()
    
    elif command == "sync_assets":
        collection_name = sys.argv[2] if len(sys.argv) > 2 else None
        limit = int(sys.argv[3]) if len(sys.argv) > 3 else 100
        run_sync_assets(collection_name, limit)
    
    elif command == "status":
        if len(sys.argv) < 3:
            print("Укажите ID задачи")
            return
        task_id = sys.argv[2]
        check_task_status(task_id)
    
    else:
        print(f"Неизвестная команда: {command}")


if __name__ == "__main__":
    main()
