"""
Конфигурация Celery
"""
from celery import Celery
from celery.schedules import crontab
import logging

from config import settings

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Создание экземпляра Celery
celery_app = Celery(
    "telefolio",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=[
        'app.jobs.tasks.price_updater',
        'app.jobs.tasks.alert_checker',
        'app.jobs.tasks.report_generator',
        'app.jobs.tasks.portals_price_updater',
        'app.jobs.tasks.portals_price_updater_v2',
        'app.jobs.tasks.portals_token_updater'
    ]
)

# Конфигурация Celery
celery_app.conf.update(
    # Настройки задач
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    
    # Настройки воркеров
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    
    # Настройки результатов
    result_expires=3600,  # 1 час
    
    # Настройки маршрутизации
    task_routes={
        'app.jobs.tasks.price_updater.*': {'queue': 'price_updates'},
        'app.jobs.tasks.alert_checker.*': {'queue': 'alerts'},
        'app.jobs.tasks.report_generator.*': {'queue': 'reports'},
        'app.jobs.tasks.portals_price_updater.*': {'queue': 'portals'},
        'app.jobs.tasks.portals_price_updater_v2.*': {'queue': 'portals'},
        'app.jobs.tasks.portals_token_updater.*': {'queue': 'portals'},
        # короткие имена задач
        'update_portals_prices': {'queue': 'portals'},
        'sync_portals_assets': {'queue': 'portals'},
        'update_portals_token': {'queue': 'portals'},
        'check_portals_token_health': {'queue': 'portals'},
        'force_refresh_portals_token': {'queue': 'portals'},
    },
    
    # Планировщик задач
    beat_schedule={
        # Обновление цен каждые 15 минут
        'update-prices': {
            'task': 'app.jobs.tasks.price_updater.update_all_prices',
            'schedule': crontab(minute='*/15'),
        },
        
        # Проверка алертов каждые 5 минут
        'check-alerts': {
            'task': 'app.jobs.tasks.alert_checker.check_all_alerts',
            'schedule': crontab(minute='*/5'),
        },
        
        # Обновление курсов валют каждый час
        'update-fx-rates': {
            'task': 'app.jobs.tasks.price_updater.update_fx_rates',
            'schedule': crontab(minute=0),
        },
        
        # Очистка старых логов экспорта раз в день
        'cleanup-export-logs': {
            'task': 'app.jobs.tasks.report_generator.cleanup_old_exports',
            'schedule': crontab(hour=2, minute=0),
        },
        
        # Обновление цен из Portals API - запускается автоматически после завершения предыдущей задачи
        # 'update-portals-prices': {
        #     'task': 'update_portals_prices',
        #     'schedule': crontab(minute='*/30'),
        # },
        
        # Синхронизация активов с Portals API каждый час
        'sync-portals-assets': {
            'task': 'sync_portals_assets',
            'schedule': crontab(minute=0),
        },
    },
)

# Регистрация задач
@celery_app.task(bind=True)
def debug_task(self):
    """Отладочная задача"""
    print(f'Request: {self.request!r}')

# Импортируем задачи для автоматической регистрации
from app.jobs.tasks import portals_price_updater  # legacy
from app.jobs.tasks import portals_price_updater_v2  # новая версия
from app.jobs.tasks import portals_token_updater  # задачи токена


if __name__ == '__main__':
    celery_app.start()
