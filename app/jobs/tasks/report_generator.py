"""
Задачи генерации отчётов
"""
from celery import current_app
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import pandas as pd
import matplotlib.pyplot as plt
import io
import os
import logging
import asyncio

from app.database.base import SessionLocal
from app.database.models import User, Position, ExportLog
from app.core.portfolio import PortfolioCalculator
from app.bot.notifications import NotificationSender

logger = logging.getLogger(__name__)


@current_app.task(bind=True, max_retries=3)
def generate_csv_report(self, user_id: int, export_type: str = "positions"):
    """Генерация CSV отчёта"""
    db: Session = SessionLocal()
    
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            logger.error(f"Пользователь {user_id} не найден")
            return
        
        # Создаём запись в логах экспорта
        export_log = ExportLog(
            user_id=user_id,
            export_type="CSV",
            status="pending"
        )
        db.add(export_log)
        db.commit()
        
        try:
            # Генерируем отчёт
            file_path = asyncio.run(create_csv_report(user, export_type, db))
            
            # Обновляем лог
            export_log.status = "completed"
            export_log.file_path = file_path
            export_log.completed_at = datetime.now()
            db.commit()
            
            # Отправляем пользователю
            sender = NotificationSender()
            asyncio.run(sender.send_portfolio_report(
                user.tg_id,
                f"📄 Ваш CSV отчёт готов!\n\nТип: {export_type}\nДата: {datetime.now().strftime('%d.%m.%Y %H:%M')}",
                file_path
            ))
            
            logger.info(f"CSV отчёт для пользователя {user_id} создан: {file_path}")
            
            return {
                'export_id': export_log.id,
                'file_path': file_path,
                'status': 'completed'
            }
            
        except Exception as e:
            export_log.status = "failed"
            export_log.error_message = str(e)
            db.commit()
            raise e
            
    except Exception as e:
        logger.error(f"Ошибка генерации CSV отчёта для пользователя {user_id}: {e}")
        
        if self.request.retries < self.max_retries:
            raise self.retry(countdown=60 * (self.request.retries + 1))
        
        raise e
        
    finally:
        db.close()


@current_app.task(bind=True, max_retries=3)
def generate_png_report(self, user_id: int, chart_type: str = "portfolio_value"):
    """Генерация PNG отчёта с графиками"""
    db: Session = SessionLocal()
    
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            logger.error(f"Пользователь {user_id} не найден")
            return
        
        # Создаём запись в логах экспорта
        export_log = ExportLog(
            user_id=user_id,
            export_type="PNG",
            status="pending"
        )
        db.add(export_log)
        db.commit()
        
        try:
            # Генерируем график
            file_path = asyncio.run(create_png_chart(user, chart_type, db))
            
            # Обновляем лог
            export_log.status = "completed"
            export_log.file_path = file_path
            export_log.completed_at = datetime.now()
            db.commit()
            
            # Отправляем пользователю
            sender = NotificationSender()
            asyncio.run(sender.send_portfolio_report(
                user.tg_id,
                f"📊 Ваш график готов!\n\nТип: {chart_type}\nДата: {datetime.now().strftime('%d.%m.%Y %H:%M')}",
                file_path
            ))
            
            logger.info(f"PNG отчёт для пользователя {user_id} создан: {file_path}")
            
            return {
                'export_id': export_log.id,
                'file_path': file_path,
                'status': 'completed'
            }
            
        except Exception as e:
            export_log.status = "failed"
            export_log.error_message = str(e)
            db.commit()
            raise e
            
    except Exception as e:
        logger.error(f"Ошибка генерации PNG отчёта для пользователя {user_id}: {e}")
        
        if self.request.retries < self.max_retries:
            raise self.retry(countdown=60 * (self.request.retries + 1))
        
        raise e
        
    finally:
        db.close()


async def create_csv_report(user: User, export_type: str, db: Session) -> str:
    """Создать CSV отчёт"""
    calculator = PortfolioCalculator(db)
    
    if export_type == "positions":
        # Отчёт по позициям
        positions = db.query(Position).filter(Position.user_id == user.id).all()
        
        data = []
        for position in positions:
            pnl_data = await calculator.calculate_position_pnl(position, user.base_currency)
            
            data.append({
                'Актив': position.asset.name,
                'Slug': position.asset.slug,
                'Количество': float(position.qty),
                'Цена покупки': float(position.buy_price),
                'Валюта покупки': position.buy_currency.value,
                'Комиссия': f"{float(position.fee_rate):.2%}",
                'Дата покупки': position.opened_at.strftime('%d.%m.%Y %H:%M'),
                'Текущая цена': float(pnl_data['current_price']),
                'Стоимость позиции': float(pnl_data['current_value']),
                'PnL': float(pnl_data['pnl']),
                'PnL %': f"{float(pnl_data['pnl_percentage']):.2f}%",
                'Статус': 'Закрыта' if position.is_closed else 'Открыта',
                'Заметка': position.note or ''
            })
        
        df = pd.DataFrame(data)
        
    elif export_type == "summary":
        # Сводный отчёт
        portfolio_data = await calculator.calculate_portfolio(user)
        
        data = [{
            'Общая стоимость': float(portfolio_data['total_value']),
            'Общие затраты': float(portfolio_data['total_cost']),
            'Нереализованный PnL': float(portfolio_data['unrealized_pnl']),
            'PnL %': f"{float(portfolio_data['pnl_percentage']):.2f}%",
            'Количество позиций': len(portfolio_data['top_positions']),
            'Базовая валюта': user.base_currency.value,
            'Дата отчёта': datetime.now().strftime('%d.%m.%Y %H:%M')
        }]
        
        df = pd.DataFrame(data)
    
    else:
        raise ValueError(f"Неизвестный тип отчёта: {export_type}")
    
    # Сохраняем файл
    os.makedirs("exports", exist_ok=True)
    file_path = f"exports/report_{user.id}_{export_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    df.to_csv(file_path, index=False, encoding='utf-8')
    
    return file_path


async def create_png_chart(user: User, chart_type: str, db: Session) -> str:
    """Создать PNG график"""
    calculator = PortfolioCalculator(db)
    
    plt.style.use('default')
    plt.rcParams['font.size'] = 10
    plt.rcParams['figure.figsize'] = (12, 8)
    
    if chart_type == "portfolio_value":
        # График стоимости портфеля
        portfolio_data = await calculator.calculate_portfolio(user)
        
        assets = [pos['asset_name'] for pos in portfolio_data['top_positions'][:10]]
        values = [float(pos['current_value']) for pos in portfolio_data['top_positions'][:10]]
        
        plt.figure(figsize=(12, 8))
        colors = plt.cm.Set3(range(len(assets)))
        
        plt.pie(values, labels=assets, autopct='%1.1f%%', colors=colors)
        plt.title(f'Распределение портфеля по активам\n{user.base_currency.value}', fontsize=16)
        
    elif chart_type == "pnl_chart":
        # График PnL по позициям
        portfolio_data = await calculator.calculate_portfolio(user)
        
        assets = [pos['asset_name'] for pos in portfolio_data['top_positions'][:15]]
        pnls = [float(pos['pnl']) for pos in portfolio_data['top_positions'][:15]]
        
        plt.figure(figsize=(14, 8))
        colors = ['green' if pnl >= 0 else 'red' for pnl in pnls]
        
        plt.bar(assets, pnls, color=colors, alpha=0.7)
        plt.title(f'PnL по позициям ({user.base_currency.value})', fontsize=16)
        plt.ylabel(f'PnL ({user.base_currency.value})')
        plt.xticks(rotation=45, ha='right')
        plt.grid(axis='y', alpha=0.3)
        plt.tight_layout()
        
    else:
        raise ValueError(f"Неизвестный тип графика: {chart_type}")
    
    # Сохраняем файл
    os.makedirs("exports", exist_ok=True)
    file_path = f"exports/chart_{user.id}_{chart_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    plt.savefig(file_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    return file_path


@current_app.task(bind=True)
def cleanup_old_exports(self):
    """Очистка старых файлов экспорта"""
    db: Session = SessionLocal()
    
    try:
        # Удаляем записи старше 7 дней
        cutoff_date = datetime.now() - timedelta(days=7)
        
        old_exports = db.query(ExportLog).filter(
            ExportLog.created_at < cutoff_date
        ).all()
        
        deleted_count = 0
        
        for export in old_exports:
            try:
                # Удаляем файл если он существует
                if export.file_path and os.path.exists(export.file_path):
                    os.remove(export.file_path)
                
                # Удаляем запись из БД
                db.delete(export)
                deleted_count += 1
                
            except Exception as e:
                logger.error(f"Ошибка удаления экспорта {export.id}: {e}")
                continue
        
        db.commit()
        logger.info(f"Очищено старых экспортов: {deleted_count}")
        
        return {'deleted_count': deleted_count}
        
    except Exception as e:
        logger.error(f"Ошибка очистки старых экспортов: {e}")
        raise e
        
    finally:
        db.close()
