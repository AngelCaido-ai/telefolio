"""
Хэндлеры для работы с портфелем
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from sqlalchemy.orm import Session
from sqlalchemy import func
from decimal import Decimal

from app.database.base import get_db
from app.database.models import User, Position, Asset, PriceHistory, Currency
from app.bot.keyboards import get_portfolio_actions_keyboard, get_position_actions_keyboard, get_currency_keyboard, get_confirmation_keyboard
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton
from app.bot.states import ClosePositionStates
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
        
        # Получаем сводку портфеля (включая закрытые позиции)
        calculator = PortfolioCalculator(db)
        summary_data = calculator.get_portfolio_summary(user)
        
        if not positions:
            # Если нет открытых позиций, показываем только информацию о прибыли
            text = f"📊 <b>Ваш портфель</b>\n\n"
            text += "📭 <b>Открытых позиций нет</b>\n\n"
            
            # Показываем информацию о реализованной прибыли
            if summary_data['total_realized_pnl'] != 0:
                text += f"💎 <b>Реализованная прибыль:</b> {summary_data['total_realized_pnl']:.2f} {user.base_currency.value}\n"
                text += f"🔒 <b>Закрытых позиций:</b> {summary_data['closed_positions_count']}\n\n"
                
                # Показываем последние закрытые позиции
                closed_positions = db.query(Position).filter(
                    Position.user_id == user.id,
                    Position.is_closed == True
                ).order_by(Position.closed_at.desc()).limit(5).all()
                
                if closed_positions:
                    text += "<b>📋 Последние закрытые позиции:</b>\n"
                    for pos in closed_positions:
                        emoji = "🟢" if pos.realized_pnl and pos.realized_pnl > 0 else "🔴" if pos.realized_pnl and pos.realized_pnl < 0 else "⚪"
                        pnl_text = f"{pos.realized_pnl:.2f}" if pos.realized_pnl else "0.00"
                        text += f"{emoji} {pos.asset.name}: {pnl_text} {user.base_currency.value}\n"
            else:
                text += f"💎 <b>Реализованная прибыль:</b> 0.00 {user.base_currency.value}\n"
                text += "🔒 <b>Закрытых позиций:</b> 0\n\n"
            
            text += "\nИспользуйте \"➕ Добавить позицию\" для добавления активов."
            
            await message.answer(
                text,
                parse_mode="HTML",
                reply_markup=get_portfolio_actions_keyboard()
            )
            return
        
        # Рассчитываем портфель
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
        
        # Добавляем информацию о реализованной прибыли
        if summary_data['total_realized_pnl'] != 0:
            text += f"💎 Реализованная прибыль: <b>{summary_data['total_realized_pnl']:.2f} {user.base_currency.value}</b>\n"
            text += f"🔒 Закрытых позиций: <b>{summary_data['closed_positions_count']}</b>\n\n"
        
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
    
    # ИСПРАВЛЕНО: Вместо создания fake_message и вызова show_portfolio
    # выполняем логику напрямую для CallbackQuery, чтобы избежать ошибки
    # "RuntimeError: This method is not mounted to a any bot instance"
    db: Session = next(get_db())
    
    try:
        user = db.query(User).filter(User.tg_id == str(callback.from_user.id)).first()
        if not user:
            await callback.message.edit_text("❌ Пользователь не найден. Используйте /start")
            return
        
        # Получаем позиции пользователя
        positions = db.query(Position).filter(
            Position.user_id == user.id,
            Position.is_closed == False
        ).join(Asset).all()
        
        # Получаем сводку портфеля (включая закрытые позиции)
        calculator = PortfolioCalculator(db)
        summary_data = calculator.get_portfolio_summary(user)
        
        if not positions:
            text = "📊 <b>Ваш портфель</b>\n\n"
            text += "📭 У вас пока нет открытых позиций.\n\n"
            text += "💡 Используйте \"➕ Добавить позицию\" для начала работы с портфелем."
            
            await callback.message.edit_text(
                text,
                parse_mode="HTML",
                reply_markup=get_portfolio_actions_keyboard()
            )
            return
        
        # Формируем текст портфеля
        text = "📊 <b>Ваш портфель</b>\n\n"
        
        # Добавляем сводку
        if summary_data:
            total_value = summary_data.get('total_value', 0)
            total_pnl = summary_data.get('total_pnl', 0)
            pnl_percentage = summary_data.get('pnl_percentage', 0)
            
            text += f"💰 <b>Общая стоимость:</b> {total_value:.2f} {user.base_currency.value}\n"
            text += f"📈 <b>Нереализованный PnL:</b> {total_pnl:+.2f} {user.base_currency.value} ({pnl_percentage:+.1f}%)\n\n"
        
        # Добавляем список позиций
        text += f"📋 <b>Открытые позиции ({len(positions)}):</b>\n\n"
        
        for i, position in enumerate(positions[:10], 1):  # Показываем первые 10 позиций
            asset_name = position.asset.name or "Неизвестный актив"
            current_value = position.qty * position.buy_price  # Упрощенный расчет
            
            text += f"{i}. <b>{asset_name}</b>\n"
            text += f"   📦 {position.qty} × {position.buy_price} {position.buy_currency.value}\n"
            text += f"   💰 {current_value:.2f} {position.buy_currency.value}\n\n"
        
        if len(positions) > 10:
            text += f"... и еще {len(positions) - 10} позиций\n\n"
        
        await callback.message.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=get_portfolio_actions_keyboard()
        )
        
    except Exception as e:
        await callback.message.edit_text("❌ Ошибка при загрузке портфеля")
    finally:
        db.close()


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
        
        if position.is_closed:
            # Для закрытых позиций
            text = f"🔒 <b>Закрытая позиция</b>\n\n"
            text += f"🎁 <b>Название подарка:</b> {gift_name}\n"
            text += f"🎨 <b>Модель подарка:</b> {gift_model}\n"
            text += f"🖼️ <b>Фон подарка:</b> {gift_background}\n"
            text += f"📦 <b>Количество:</b> {float(position.qty)}\n"
            text += f"💰 <b>Цена покупки:</b> {float(position.buy_price)} {position.buy_currency.value}\n"
            text += f"💵 <b>Цена продажи:</b> {float(position.sell_price)} {position.sell_currency.value}\n"

            text += f"📅 <b>Дата покупки:</b> {position.opened_at.strftime('%d.%m.%Y %H:%M')}\n"
            text += f"📅 <b>Дата закрытия:</b> {position.closed_at.strftime('%d.%m.%Y %H:%M')}\n\n"
            
            # Показываем реализованную прибыль
            if position.realized_pnl is not None:
                emoji = "🟢" if position.realized_pnl > 0 else "🔴" if position.realized_pnl < 0 else "⚪"
                text += f"{emoji} <b>Реализованная прибыль:</b> {position.realized_pnl:.2f} {position.realized_pnl_currency.value}\n"
                
                # Рассчитываем процент прибыли
                total_cost = float(position.buy_price) * float(position.qty)
                pnl_percentage = (float(position.realized_pnl) / total_cost) * 100 if total_cost > 0 else 0
                text += f"📈 <b>Изменение:</b> {pnl_percentage:.2f}%"
        else:
            # Для открытых позиций
            text = f"📊 <b>Детали позиции</b>\n\n"
            text += f"🎁 <b>Название подарка:</b> {gift_name}\n"
            text += f"🎨 <b>Модель подарка:</b> {gift_model}\n"
            text += f"🖼️ <b>Фон подарка:</b> {gift_background}\n"
            text += f"📦 <b>Количество:</b> {float(position.qty)}\n"
            text += f"💰 <b>Цена покупки:</b> {float(position.buy_price)} {position.buy_currency.value}\n"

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
            reply_markup=get_position_actions_keyboard(position_id, position.is_closed)
        )
        
    except Exception as e:
        await callback.answer("❌ Ошибка при загрузке деталей")
    finally:
        db.close()


@router.callback_query(F.data.startswith("close_pos_"))
async def start_close_position(callback: CallbackQuery, state: FSMContext):
    """Начать процесс закрытия позиции"""
    position_id = int(callback.data.split("_")[-1])
    db: Session = next(get_db())
    
    try:
        position = db.query(Position).filter(Position.id == position_id).join(Asset).first()
        if not position:
            await callback.answer("❌ Позиция не найдена")
            return
        
        if position.is_closed:
            await callback.answer("❌ Позиция уже закрыта")
            return
        
        # Сохраняем ID позиции в состоянии
        await state.update_data(position_id=position_id)
        await state.set_state(ClosePositionStates.waiting_for_sell_price)
        
        text = f"🔒 <b>Закрытие позиции</b>\n\n"
        text += f"🎁 <b>Актив:</b> {position.asset.name}\n"
        text += f"📦 <b>Количество:</b> {float(position.qty)}\n"
        text += f"💰 <b>Цена покупки:</b> {float(position.buy_price)} {position.buy_currency.value}\n\n"
        text += "💵 <b>Введите цену продажи:</b>"
        
        await callback.message.edit_text(
            text,
            parse_mode="HTML"
        )
        
    except Exception as e:
        await callback.answer("❌ Ошибка при загрузке позиции")
    finally:
        db.close()


@router.message(ClosePositionStates.waiting_for_sell_price)
async def process_sell_price(message: Message, state: FSMContext):
    """Обработка цены продажи"""
    try:
        sell_price = Decimal(message.text.replace(",", "."))
        if sell_price <= 0:
            await message.answer("❌ Цена должна быть больше 0. Попробуйте снова:")
            return
        
        # Конвертируем Decimal в float для JSON сериализации
        await state.update_data(sell_price=float(sell_price))
        await state.set_state(ClosePositionStates.waiting_for_sell_currency)
        
        text = "💱 <b>Выберите валюту продажи:</b>"
        await message.answer(
            text,
            parse_mode="HTML",
            reply_markup=get_currency_keyboard(prefix="close_currency")
        )
        
    except ValueError:
        await message.answer("❌ Неверный формат цены. Введите число (например: 100.50):")


@router.callback_query(F.data.startswith("close_currency_"))
async def process_sell_currency(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора валюты продажи"""
    currency_value = callback.data.split("_")[-1]
    currency = Currency(currency_value)
    
    # Сохраняем строковое значение валюты для JSON сериализации
    await state.update_data(sell_currency=currency_value)
    await state.set_state(ClosePositionStates.waiting_for_note)
    
    text = "📝 <b>Добавить заметку к закрытию позиции?</b>\n\n"
    text += "Напишите заметку или отправьте \"-\" чтобы пропустить:"
    
    await callback.message.edit_text(
        text,
        parse_mode="HTML"
    )


@router.message(ClosePositionStates.waiting_for_note)
async def process_close_note(message: Message, state: FSMContext):
    """Обработка заметки к закрытию позиции"""
    note = message.text if message.text != "-" else None
    await state.update_data(note=note)
    await state.set_state(ClosePositionStates.confirmation)
    
    # Получаем данные из состояния
    data = await state.get_data()
    position_id = data['position_id']
    sell_price = Decimal(str(data['sell_price']))  # Конвертируем обратно в Decimal
    sell_currency = Currency(data['sell_currency'])  # Конвертируем обратно в Currency
    
    db: Session = next(get_db())
    
    try:
        position = db.query(Position).filter(Position.id == position_id).join(Asset).first()
        user = db.query(User).filter(User.id == position.user_id).first()
        
        # Рассчитываем примерную прибыль
        calculator = PortfolioCalculator(db)
        
        # Конвертируем цены в базовую валюту пользователя
        sell_price_converted = await calculator.converter.convert(
            sell_price, sell_currency, user.base_currency
        )
        buy_price_converted = await calculator.converter.convert(
            position.buy_price, position.buy_currency, user.base_currency
        )
        
        # Если конвертация не удалась, используем исходные цены
        if sell_price_converted is None:
            print(f"⚠️ Не удалось конвертировать цену продажи {sell_price} {sell_currency.value} в {user.base_currency.value}")
            sell_price_converted = sell_price
        
        if buy_price_converted is None:
            print(f"⚠️ Не удалось конвертировать цену покупки {position.buy_price} {position.buy_currency.value} в {user.base_currency.value}")
            buy_price_converted = position.buy_price
        
        # Рассчитываем прибыль
        total_cost = buy_price_converted * position.qty
        total_sell_value = sell_price_converted * position.qty
        realized_pnl = total_sell_value - total_cost
        pnl_percentage = (realized_pnl / total_cost) * 100 if total_cost > 0 else 0
        
        text = f"🔒 <b>Подтверждение закрытия позиции</b>\n\n"
        text += f"🎁 <b>Актив:</b> {position.asset.name}\n"
        text += f"📦 <b>Количество:</b> {float(position.qty)}\n"
        text += f"💰 <b>Цена покупки:</b> {float(position.buy_price)} {position.buy_currency.value}\n"
        text += f"💵 <b>Цена продажи:</b> {float(sell_price)} {sell_currency.value}\n\n"
        text += f"📊 <b>Реализованная прибыль:</b> {realized_pnl:.2f} {user.base_currency.value}\n"
        text += f"📈 <b>Изменение:</b> {pnl_percentage:.2f}%\n\n"
        
        if note:
            text += f"📝 <b>Заметка:</b> {note}\n\n"
        
        text += "Подтвердить закрытие позиции?"
        
        await message.answer(
            text,
            parse_mode="HTML",
            reply_markup=get_confirmation_keyboard("close_position", position_id)
        )
        
    except Exception as e:
        import traceback
        print(f"❌ Ошибка при расчете прибыли: {e}")
        print(f"❌ Детали ошибки: {traceback.format_exc()}")
        await message.answer(f"❌ Ошибка при расчете прибыли: {str(e)}")
    finally:
        db.close()


@router.callback_query(F.data.startswith("confirm_close_position_"))
async def confirm_close_position(callback: CallbackQuery, state: FSMContext):
    """Подтверждение закрытия позиции"""
    position_id = int(callback.data.split("_")[-1])
    data = await state.get_data()
    
    db: Session = next(get_db())
    
    try:
        position = db.query(Position).filter(Position.id == position_id).first()
        if not position:
            await callback.answer("❌ Позиция не найдена")
            return
            
        user = db.query(User).filter(User.id == position.user_id).first()
        if not user:
            await callback.answer("❌ Пользователь не найден")
            return
        
        if position.is_closed:
            await callback.answer("❌ Позиция уже закрыта")
            return
        
        # Рассчитываем прибыль
        calculator = PortfolioCalculator(db)
        
        # Проверяем наличие данных в состоянии
        if 'sell_price' not in data or 'sell_currency' not in data:
            await callback.answer("❌ Данные о продаже не найдены. Начните процесс заново.")
            return
        
        sell_price = Decimal(str(data['sell_price']))  # Конвертируем обратно в Decimal
        sell_currency = Currency(data['sell_currency'])  # Конвертируем обратно в Currency
        note = data.get('note')
        
        # Конвертируем цены в базовую валюту пользователя
        sell_price_converted = await calculator.converter.convert(
            sell_price, sell_currency, user.base_currency
        )
        buy_price_converted = await calculator.converter.convert(
            position.buy_price, position.buy_currency, user.base_currency
        )
        
        # Если конвертация не удалась, используем исходные цены
        if sell_price_converted is None:
            print(f"⚠️ Не удалось конвертировать цену продажи {sell_price} {sell_currency.value} в {user.base_currency.value}")
            sell_price_converted = sell_price
        
        if buy_price_converted is None:
            print(f"⚠️ Не удалось конвертировать цену покупки {position.buy_price} {position.buy_currency.value} в {user.base_currency.value}")
            buy_price_converted = position.buy_price
        
        # Рассчитываем прибыль
        total_cost = buy_price_converted * position.qty
        total_sell_value = sell_price_converted * position.qty
        realized_pnl = total_sell_value - total_cost
        pnl_percentage = (realized_pnl / total_cost) * 100 if total_cost > 0 else 0
        
        # Обновляем позицию
        position.is_closed = True
        position.closed_at = func.now()
        position.sell_price = sell_price
        position.sell_currency = sell_currency
        position.realized_pnl = realized_pnl
        position.realized_pnl_currency = user.base_currency
        
        if note:
            position.note = note
        
        # Обновляем общую прибыль пользователя
        if user.total_realized_pnl is None:
            user.total_realized_pnl = Decimal('0')
        user.total_realized_pnl += realized_pnl
        user.total_realized_pnl_currency = user.base_currency
        
        print(f"✅ Обновление позиции: ID={position.id}, PnL={realized_pnl}, Общая прибыль={user.total_realized_pnl}")
        
        db.commit()
        
        # Формируем сообщение об успехе
        emoji = "🟢" if realized_pnl > 0 else "🔴" if realized_pnl < 0 else "⚪"
        text = f"✅ <b>Позиция закрыта!</b>\n\n"
        text += f"🎁 <b>Актив:</b> {position.asset.name}\n"
        text += f"📦 <b>Количество:</b> {float(position.qty)}\n"
        text += f"💰 <b>Цена покупки:</b> {float(position.buy_price)} {position.buy_currency.value}\n"
        text += f"💵 <b>Цена продажи:</b> {float(sell_price)} {sell_currency.value}\n\n"
        text += f"{emoji} <b>Реализованная прибыль:</b> {realized_pnl:.2f} {user.base_currency.value}\n"
        text += f"📈 <b>Изменение:</b> {pnl_percentage:.2f}%\n\n"
        text += f"💎 <b>Общая прибыль:</b> {user.total_realized_pnl:.2f} {user.base_currency.value}"
        
        await callback.message.edit_text(
            text,
            parse_mode="HTML"
        )
        
        await state.clear()
        
    except Exception as e:
        import traceback
        print(f"❌ Ошибка при закрытии позиции: {e}")
        print(f"❌ Детали ошибки: {traceback.format_exc()}")
        await callback.answer(f"❌ Ошибка при закрытии позиции: {str(e)}")
        db.rollback()
    finally:
        db.close()


@router.callback_query(F.data.startswith("cancel_close_position_"))
async def cancel_close_position(callback: CallbackQuery, state: FSMContext):
    """Отмена закрытия позиции"""
    await state.clear()
    await callback.message.edit_text("❌ Закрытие позиции отменено")


@router.callback_query(F.data == "portfolio_all_positions")
async def show_all_positions(callback: CallbackQuery):
    """Показать все позиции пользователя"""
    db: Session = next(get_db())
    
    try:
        user = db.query(User).filter(User.tg_id == str(callback.from_user.id)).first()
        if not user:
            await callback.answer("❌ Пользователь не найден")
            return
        
        # Получаем все открытые позиции
        positions = db.query(Position).filter(
            Position.user_id == user.id,
            Position.is_closed == False
        ).join(Asset).all()
        
        if not positions:
            # Если нет открытых позиций, показываем закрытые
            closed_positions = db.query(Position).filter(
                Position.user_id == user.id,
                Position.is_closed == True
            ).join(Asset).order_by(Position.closed_at.desc()).all()
            
            if closed_positions:
                text = "📋 <b>Закрытые позиции:</b>\n\n"
                
                for i, position in enumerate(closed_positions, 1):
                    emoji = "🟢" if position.realized_pnl and position.realized_pnl > 0 else "🔴" if position.realized_pnl and position.realized_pnl < 0 else "⚪"
                    pnl_text = f"{position.realized_pnl:.2f}" if position.realized_pnl else "0.00"
                    
                    text += f"{i}. {emoji} <b>{position.asset.name}</b>\n"
                    text += f"   📦 {float(position.qty)} шт. × {float(position.buy_price)} {position.buy_currency.value}\n"
                    text += f"   💵 Продано за: {float(position.sell_price)} {position.sell_currency.value}\n"
                    text += f"   📊 PnL: {pnl_text} {user.base_currency.value}\n"
                    text += f"   📅 Закрыто: {position.closed_at.strftime('%d.%m.%Y %H:%M')}\n\n"
                
                # Создаем клавиатуру с кнопками для каждой закрытой позиции
                builder = InlineKeyboardBuilder()
                for i, position in enumerate(closed_positions, 1):
                    builder.button(
                        text=f"{i}. {position.asset.name[:20]}...",
                        callback_data=f"details_pos_{position.id}"
                    )
                
                builder.adjust(1)
                builder.row(InlineKeyboardButton(text="🔙 Назад к портфелю", callback_data="portfolio_refresh"))
                
                await callback.message.edit_text(
                    text,
                    parse_mode="HTML",
                    reply_markup=builder.as_markup()
                )
            else:
                await callback.message.edit_text(
                    "📭 У вас нет позиций.\n\n"
                    "Используйте \"➕ Добавить позицию\" для добавления активов.",
                    reply_markup=get_portfolio_actions_keyboard()
                )
            return
        
        # Рассчитываем PnL для каждой позиции
        calculator = PortfolioCalculator(db)
        text = "📋 <b>Все открытые позиции:</b>\n\n"
        
        for i, position in enumerate(positions, 1):
            position_data = await calculator.calculate_position_pnl(position, user.base_currency)
            emoji = "🟢" if position_data['pnl'] > 0 else "🔴" if position_data['pnl'] < 0 else "⚪"
            
            text += f"{i}. {emoji} <b>{position.asset.name}</b>\n"
            text += f"   📦 {float(position.qty)} шт. × {float(position.buy_price)} {position.buy_currency.value}\n"
            text += f"   💰 Текущая стоимость: {position_data['current_value']:.2f} {user.base_currency.value}\n"
            text += f"   📊 PnL: {position_data['pnl']:.2f} {user.base_currency.value} ({position_data['pnl_percentage']:.2f}%)\n\n"
        
        # Создаем клавиатуру с кнопками для каждой позиции
        builder = InlineKeyboardBuilder()
        for i, position in enumerate(positions, 1):
            builder.button(
                text=f"{i}. {position.asset.name[:20]}...",
                callback_data=f"details_pos_{position.id}"
            )
        
        builder.adjust(1)
        builder.row(InlineKeyboardButton(text="🔙 Назад к портфелю", callback_data="portfolio_refresh"))
        
        await callback.message.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=builder.as_markup()
        )
        
    except Exception as e:
        await callback.answer("❌ Ошибка при загрузке позиций")
    finally:
        db.close()


@router.callback_query(F.data == "portfolio_closed_positions")
async def show_closed_positions(callback: CallbackQuery):
    """Показать закрытые позиции"""
    db: Session = next(get_db())
    
    try:
        user = db.query(User).filter(User.tg_id == str(callback.from_user.id)).first()
        if not user:
            await callback.answer("❌ Пользователь не найден")
            return
        
        # Получаем все закрытые позиции
        closed_positions = db.query(Position).filter(
            Position.user_id == user.id,
            Position.is_closed == True
        ).join(Asset).order_by(Position.closed_at.desc()).all()
        
        if not closed_positions:
            await callback.message.edit_text(
                "📭 У вас нет закрытых позиций.",
                reply_markup=get_portfolio_actions_keyboard()
            )
            return
        
        text = "🔒 <b>Закрытые позиции:</b>\n\n"
        
        for i, position in enumerate(closed_positions, 1):
            emoji = "🟢" if position.realized_pnl and position.realized_pnl > 0 else "🔴" if position.realized_pnl and position.realized_pnl < 0 else "⚪"
            pnl_text = f"{position.realized_pnl:.2f}" if position.realized_pnl else "0.00"
            
            text += f"{i}. {emoji} <b>{position.asset.name}</b>\n"
            text += f"   📦 {float(position.qty)} шт. × {float(position.buy_price)} {position.buy_currency.value}\n"
            text += f"   💵 Продано за: {float(position.sell_price)} {position.sell_currency.value}\n"
            text += f"   📊 PnL: {pnl_text} {user.base_currency.value}\n"
            text += f"   📅 Закрыто: {position.closed_at.strftime('%d.%m.%Y %H:%M')}\n\n"
        
        # Создаем клавиатуру с кнопками для каждой закрытой позиции
        builder = InlineKeyboardBuilder()
        for i, position in enumerate(closed_positions, 1):
            builder.button(
                text=f"{i}. {position.asset.name[:20]}...",
                callback_data=f"details_pos_{position.id}"
            )
        
        builder.adjust(1)
        builder.row(InlineKeyboardButton(text="🔙 Назад к портфелю", callback_data="portfolio_refresh"))
        
        await callback.message.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=builder.as_markup()
        )
        
    except Exception as e:
        await callback.answer("❌ Ошибка при загрузке закрытых позиций")
    finally:
        db.close()


@router.callback_query(F.data == "portfolio_profit")
async def show_portfolio_profit(callback: CallbackQuery):
    """Показать информацию о прибыли"""
    db: Session = next(get_db())
    
    try:
        user = db.query(User).filter(User.tg_id == str(callback.from_user.id)).first()
        if not user:
            await callback.answer("❌ Пользователь не найден")
            return
        
        # Получаем все закрытые позиции
        closed_positions = db.query(Position).filter(
            Position.user_id == user.id,
            Position.is_closed == True
        ).all()
        
        text = "💎 <b>Информация о прибыли</b>\n\n"
        
        if not closed_positions:
            text += "📭 У вас пока нет закрытых позиций.\n\n"
            text += "Закройте позиции, чтобы увидеть реализованную прибыль."
        else:
            # Рассчитываем статистику
            total_realized_pnl = user.total_realized_pnl or Decimal('0')
            profitable_positions = sum(1 for pos in closed_positions if pos.realized_pnl and pos.realized_pnl > 0)
            losing_positions = sum(1 for pos in closed_positions if pos.realized_pnl and pos.realized_pnl < 0)
            avg_pnl = total_realized_pnl / len(closed_positions) if closed_positions else Decimal('0')
            win_rate = (profitable_positions / len(closed_positions) * 100) if closed_positions else 0
            
            text += f"💰 <b>Общая прибыль:</b> {total_realized_pnl:.2f} {user.base_currency.value}\n"
            text += f"🔒 <b>Закрытых позиций:</b> {len(closed_positions)}\n"
            text += f"🟢 <b>Прибыльных:</b> {profitable_positions}\n"
            text += f"🔴 <b>Убыточных:</b> {losing_positions}\n"
            text += f"📊 <b>Средняя прибыль на позицию:</b> {avg_pnl:.2f} {user.base_currency.value}\n"
            text += f"🎯 <b>Процент успешных сделок:</b> {win_rate:.1f}%\n\n"
            
            # Показываем последние закрытые позиции
            recent_closed = closed_positions[-5:]  # Последние 5
            text += "<b>📋 Последние закрытые позиции:</b>\n"
            
            for position in recent_closed:
                emoji = "🟢" if position.realized_pnl and position.realized_pnl > 0 else "🔴" if position.realized_pnl and position.realized_pnl < 0 else "⚪"
                pnl_text = f"{position.realized_pnl:.2f}" if position.realized_pnl else "0.00"
                text += f"{emoji} {position.asset.name}: {pnl_text} {user.base_currency.value}\n"
        
        await callback.message.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=get_portfolio_actions_keyboard()
        )
        
    except Exception as e:
        await callback.answer("❌ Ошибка при загрузке информации о прибыли")
    finally:
        db.close()
