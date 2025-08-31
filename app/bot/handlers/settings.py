"""
Обработчики настроек бота
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from sqlalchemy.orm import Session

from app.database.base import get_db
from app.database.models import User, Currency
from app.bot.keyboards import get_currency_keyboard, get_main_menu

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
