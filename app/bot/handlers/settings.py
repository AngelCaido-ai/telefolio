"""
Обработчики настроек бота
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from sqlalchemy.orm import Session

from app.database.base import get_db
from app.database.models import User, Currency, Position, Alert
from app.bot.keyboards import get_currency_keyboard, get_main_menu, get_confirmation_keyboard
from app.bot.states import ResetStates

router = Router()


@router.message(Command("settings"))
@router.message(F.text == "⚙️ Настройки")
async def cmd_settings(message: Message):
    """Обработчик команды /settings и кнопки Настройки"""
    db: Session = next(get_db())
    
    try:
        # Получаем пользователя
        user = db.query(User).filter(User.tg_id == str(message.from_user.id)).first()
        
        if not user:
            await message.answer(
                "❌ Пользователь не найден. Используйте /start для регистрации.",
                reply_markup=get_main_menu()
            )
            return
        
        # Формируем сообщение с текущими настройками
        base_currency = user.base_currency.value if user.base_currency else "USD"
        
        settings_text = (
            "⚙️ <b>Настройки</b>\n\n"
            f"💰 <b>Базовая валюта:</b> {base_currency}\n\n"
            "Выберите настройку для изменения:"
        )
        
        # Создаем клавиатуру с настройками
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        builder = InlineKeyboardBuilder()
        builder.button(
            text="💰 Изменить базовую валюту",
            callback_data="settings_currency"
        )
        builder.button(
            text="📊 Сбросить статистику",
            callback_data="settings_reset_stats"
        )
        builder.button(
            text="🗑️ Сбросить портфель",
            callback_data="settings_reset_portfolio"
        )
        builder.button(
            text="🔙 Назад в меню",
            callback_data="back_to_menu"
        )
        builder.adjust(1)
        
        await message.answer(
            settings_text,
            parse_mode="HTML",
            reply_markup=builder.as_markup()
        )
        
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Ошибка в обработчике настроек для пользователя {message.from_user.id}: {str(e)}", exc_info=True)
        
        await message.answer(
            "❌ Произошла ошибка при загрузке настроек. Попробуйте позже.",
            reply_markup=get_main_menu()
        )
    finally:
        db.close()


@router.callback_query(F.data == "settings_currency")
async def settings_currency_callback(callback: CallbackQuery):
    """Обработчик выбора изменения валюты"""
    db: Session = next(get_db())
    
    try:
        user = db.query(User).filter(User.tg_id == str(callback.from_user.id)).first()
        current_currency = user.base_currency if user.base_currency else Currency.USD
        
        currency_text = (
            "💰 <b>Выбор базовой валюты</b>\n\n"
            "Выберите валюту для отображения стоимости портфеля:"
        )
        
        await callback.message.edit_text(
            currency_text,
            parse_mode="HTML",
            reply_markup=get_currency_keyboard(current_currency, "settings_currency")
        )
        
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Ошибка в обработчике выбора валюты: {str(e)}", exc_info=True)
        
        await callback.answer("❌ Произошла ошибка", show_alert=True)
    finally:
        db.close()


@router.callback_query(F.data.startswith("settings_currency_"))
async def set_currency_callback(callback: CallbackQuery):
    """Обработчик установки валюты"""
    db: Session = next(get_db())
    
    try:
        currency_value = callback.data.split("_")[-1]
        currency = Currency(currency_value)
        
        user = db.query(User).filter(User.tg_id == str(callback.from_user.id)).first()
        user.base_currency = currency
        db.commit()
        
        await callback.message.edit_text(
            f"✅ Базовая валюта изменена на {currency.value}",
            reply_markup=get_currency_keyboard(currency, "settings_currency")
        )
        
        await callback.answer("Валюта обновлена!")
        
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Ошибка при установке валюты: {str(e)}", exc_info=True)
        
        await callback.answer("❌ Произошла ошибка", show_alert=True)
    finally:
        db.close()





@router.callback_query(F.data == "back_to_menu")
async def back_to_menu_callback(callback: CallbackQuery):
    """Возврат в главное меню"""
    await callback.message.edit_text(
        "🏠 <b>Главное меню</b>\n\nВыберите действие:",
        parse_mode="HTML",
        reply_markup=get_main_menu()
    )
    await callback.answer()


@router.callback_query(F.data == "settings_reset_stats")
async def settings_reset_stats_callback(callback: CallbackQuery, state: FSMContext):
    """Обработчик кнопки сброса статистики"""
    await state.set_state(ResetStates.confirm_reset_stats)
    
    warning_text = (
        "⚠️ <b>Сброс статистики</b>\n\n"
        "Это действие удалит всю статистику по закрытым позициям:\n"
        "• Общую реализованную прибыль\n"
        "• Историю закрытых позиций\n\n"
        "⚠️ <b>Внимание:</b> Это действие необратимо!\n\n"
        "Вы уверены, что хотите продолжить?"
    )
    
    await callback.message.edit_text(
        warning_text,
        parse_mode="HTML",
        reply_markup=get_confirmation_keyboard("reset_stats")
    )
    await callback.answer()


@router.callback_query(F.data == "settings_reset_portfolio")
async def settings_reset_portfolio_callback(callback: CallbackQuery, state: FSMContext):
    """Обработчик кнопки сброса портфеля"""
    await state.set_state(ResetStates.confirm_reset_portfolio)
    
    warning_text = (
        "⚠️ <b>Сброс портфеля</b>\n\n"
        "Это действие удалит:\n"
        "• Все открытые позиции\n"
        "• Все алерты\n\n"
        "📊 Статистика по закрытым позициям останется\n\n"
        "⚠️ <b>Внимание:</b> Это действие необратимо!\n\n"
        "Вы уверены, что хотите продолжить?"
    )
    
    await callback.message.edit_text(
        warning_text,
        parse_mode="HTML",
        reply_markup=get_confirmation_keyboard("reset_portfolio")
    )
    await callback.answer()


@router.callback_query(F.data == "confirm_reset_stats")
async def confirm_reset_stats_callback(callback: CallbackQuery, state: FSMContext):
    """Подтверждение сброса статистики"""
    db: Session = next(get_db())
    
    try:
        user = db.query(User).filter(User.tg_id == str(callback.from_user.id)).first()
        
        if not user:
            await callback.answer("❌ Пользователь не найден", show_alert=True)
            return
        
        # Сбрасываем статистику
        user.total_realized_pnl = 0
        user.total_realized_pnl_currency = Currency.USD
        
        # Удаляем все закрытые позиции
        closed_positions = db.query(Position).filter(
            Position.user_id == user.id,
            Position.is_closed == True
        ).all()
        
        for position in closed_positions:
            db.delete(position)
        
        db.commit()
        
        # Создаем кнопку возврата к настройкам
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        builder = InlineKeyboardBuilder()
        builder.button(
            text="🔙 Вернуться к настройкам",
            callback_data="back_to_settings"
        )
        
        await callback.message.edit_text(
            "✅ <b>Статистика сброшена</b>\n\n"
            "Удалено:\n"
            f"• {len(closed_positions)} закрытых позиций\n"
            "• Общая реализованная прибыль\n\n"
            "Портфель и алерты остались без изменений.",
            parse_mode="HTML",
            reply_markup=builder.as_markup()
        )
        
        await callback.answer("Статистика успешно сброшена!")
        
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Ошибка при сбросе статистики: {str(e)}", exc_info=True)
        
        await callback.answer("❌ Произошла ошибка при сбросе статистики", show_alert=True)
    finally:
        db.close()
        await state.clear()


@router.callback_query(F.data == "confirm_reset_portfolio")
async def confirm_reset_portfolio_callback(callback: CallbackQuery, state: FSMContext):
    """Подтверждение сброса портфеля"""
    db: Session = next(get_db())
    
    try:
        user = db.query(User).filter(User.tg_id == str(callback.from_user.id)).first()
        
        if not user:
            await callback.answer("❌ Пользователь не найден", show_alert=True)
            return
        
        # Подсчитываем количество удаляемых элементов
        open_positions_count = db.query(Position).filter(
            Position.user_id == user.id,
            Position.is_closed == False
        ).count()
        alerts_count = db.query(Alert).filter(Alert.user_id == user.id).count()
        
        # Удаляем только открытые позиции (закрытые остаются для статистики)
        open_positions = db.query(Position).filter(
            Position.user_id == user.id,
            Position.is_closed == False
        ).all()
        for position in open_positions:
            db.delete(position)
        
        # Удаляем все алерты
        alerts = db.query(Alert).filter(Alert.user_id == user.id).all()
        for alert in alerts:
            db.delete(alert)
        
        db.commit()
        
        # Создаем кнопку возврата к настройкам
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        builder = InlineKeyboardBuilder()
        builder.button(
            text="🔙 Вернуться к настройкам",
            callback_data="back_to_settings"
        )
        
        await callback.message.edit_text(
            "✅ <b>Портфель сброшен</b>\n\n"
            "Удалено:\n"
            f"• {open_positions_count} открытых позиций\n"
            f"• {alerts_count} алертов\n\n"
            "📊 Статистика по закрытым позициям сохранена",
            parse_mode="HTML",
            reply_markup=builder.as_markup()
        )
        
        await callback.answer("Портфель успешно сброшен!")
        
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Ошибка при сбросе портфеля: {str(e)}", exc_info=True)
        
        await callback.answer("❌ Произошла ошибка при сбросе портфеля", show_alert=True)
    finally:
        db.close()
        await state.clear()


@router.callback_query(F.data == "cancel_reset_stats")
async def cancel_reset_stats_callback(callback: CallbackQuery, state: FSMContext):
    """Отмена сброса статистики"""
    await state.clear()
    
    # Возвращаемся к настройкам
    db: Session = next(get_db())
    
    try:
        user = db.query(User).filter(User.tg_id == str(callback.from_user.id)).first()
        base_currency = user.base_currency.value if user.base_currency else "USD"
        
        settings_text = (
            "⚙️ <b>Настройки</b>\n\n"
            f"💰 <b>Базовая валюта:</b> {base_currency}\n\n"
            "Выберите настройку для изменения:"
        )
        
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        builder = InlineKeyboardBuilder()
        builder.button(
            text="💰 Изменить базовую валюту",
            callback_data="settings_currency"
        )
        builder.button(
            text="📊 Сбросить статистику",
            callback_data="settings_reset_stats"
        )
        builder.button(
            text="🗑️ Сбросить портфель",
            callback_data="settings_reset_portfolio"
        )
        builder.button(
            text="🔙 Назад в меню",
            callback_data="back_to_menu"
        )
        builder.adjust(1)
        
        await callback.message.edit_text(
            settings_text,
            parse_mode="HTML",
            reply_markup=builder.as_markup()
        )
        
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Ошибка при возврате к настройкам: {str(e)}", exc_info=True)
        
        await callback.message.edit_text(
            "❌ Произошла ошибка. Используйте /settings для возврата к настройкам.",
            reply_markup=get_main_menu()
        )
    finally:
        db.close()
    
    await callback.answer("Действие отменено")


@router.callback_query(F.data == "cancel_reset_portfolio")
async def cancel_reset_portfolio_callback(callback: CallbackQuery, state: FSMContext):
    """Отмена сброса портфеля"""
    await state.clear()
    
    # Возвращаемся к настройкам
    db: Session = next(get_db())
    
    try:
        user = db.query(User).filter(User.tg_id == str(callback.from_user.id)).first()
        base_currency = user.base_currency.value if user.base_currency else "USD"
        
        settings_text = (
            "⚙️ <b>Настройки</b>\n\n"
            f"💰 <b>Базовая валюта:</b> {base_currency}\n\n"
            "Выберите настройку для изменения:"
        )
        
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        builder = InlineKeyboardBuilder()
        builder.button(
            text="💰 Изменить базовую валюту",
            callback_data="settings_currency"
        )
        builder.button(
            text="📊 Сбросить статистику",
            callback_data="settings_reset_stats"
        )
        builder.button(
            text="🗑️ Сбросить портфель",
            callback_data="settings_reset_portfolio"
        )
        builder.button(
            text="🔙 Назад в меню",
            callback_data="back_to_menu"
        )
        builder.adjust(1)
        
        await callback.message.edit_text(
            settings_text,
            parse_mode="HTML",
            reply_markup=builder.as_markup()
        )
        
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Ошибка при возврате к настройкам: {str(e)}", exc_info=True)
        
        await callback.message.edit_text(
            "❌ Произошла ошибка. Используйте /settings для возврата к настройкам.",
            reply_markup=get_main_menu()
        )
    finally:
        db.close()
    
    await callback.answer("Действие отменено")


@router.callback_query(F.data == "back_to_settings")
async def back_to_settings_callback(callback: CallbackQuery):
    """Возврат к настройкам"""
    db: Session = next(get_db())
    
    try:
        user = db.query(User).filter(User.tg_id == str(callback.from_user.id)).first()
        base_currency = user.base_currency.value if user.base_currency else "USD"
        
        settings_text = (
            "⚙️ <b>Настройки</b>\n\n"
            f"💰 <b>Базовая валюта:</b> {base_currency}\n\n"
            "Выберите настройку для изменения:"
        )
        
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        builder = InlineKeyboardBuilder()
        builder.button(
            text="💰 Изменить базовую валюту",
            callback_data="settings_currency"
        )
        builder.button(
            text="📊 Сбросить статистику",
            callback_data="settings_reset_stats"
        )
        builder.button(
            text="🗑️ Сбросить портфель",
            callback_data="settings_reset_portfolio"
        )
        builder.button(
            text="🔙 Назад в меню",
            callback_data="back_to_menu"
        )
        builder.adjust(1)
        
        await callback.message.edit_text(
            settings_text,
            parse_mode="HTML",
            reply_markup=builder.as_markup()
        )
        
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Ошибка при возврате к настройкам: {str(e)}", exc_info=True)
        
        await callback.message.edit_text(
            "❌ Произошла ошибка. Используйте /settings для возврата к настройкам.",
            reply_markup=get_main_menu()
        )
    finally:
        db.close()
    
    await callback.answer()
