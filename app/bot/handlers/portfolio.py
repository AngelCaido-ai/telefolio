"""
Хэндлеры для работы с портфелем
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from sqlalchemy.orm import Session
from sqlalchemy import func
from decimal import Decimal

from app.database.base import get_db
from app.database.models import User, Position, Asset, PriceHistory
from app.bot.keyboards import get_portfolio_actions_keyboard, get_position_actions_keyboard
from app.core.portfolio import PortfolioCalculator

router = Router()


@router.message(Command("portfolio"))
@router.message(F.text == "📊 Портфель")
async def show_portfolio(message: Message):
    """Показать портфель пользователя"""
    db: Session = next(get_db())
    
    try:
        user = db.query(User).filter(User.tg_id == str(message.from_user.id)).first()
        if not user:
            await message.answer("❌ Пользователь не найден. Используйте /start")
            return
        
        # Получаем позиции пользователя
        positions = db.query(Position).filter(
            Position.user_id == user.id,
            Position.is_closed == False
        ).join(Asset).all()
        
        if not positions:
            await message.answer(
                "📭 Ваш портфель пуст.\n\n"
                "Используйте \"➕ Добавить позицию\" для добавления активов."
            )
            return
        
        # Рассчитываем портфель
        calculator = PortfolioCalculator(db)
        portfolio_data = await calculator.calculate_portfolio(user)
        
        # Формируем сообщение
        text = f"📊 <b>Ваш портфель</b>\n\n"
        text += f"💰 Общая стоимость: <b>{portfolio_data['total_value']:.2f} {user.base_currency.value}</b>\n"
        text += f"📈 Нереализованный PnL: <b>{portfolio_data['unrealized_pnl']:.2f} {user.base_currency.value}</b>"
        
        if portfolio_data['unrealized_pnl'] > 0:
            text += " 🟢"
        elif portfolio_data['unrealized_pnl'] < 0:
            text += " 🔴"
        
        text += f"\n📊 Изменение: <b>{portfolio_data['pnl_percentage']:.2f}%</b>\n\n"
        
        # Топ позиции
        text += "<b>🔝 Топ позиций:</b>\n"
        for pos in portfolio_data['top_positions'][:5]:
            emoji = "🟢" if pos['pnl'] > 0 else "🔴" if pos['pnl'] < 0 else "⚪"
            text += f"{emoji} {pos['asset_name']}: {pos['current_value']:.2f} {user.base_currency.value}\n"
        
        await message.answer(
            text,
            parse_mode="HTML",
            reply_markup=get_portfolio_actions_keyboard()
        )
        
    except Exception as e:
        await message.answer("❌ Ошибка при загрузке портфеля")
    finally:
        db.close()


@router.callback_query(F.data == "portfolio_refresh")
async def refresh_portfolio(callback: CallbackQuery):
    """Обновить портфель"""
    await callback.answer("🔄 Обновляю портфель...")
    await show_portfolio(callback.message)


@router.callback_query(F.data == "portfolio_by_currency")
async def portfolio_by_currency(callback: CallbackQuery):
    """Группировка портфеля по валютам"""
    db: Session = next(get_db())
    
    try:
        user = db.query(User).filter(User.tg_id == str(callback.from_user.id)).first()
        if not user:
            await callback.answer("❌ Пользователь не найден")
            return
        
        # Группируем позиции по валютам покупки
        currency_groups = db.query(
            Position.buy_currency,
            func.count(Position.id).label('count'),
            func.sum(Position.qty * Position.buy_price).label('total_cost')
        ).filter(
            Position.user_id == user.id,
            Position.is_closed == False
        ).group_by(Position.buy_currency).all()
        
        text = "💱 <b>Портфель по валютам покупки:</b>\n\n"
        
        for currency, count, total_cost in currency_groups:
            text += f"💰 <b>{currency.value}</b>\n"
            text += f"   📊 Позиций: {count}\n"
            text += f"   💵 Сумма покупки: {float(total_cost):.2f} {currency.value}\n\n"
        
        await callback.message.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=get_portfolio_actions_keyboard()
        )
        
    except Exception as e:
        await callback.answer("❌ Ошибка при группировке")
    finally:
        db.close()


@router.callback_query(F.data == "portfolio_top_gainers")
async def portfolio_top_gainers(callback: CallbackQuery):
    """Топ растущих позиций"""
    db: Session = next(get_db())
    
    try:
        user = db.query(User).filter(User.tg_id == str(callback.from_user.id)).first()
        calculator = PortfolioCalculator(db)
        portfolio_data = await calculator.calculate_portfolio(user)
        
        # Сортируем по росту
        gainers = sorted(
            portfolio_data['top_positions'], 
            key=lambda x: x['pnl_percentage'], 
            reverse=True
        )[:10]
        
        text = "📈 <b>Топ растущих позиций:</b>\n\n"
        
        for i, pos in enumerate(gainers, 1):
            if pos['pnl_percentage'] <= 0:
                break
            text += f"{i}. <b>{pos['asset_name']}</b>\n"
            text += f"   📈 +{pos['pnl_percentage']:.2f}% (+{pos['pnl']:.2f} {user.base_currency.value})\n"
            text += f"   💰 Стоимость: {pos['current_value']:.2f} {user.base_currency.value}\n\n"
        
        if not any(pos['pnl_percentage'] > 0 for pos in gainers):
            text += "😔 Пока нет растущих позиций"
        
        await callback.message.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=get_portfolio_actions_keyboard()
        )
        
    except Exception as e:
        await callback.answer("❌ Ошибка при расчёте")
    finally:
        db.close()


@router.callback_query(F.data == "portfolio_top_losers")
async def portfolio_top_losers(callback: CallbackQuery):
    """Топ падающих позиций"""
    db: Session = next(get_db())
    
    try:
        user = db.query(User).filter(User.tg_id == str(callback.from_user.id)).first()
        calculator = PortfolioCalculator(db)
        portfolio_data = await calculator.calculate_portfolio(user)
        
        # Сортируем по падению
        losers = sorted(
            portfolio_data['top_positions'], 
            key=lambda x: x['pnl_percentage']
        )[:10]
        
        text = "📉 <b>Топ падающих позиций:</b>\n\n"
        
        for i, pos in enumerate(losers, 1):
            if pos['pnl_percentage'] >= 0:
                break
            text += f"{i}. <b>{pos['asset_name']}</b>\n"
            text += f"   📉 {pos['pnl_percentage']:.2f}% ({pos['pnl']:.2f} {user.base_currency.value})\n"
            text += f"   💰 Стоимость: {pos['current_value']:.2f} {user.base_currency.value}\n\n"
        
        if not any(pos['pnl_percentage'] < 0 for pos in losers):
            text += "🎉 Нет падающих позиций!"
        
        await callback.message.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=get_portfolio_actions_keyboard()
        )
        
    except Exception as e:
        await callback.answer("❌ Ошибка при расчёте")
    finally:
        db.close()


@router.callback_query(F.data.startswith("details_pos_"))
async def position_details(callback: CallbackQuery):
    """Детали позиции"""
    position_id = int(callback.data.split("_")[-1])
    db: Session = next(get_db())
    
    try:
        position = db.query(Position).filter(Position.id == position_id).join(Asset).first()
        if not position:
            await callback.answer("❌ Позиция не найдена")
            return
        
        user = db.query(User).filter(User.id == position.user_id).first()
        calculator = PortfolioCalculator(db)
        position_data = await calculator.calculate_position_pnl(position, user.base_currency)
        
        gift_name = position.asset.gift_name or "Не указано"
        gift_model = position.asset.gift_model or "Не указано"
        gift_background = position.asset.gift_background or "Не указано"
        
        text = f"📊 <b>Детали позиции</b>\n\n"
        text += f"🎁 <b>Название подарка:</b> {gift_name}\n"
        text += f"🎨 <b>Модель подарка:</b> {gift_model}\n"
        text += f"🖼️ <b>Фон подарка:</b> {gift_background}\n"
        text += f"📦 <b>Количество:</b> {float(position.qty)}\n"
        text += f"💰 <b>Цена покупки:</b> {float(position.buy_price)} {position.buy_currency.value}\n"
        text += f"💸 <b>Комиссия:</b> {float(position.fee_rate):.2%}\n"
        text += f"📅 <b>Дата покупки:</b> {position.opened_at.strftime('%d.%m.%Y %H:%M')}\n\n"
        
        text += f"📈 <b>Текущая цена:</b> {position_data['current_price']:.2f} {user.base_currency.value}\n"
        text += f"💰 <b>Стоимость позиции:</b> {position_data['current_value']:.2f} {user.base_currency.value}\n"
        text += f"📊 <b>PnL:</b> {position_data['pnl']:.2f} {user.base_currency.value} "
        
        if position_data['pnl'] > 0:
            text += f"🟢 (+{position_data['pnl_percentage']:.2f}%)"
        elif position_data['pnl'] < 0:
            text += f"🔴 ({position_data['pnl_percentage']:.2f}%)"
        else:
            text += "⚪ (0.00%)"
        
        if position.note:
            text += f"\n\n📝 <b>Заметка:</b> {position.note}"
        
        await callback.message.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=get_position_actions_keyboard(position_id)
        )
        
    except Exception as e:
        await callback.answer("❌ Ошибка при загрузке деталей")
    finally:
        db.close()
