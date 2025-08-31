"""
Обработчики для экспорта данных
"""
import io
import csv
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime, timedelta
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, BufferedInputFile
from aiogram.filters import Command
from sqlalchemy.orm import Session
from decimal import Decimal

from app.database.base import get_db
from app.database.models import User, Position, Asset, PriceHistory
from app.bot.keyboards import get_export_type_keyboard, get_portfolio_actions_keyboard
from app.core.portfolio import PortfolioCalculator

router = Router()


@router.message(Command("export"))
@router.message(F.text == "📈 Экспорт")
async def show_export_menu(message: Message):
    """Показать меню экспорта"""
    text = "📈 <b>Экспорт данных</b>\n\n"
    text += "Выберите формат экспорта:\n\n"
    text += "📄 <b>CSV файл</b> - таблица с данными портфеля\n"
    text += "📊 <b>График PNG</b> - визуализация портфеля"
    
    await message.answer(
        text,
        parse_mode="HTML",
        reply_markup=get_export_type_keyboard()
    )


@router.callback_query(F.data == "export_csv")
async def export_to_csv(callback: CallbackQuery):
    """Экспорт портфеля в CSV"""
    await callback.answer("📄 Генерирую CSV файл...")
    
    db: Session = next(get_db())
    
    try:
        user = db.query(User).filter(User.tg_id == str(callback.from_user.id)).first()
        if not user:
            await callback.answer("❌ Пользователь не найден")
            return
        
        # Получаем все позиции пользователя
        positions = db.query(Position).filter(
            Position.user_id == user.id
        ).join(Asset).all()
        
        if not positions:
            await callback.message.edit_text(
                "📭 У вас нет позиций для экспорта.\n\n"
                "Добавьте позиции в портфель, чтобы экспортировать данные.",
                reply_markup=get_export_type_keyboard()
            )
            return
        
        # Создаем CSV файл в памяти
        csv_buffer = io.StringIO()
        writer = csv.writer(csv_buffer)
        
        # Заголовки
        writer.writerow([
            "ID", "Актив", "Название подарка", "Модель", "Фон",
            "Количество", "Цена покупки", "Валюта покупки",
            "Цена продажи", "Валюта продажи", "Статус",
            "Дата открытия", "Дата закрытия", "Реализованный PnL",
            "Валюта PnL", "Заметка"
        ])
        
        # Данные позиций
        for position in positions:
            status = "Закрыта" if position.is_closed else "Открыта"
            sell_price = float(position.sell_price) if position.sell_price else ""
            sell_currency = position.sell_currency.value if position.sell_currency else ""
            closed_at = position.closed_at.strftime('%Y-%m-%d %H:%M:%S') if position.closed_at else ""
            realized_pnl = float(position.realized_pnl) if position.realized_pnl else ""
            realized_pnl_currency = position.realized_pnl_currency.value if position.realized_pnl_currency else ""
            
            writer.writerow([
                position.id,
                position.asset.name,
                position.asset.gift_name or "",
                position.asset.gift_model or "",
                position.asset.gift_background or "",
                float(position.qty),
                float(position.buy_price),
                position.buy_currency.value,
                sell_price,
                sell_currency,
                status,
                position.opened_at.strftime('%Y-%m-%d %H:%M:%S'),
                closed_at,
                realized_pnl,
                realized_pnl_currency,
                position.note or ""
            ])
        
        # Конвертируем в байты
        csv_content = csv_buffer.getvalue().encode('utf-8-sig')  # BOM для корректного отображения в Excel
        csv_buffer.close()
        
        # Создаем файл для отправки
        filename = f"portfolio_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        file = BufferedInputFile(csv_content, filename=filename)
        
        await callback.message.answer_document(
            file,
            caption=f"📄 <b>Экспорт портфеля</b>\n\n"
                   f"📊 Позиций: {len(positions)}\n"
                   f"📅 Дата экспорта: {datetime.now().strftime('%d.%m.%Y %H:%M')}",
            parse_mode="HTML"
        )
        
        # Возвращаемся к меню экспорта
        await callback.message.edit_text(
            "✅ <b>CSV файл успешно создан!</b>\n\n"
            "Файл содержит все ваши позиции с детальной информацией.",
            parse_mode="HTML",
            reply_markup=get_export_type_keyboard()
        )
        
    except Exception as e:
        import traceback
        print(f"❌ Ошибка при экспорте CSV: {e}")
        print(f"❌ Детали ошибки: {traceback.format_exc()}")
        await callback.answer("❌ Ошибка при создании CSV файла")
    finally:
        db.close()


@router.callback_query(F.data == "export_png")
async def export_to_png(callback: CallbackQuery):
    """Экспорт портфеля в PNG график"""
    await callback.answer("📊 Генерирую график...")
    
    db: Session = next(get_db())
    
    try:
        user = db.query(User).filter(User.tg_id == str(callback.from_user.id)).first()
        if not user:
            await callback.answer("❌ Пользователь не найден")
            return
        
        # Получаем открытые позиции
        positions = db.query(Position).filter(
            Position.user_id == user.id,
            Position.is_closed == False
        ).join(Asset).all()
        
        if not positions:
            await callback.message.edit_text(
                "📭 У вас нет открытых позиций для создания графика.\n\n"
                "Добавьте позиции в портфель, чтобы создать визуализацию.",
                reply_markup=get_export_type_keyboard()
            )
            return
        
        # Рассчитываем данные портфеля
        calculator = PortfolioCalculator(db)
        portfolio_data = await calculator.calculate_portfolio(user)
        
        # Создаем график
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))
        fig.suptitle(f'Портфель пользователя {user.tg_id}', fontsize=16, fontweight='bold')
        
        # График 1: Топ позиций по стоимости
        top_positions = portfolio_data['top_positions'][:10]  # Топ 10
        if top_positions:
            asset_names = [pos['asset_name'][:15] + '...' if len(pos['asset_name']) > 15 
                          else pos['asset_name'] for pos in top_positions]
            values = [float(pos['current_value']) for pos in top_positions]  # Конвертируем в float
            colors = ['green' if pos['pnl'] > 0 else 'red' if pos['pnl'] < 0 else 'gray' 
                     for pos in top_positions]
            
            bars = ax1.barh(asset_names, values, color=colors, alpha=0.7)
            ax1.set_xlabel(f'Стоимость ({user.base_currency.value})')
            ax1.set_title('Топ позиций по стоимости')
            ax1.grid(True, alpha=0.3)
            
            # Добавляем значения на столбцы
            for i, (bar, value) in enumerate(zip(bars, values)):
                ax1.text(value + max(values) * 0.01, bar.get_y() + bar.get_height()/2, 
                        f'{value:.2f}', va='center', fontsize=8)
        
        # График 2: Распределение PnL
        pnl_data = [float(pos['pnl']) for pos in top_positions]  # Конвертируем в float
        pnl_names = [pos['asset_name'][:15] + '...' if len(pos['asset_name']) > 15 
                    else pos['asset_name'] for pos in top_positions]
        
        if pnl_data:
            colors = ['green' if pnl > 0 else 'red' if pnl < 0 else 'gray' for pnl in pnl_data]
            bars = ax2.barh(pnl_names, pnl_data, color=colors, alpha=0.7)
            ax2.set_xlabel(f'PnL ({user.base_currency.value})')
            ax2.set_title('Прибыль/убыток по позициям')
            ax2.grid(True, alpha=0.3)
            ax2.axvline(x=0, color='black', linestyle='-', alpha=0.5)
            
            # Добавляем значения на столбцы
            for i, (bar, pnl) in enumerate(zip(bars, pnl_data)):
                ax2.text(pnl + (max(pnl_data) - min(pnl_data)) * 0.01 if pnl >= 0 
                        else pnl - (max(pnl_data) - min(pnl_data)) * 0.01, 
                        bar.get_y() + bar.get_height()/2, 
                        f'{pnl:.2f}', va='center', fontsize=8)
        
        plt.tight_layout()
        
        # Сохраняем график в буфер
        img_buffer = io.BytesIO()
        plt.savefig(img_buffer, format='png', dpi=300, bbox_inches='tight')
        img_buffer.seek(0)
        plt.close()
        
        # Создаем файл для отправки
        filename = f"portfolio_chart_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        file = BufferedInputFile(img_buffer.getvalue(), filename=filename)
        
        # Добавляем статистику в подпись
        total_value = float(portfolio_data['total_value'])  # Конвертируем в float
        unrealized_pnl = float(portfolio_data['unrealized_pnl'])  # Конвертируем в float
        pnl_percentage = float(portfolio_data['pnl_percentage'])  # Конвертируем в float
        
        caption = f"📊 <b>График портфеля</b>\n\n"
        caption += f"💰 Общая стоимость: {total_value:.2f} {user.base_currency.value}\n"
        caption += f"📈 Нереализованный PnL: {unrealized_pnl:.2f} {user.base_currency.value}\n"
        caption += f"📊 Изменение: {pnl_percentage:.2f}%\n"
        caption += f"📅 Дата создания: {datetime.now().strftime('%d.%m.%Y %H:%M')}"
        
        await callback.message.answer_photo(
            file,
            caption=caption,
            parse_mode="HTML"
        )
        
        # Возвращаемся к меню экспорта
        await callback.message.edit_text(
            "✅ <b>График успешно создан!</b>\n\n"
            "График показывает топ позиций по стоимости и их прибыль/убыток.",
            parse_mode="HTML",
            reply_markup=get_export_type_keyboard()
        )
        
    except Exception as e:
        import traceback
        print(f"❌ Ошибка при экспорте PNG: {e}")
        print(f"❌ Детали ошибки: {traceback.format_exc()}")
        await callback.answer("❌ Ошибка при создании графика")
    finally:
        db.close()
