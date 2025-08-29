"""
Задачи проверки алертов
"""
from celery import current_app
from sqlalchemy.orm import Session
from sqlalchemy import desc
from datetime import datetime, timedelta
from decimal import Decimal
import logging
import asyncio

from app.database.base import SessionLocal
from app.database.models import Alert, PriceHistory, User
from app.core.portfolio import PortfolioCalculator
from app.core.currency_converter import CurrencyConverter
from app.bot.notifications import NotificationSender

logger = logging.getLogger(__name__)


@current_app.task(bind=True, max_retries=3)
def check_all_alerts(self):
    """Проверить все активные алерты"""
    db: Session = SessionLocal()
    
    try:
        # Получаем все активные алерты
        alerts = db.query(Alert).filter(
            Alert.is_active == True
        ).all()
        
        triggered_count = 0
        notification_sender = NotificationSender()
        
        for alert in alerts:
            try:
                if asyncio.run(check_alert_condition(alert, db)):
                    # Алерт сработал
                    asyncio.run(send_alert_notification(alert, notification_sender, db))
                    triggered_count += 1
                    
                    # Проверяем, нужно ли удалить алерт после срабатывания
                    if alert.auto_delete_after_trigger:
                        db.delete(alert)
                        db.commit()
                        logger.info(f"Алерт {alert.id} автоматически удален после срабатывания")
                    
            except Exception as e:
                logger.error(f"Ошибка проверки алерта {alert.id}: {e}")
                continue
        
        logger.info(f"Проверено алертов: {len(alerts)}, сработало: {triggered_count}")
        
        return {
            'checked_count': len(alerts),
            'triggered_count': triggered_count
        }
        
    except Exception as e:
        logger.error(f"Ошибка при проверке алертов: {e}")
        
        # Повторная попытка
        if self.request.retries < self.max_retries:
            raise self.retry(countdown=60 * (self.request.retries + 1))
        
        raise e
        
    finally:
        db.close()


async def check_alert_condition(alert: Alert, db: Session) -> bool:
    """Проверить условие конкретного алерта"""
    # Проверяем cooldown период
    if alert.last_triggered_at:
        cooldown_period = timedelta(seconds=3600)  # 1 час
        if datetime.now() - alert.last_triggered_at < cooldown_period:
            return False
    
    # Получаем текущую цену актива
    converter = CurrencyConverter(db)
    calculator = PortfolioCalculator(db)
    
    current_price = await calculator.get_current_price(alert.asset, alert.currency)
    
    if current_price is None:
        logger.warning(f"Не удалось получить цену для актива {alert.asset.name}")
        return False
    
    # Проверяем условие в зависимости от типа алерта
    if alert.rule_type.value == "PRICE_GT":
        return current_price > alert.threshold
    
    elif alert.rule_type.value == "PRICE_LT":
        return current_price < alert.threshold
    
    elif alert.rule_type.value == "PRICE_GT_PCT":
        # Цена выше на X% от базовой цены
        if not alert.base_price:
            return False
        
        # Конвертируем базовую цену в нужную валюту
        base_price_in_target_currency = alert.base_price
        if alert.base_currency != alert.currency:
            base_price_in_target_currency = await converter.convert_currency(
                alert.base_price, alert.base_currency, alert.currency
            )
        
        target_price = base_price_in_target_currency * (1 + alert.threshold / 100)
        return current_price > target_price
    
    elif alert.rule_type.value == "PRICE_LT_PCT":
        # Цена ниже на X% от базовой цены
        if not alert.base_price:
            return False
        
        # Конвертируем базовую цену в нужную валюту
        base_price_in_target_currency = alert.base_price
        if alert.base_currency != alert.currency:
            base_price_in_target_currency = await converter.convert_currency(
                alert.base_price, alert.base_currency, alert.currency
            )
        
        target_price = base_price_in_target_currency * (1 - alert.threshold / 100)
        return current_price < target_price
    
    elif alert.rule_type.value == "CHANGE_PCT_24H":
        # Получаем цену 24 часа назад
        yesterday = datetime.now() - timedelta(hours=24)
        old_price_record = db.query(PriceHistory).filter(
            PriceHistory.asset_id == alert.asset_id,
            PriceHistory.timestamp >= yesterday,
            PriceHistory.currency == alert.currency
        ).order_by(PriceHistory.timestamp).first()
        
        if not old_price_record:
            return False
        
        # Рассчитываем изменение в процентах
        price_change_pct = ((current_price - old_price_record.price) / old_price_record.price) * 100
        
        return abs(price_change_pct) >= alert.threshold
    
    return False


async def send_alert_notification(alert: Alert, sender: NotificationSender, db: Session):
    """Отправить уведомление о срабатывании алерта"""
    try:
        user = db.query(User).filter(User.id == alert.user_id).first()
        if not user or not user.notifications_enabled:
            return
        
        # Получаем текущую цену для сообщения
        converter = CurrencyConverter(db)
        calculator = PortfolioCalculator(db)
        current_price = await calculator.get_current_price(alert.asset, alert.currency)
        
        # Формируем сообщение
        message = format_alert_message(alert, current_price)
        
        # Добавляем информацию об автоматическом удалении
        if alert.auto_delete_after_trigger:
            message += "\n\n🗑️ <b>Алерт автоматически удален</b>"
        
        # Отправляем уведомление
        await sender.send_alert(user.tg_id, message)
        
        # Обновляем статистику алерта (только если не удаляем)
        if not alert.auto_delete_after_trigger:
            alert.last_triggered_at = datetime.now()
            alert.trigger_count += 1
            db.commit()
        
        logger.info(f"Отправлено уведомление пользователю {user.tg_id} по алерту {alert.id}")
        
    except Exception as e:
        logger.error(f"Ошибка отправки уведомления для алерта {alert.id}: {e}")
        raise e


def format_alert_message(alert: Alert, current_price: Decimal) -> str:
    """Форматировать сообщение алерта"""
    emoji_map = {
        "PRICE_GT": "📈",
        "PRICE_LT": "📉",
        "PRICE_GT_PCT": "📈",
        "PRICE_LT_PCT": "📉",
        "CHANGE_PCT_24H": "📊"
    }
    
    emoji = emoji_map.get(alert.rule_type.value, "🔔")
    
    message = f"{emoji} <b>Алерт сработал!</b>\n\n"
    message += f"🎁 <b>Актив:</b> {alert.asset.name}\n"
    message += f"💰 <b>Текущая цена:</b> {current_price:.4f} {alert.currency.value}\n"
    
    if alert.rule_type.value == "PRICE_GT":
        message += f"📈 <b>Условие:</b> Цена выше {alert.threshold} {alert.currency.value}"
    elif alert.rule_type.value == "PRICE_LT":
        message += f"📉 <b>Условие:</b> Цена ниже {alert.threshold} {alert.currency.value}"
    elif alert.rule_type.value == "PRICE_GT_PCT":
        if alert.base_price:
            message += f"📈 <b>Условие:</b> Цена выше на {alert.threshold}% от базовой ({alert.base_price:.4f} {alert.base_currency.value})"
        else:
            message += f"📈 <b>Условие:</b> Цена выше на {alert.threshold}%"
    elif alert.rule_type.value == "PRICE_LT_PCT":
        if alert.base_price:
            message += f"📉 <b>Условие:</b> Цена ниже на {alert.threshold}% от базовой ({alert.base_price:.4f} {alert.base_currency.value})"
        else:
            message += f"📉 <b>Условие:</b> Цена ниже на {alert.threshold}%"
    elif alert.rule_type.value == "CHANGE_PCT_24H":
        message += f"📊 <b>Условие:</b> Изменение за 24ч более {alert.threshold}%"
    
    message += f"\n\n🕐 <b>Время:</b> {datetime.now().strftime('%d.%m.%Y %H:%M')}"
    
    return message


@current_app.task(bind=True)
def check_user_alerts(self, user_id: int):
    """Проверить алерты конкретного пользователя"""
    db: Session = SessionLocal()
    
    try:
        alerts = db.query(Alert).filter(
            Alert.user_id == user_id,
            Alert.is_active == True
        ).all()
        
        triggered_count = 0
        notification_sender = NotificationSender()
        
        for alert in alerts:
            try:
                if asyncio.run(check_alert_condition(alert, db)):
                    asyncio.run(send_alert_notification(alert, notification_sender, db))
                    triggered_count += 1
                    
                    # Проверяем, нужно ли удалить алерт после срабатывания
                    if alert.auto_delete_after_trigger:
                        db.delete(alert)
                        db.commit()
                        logger.info(f"Алерт {alert.id} автоматически удален после срабатывания")
                    
            except Exception as e:
                logger.error(f"Ошибка проверки алерта {alert.id}: {e}")
                continue
        
        return {
            'user_id': user_id,
            'checked_count': len(alerts),
            'triggered_count': triggered_count
        }
        
    except Exception as e:
        logger.error(f"Ошибка проверки алертов пользователя {user_id}: {e}")
        raise e
        
    finally:
        db.close()
