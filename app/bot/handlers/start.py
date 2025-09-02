"""
Стартовые команды бота
"""
from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import CommandStart, Command
from sqlalchemy.orm import Session

from app.database.base import get_db
from app.database.models import User
from app.bot.keyboards import get_main_menu

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message):
    """Обработчик команды /start"""
    db: Session = next(get_db())
    
    try:
        # Проверяем, есть ли пользователь в базе
        user = db.query(User).filter(User.tg_id == str(message.from_user.id)).first()
        
        if not user:
            # Создаём нового пользователя
            user = User(
                tg_id=str(message.from_user.id),
                base_currency="USD"
            )
            db.add(user)
            db.commit()
            
            welcome_text = (
                "🎁 Добро пожаловать в Telefolio!\n\n"
                "Я помогу вам отслеживать портфель Telegram-подарков:\n"
                "• 📊 Учёт позиций и расчёт PnL\n"
                "• 🔔 Алерты по ценам\n"
                "• 📈 Экспорт отчётов\n"
                "• 💱 Конвертация валют\n"
                "• 💰 Автоматическая обработка продаж\n\n"
                "Выберите действие из меню ниже:"
            )
        else:
            base_currency_display = user.base_currency.value if user.base_currency else "USD"
            welcome_text = (
                f"👋 С возвращением!\n\n"
                f"💰 Базовая валюта: {base_currency_display}\n\n"
                "Выберите действие из меню:"
            )
        
        await message.answer(
            welcome_text,
            reply_markup=get_main_menu()
        )
        
    except Exception as e:
        # Логируем ошибку для диагностики
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Ошибка в обработчике /start для пользователя {message.from_user.id}: {str(e)}", exc_info=True)
        
        await message.answer(
            "❌ Произошла ошибка при запуске. Попробуйте позже."
        )
    finally:
        db.close()


@router.message(Command("help"))
async def cmd_help(message: Message):
    """Обработчик команды /help"""
    help_text = (
        "🆘 <b>Помощь по Telefolio</b>\n\n"
        "<b>📊 Портфель</b>\n"
        "Просмотр текущих позиций, общей стоимости и PnL\n\n"
        "<b>➕ Добавить позицию</b>\n"
        "Добавление нового актива в портфель\n\n"
        "<b>🎁 Подарки</b>\n"
        "Просмотр уникальных подарков из Telegram\n\n"
        "<b>🔔 Алерты</b>\n"
        "Настройка уведомлений о ценах\n\n"
        "<b>📈 Экспорт</b>\n"
        "Получение отчётов в CSV или PNG\n\n"
        "<b>💰 Продажи</b>\n"
        "Автоматическая обработка сообщений о продаже позиций\n\n"
        "<b>⚙️ Настройки</b>\n"
        "Базовая валюта и комиссии\n\n"
        "<b>Команды:</b>\n"
        "/start - Главное меню\n"
        "/help - Эта справка\n"
        "/portfolio - Быстрый просмотр портфеля\n"
        "/add - Добавить позицию\n"
        "/gifts - Просмотр подарков\n"
        "/alerts - Управление алертами\n"
        "/export - Экспорт данных\n"
        "/settings - Настройки\n"
        "/test_sale_parser - Тест парсера продаж\n"
        "/demo_sale - Демонстрация работы с продажами\n"
        "/test_forward - Тест пересланных сообщений"
    )
    
    await message.answer(help_text, parse_mode="HTML")


@router.message(F.text == "❓ Помощь")
async def menu_help(message: Message):
    """Помощь из меню"""
    await cmd_help(message)
