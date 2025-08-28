"""
Скрипт для мониторинга задач Portals API
"""
import logging
import time
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.database.base import get_db
from app.database.models import PriceHistory, Asset, AssetType, AssetDomain

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def check_recent_price_updates(hours=1):
    """Проверить обновления цен за последние N часов"""
    db = next(get_db())
    
    try:
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        # Подсчитываем новые записи цен
        count = db.query(PriceHistory).filter(
            PriceHistory.source == 'portals_api',
            PriceHistory.timestamp > cutoff_time
        ).count()
        
        # Получаем последние записи
        recent_prices = db.query(PriceHistory).filter(
            PriceHistory.source == 'portals_api',
            PriceHistory.timestamp > cutoff_time
        ).order_by(PriceHistory.timestamp.desc()).limit(5).all()
        
        logger.info(f"📊 Обновлений цен за последние {hours} часов: {count}")
        
        if recent_prices:
            logger.info("🔄 Последние обновления цен:")
            for price in recent_prices:
                asset = db.query(Asset).filter(Asset.id == price.asset_id).first()
                asset_name = f"{asset.gift_name} {asset.gift_model} {asset.gift_background}" if asset else "Unknown"
                logger.info(f"  - {asset_name}: {price.price} {price.currency} ({price.timestamp})")
        else:
            logger.warning("⚠️ Нет обновлений цен за указанный период")
        
        return count
        
    finally:
        db.close()


def check_synced_assets(hours=1):
    """Проверить синхронизированные активы за последние N часов"""
    db = next(get_db())
    
    try:
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        # Подсчитываем новые активы
        count = db.query(Asset).filter(
            Asset.type == AssetType.GIFT,
            Asset.domain == AssetDomain.OFFCHAIN_STARS,
            Asset.created_at > cutoff_time
        ).count()
        
        # Получаем последние активы
        recent_assets = db.query(Asset).filter(
            Asset.type == AssetType.GIFT,
            Asset.domain == AssetDomain.OFFCHAIN_STARS,
            Asset.created_at > cutoff_time
        ).order_by(Asset.created_at.desc()).limit(5).all()
        
        logger.info(f"📦 Новых активов за последние {hours} часов: {count}")
        
        if recent_assets:
            logger.info("🆕 Последние синхронизированные активы:")
            for asset in recent_assets:
                logger.info(f"  - {asset.name} (ID: {asset.id}, создан: {asset.created_at})")
        else:
            logger.warning("⚠️ Нет новых активов за указанный период")
        
        return count
        
    finally:
        db.close()


def check_task_health():
    """Проверить общее состояние задач"""
    logger.info("🔍 Проверка состояния задач Portals API")
    
    # Проверяем обновления цен
    price_updates = check_recent_price_updates(hours=2)
    
    # Проверяем синхронизацию активов
    new_assets = check_synced_assets(hours=2)
    
    # Общая оценка
    if price_updates > 0 or new_assets > 0:
        logger.info("✅ Задачи Portals API работают нормально")
    else:
        logger.warning("⚠️ Возможно, задачи Portals API не выполнялись или не обновили данные")
    
    return {
        'price_updates': price_updates,
        'new_assets': new_assets,
        'healthy': price_updates > 0 or new_assets > 0
    }


def monitor_continuously(interval_minutes=5):
    """Непрерывный мониторинг задач"""
    logger.info(f"🔄 Запуск непрерывного мониторинга (интервал: {interval_minutes} мин)")
    
    try:
        while True:
            logger.info(f"\n{'='*50}")
            logger.info(f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            logger.info(f"{'='*50}")
            
            health = check_task_health()
            
            # Ждем до следующей проверки
            time.sleep(interval_minutes * 60)
            
    except KeyboardInterrupt:
        logger.info("🛑 Мониторинг остановлен пользователем")


def main():
    """Главная функция"""
    import sys
    
    if len(sys.argv) < 2:
        print("Использование:")
        print("  python monitor_portals_tasks.py check [hours]")
        print("  python monitor_portals_tasks.py monitor [interval_minutes]")
        return
    
    command = sys.argv[1]
    
    if command == "check":
        hours = int(sys.argv[2]) if len(sys.argv) > 2 else 1
        check_task_health()
    
    elif command == "monitor":
        interval = int(sys.argv[2]) if len(sys.argv) > 2 else 5
        monitor_continuously(interval)
    
    else:
        print(f"Неизвестная команда: {command}")


if __name__ == "__main__":
    main()
