"""
Обработчик пересланных сообщений о продаже позиций
"""
from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy.orm import Session
from decimal import Decimal, InvalidOperation
from sqlalchemy import func

from app.database.base import get_db
from app.database.models import User, Position, Asset, Currency
from app.bot.keyboards import get_main_menu, get_confirmation_keyboard
from app.bot.utils.sale_message_parser import SaleMessageParser
from app.bot.utils.telegram_link_parser import parse_telegram_link, is_telegram_nft_link

router = Router()


def convert_sale_data_to_json_serializable(sale_data: dict) -> dict:
    """
    Конвертирует sale_data в JSON-совместимый формат
    """
    return {
        'market': sale_data['market'],
        'price': float(sale_data['price']) if isinstance(sale_data['price'], (Decimal, str)) else sale_data['price'],  # Конвертируем Decimal в float
        'currency': sale_data['currency'],
        'gift_name': sale_data['gift_name'],
        'gift_model': sale_data['gift_model'],
        'gift_backdrop': sale_data['gift_backdrop'],
        'gift_number': sale_data['gift_number'],
        'telegram_link': sale_data['telegram_link']
    }


async def handle_sale_message(message: Message, state: FSMContext):
    """Обработка сообщения о продаже (вызывается из основного обработчика)"""
    try:
        # Проверяем, что state не None
        if state is None:
            await message.answer(
                "❌ Ошибка состояния. Попробуйте еще раз."
            )
            return
        # Логируем сообщение для диагностики
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"Обработка сообщения о продаже от пользователя {message.from_user.id}: {message.text[:200]}...")
        
        # ДЕТАЛЬНАЯ ДИАГНОСТИКА В SALE_HANDLER
        logger.info(f"🔍 SALE_HANDLER ДИАГНОСТИКА: Длина сообщения: {len(message.text)} символов")
        logger.info(f"🔍 SALE_HANDLER ДИАГНОСТИКА: Полный текст: {repr(message.text)}")
        logger.info(f"🔍 SALE_HANDLER ДИАГНОСТИКА: Содержит ссылку t.me: {'t.me' in message.text}")
        logger.info(f"🔍 SALE_HANDLER ДИАГНОСТИКА: Содержит ссылку nft: {'nft' in message.text}")
        logger.info(f"🔍 SALE_HANDLER ДИАГНОСТИКА: Содержит скобки: {'(' in message.text and ')' in message.text}")
        
        # ДЕТАЛЬНАЯ ДИАГНОСТИКА ОБЪЕКТА В SALE_HANDLER
        logger.info(f"🔍 SALE_HANDLER ДИАГНОСТИКА: Тип сообщения: {type(message)}")
        logger.info(f"🔍 SALE_HANDLER ДИАГНОСТИКА: ID сообщения: {message.message_id}")
        logger.info(f"🔍 SALE_HANDLER ДИАГНОСТИКА: ID чата: {message.chat.id}")
        logger.info(f"🔍 SALE_HANDLER ДИАГНОСТИКА: Тип чата: {message.chat.type}")
        logger.info(f"🔍 SALE_HANDLER ДИАГНОСТИКА: Переслано из: {message.forward_from_chat.title if message.forward_from_chat else 'Нет'}")
        logger.info(f"🔍 SALE_HANDLER ДИАГНОСТИКА: Переслано от: {getattr(message, 'forward_from_user', None) or getattr(message, 'forward_from', None) or 'Нет'}")
        logger.info(f"🔍 SALE_HANDLER ДИАГНОСТИКА: Дата: {message.date}")
        
        # ДИАГНОСТИКА ТЕКСТА ПО СИМВОЛАМ В SALE_HANDLER
        logger.info(f"🔍 SALE_HANDLER ДИАГНОСТИКА: Первые 100 символов: {repr(message.text[:100])}")
        logger.info(f"🔍 SALE_HANDLER ДИАГНОСТИКА: Последние 100 символов: {repr(message.text[-100:])}")
        logger.info(f"🔍 SALE_HANDLER ДИАГНОСТИКА: Все символы по порядку:")
        for i, char in enumerate(message.text):
            if i < 200:  # Ограничиваем вывод
                logger.info(f"   [{i:3d}] '{char}' (код: {ord(char):3d})")
            else:
                logger.info(f"🔍 SALE_HANDLER ДИАГНОСТИКА: ... и еще {len(message.text) - 200} символов")
                break
        
        # Проверяем, является ли сообщение сообщением о продаже
        is_sale = SaleMessageParser.is_sale_message(message.text)
        logger.info(f"Сообщение определено как продажа: {is_sale}")
        
        if not is_sale:
            logger.info("Сообщение не является сообщением о продаже, пропускаем")
            return  # Не обрабатываем, если это не сообщение о продаже
        
        # Парсим сообщение о продаже
        sale_data = await SaleMessageParser.parse_sale_message(message.text)
        if not sale_data:
            await message.answer(
                "❌ Не удалось распарсить сообщение о продаже.\n"
                "Убедитесь, что сообщение содержит информацию о продаже позиции."
            )
            return
        
        # Далее идет основная логика обработки продажи
        await process_sale_message(message, state, sale_data)
        
    except Exception as e:
        logger.error(f"Ошибка при обработке сообщения о продаже: {e}")
        await message.answer(
            "❌ Произошла ошибка при обработке сообщения о продаже.\n"
            "Попробуйте еще раз или обратитесь к администратору."
        )


async def process_sale_message(message: Message, state: FSMContext, sale_data: dict):
    """Основная логика обработки сообщения о продаже"""
    try:
        # Проверяем, что state не None
        if state is None:
            await message.answer(
                "❌ Ошибка состояния. Попробуйте еще раз."
            )
            return
        # Получаем пользователя
        db: Session = next(get_db())
        try:
            user = db.query(User).filter(User.tg_id == str(message.from_user.id)).first()
            if not user:
                await message.answer("❌ Пользователь не найден. Используйте /start")
                return
            
            # Ищем актив по названию подарка, модели и backdrop
            asset = db.query(Asset).filter(
                Asset.is_active == True,
                Asset.gift_name.ilike(f"%{sale_data['gift_name']}%"),
                Asset.gift_model.ilike(f"%{sale_data['gift_model']}%"),
                Asset.gift_background.ilike(f"%{sale_data['gift_backdrop']}%")
            ).first()
            
            if not asset:
                await message.answer(
                    f"❌ Актив '{sale_data['gift_name']}' (модель: {sale_data['gift_model']}, backdrop: {sale_data['gift_backdrop']}) не найден в базе данных.\n"
                    f"Сначала добавьте его в портфель через команду /add"
                )
                return
            
            # Ищем открытую позицию пользователя по этому активу
            position = db.query(Position).filter(
                Position.user_id == user.id,
                Position.asset_id == asset.id,
                Position.is_closed == False
            ).first()
            
            if not position:
                # Позиции нет - спрашиваем цену покупки
                # Конвертируем sale_data в JSON-совместимый формат
                json_safe_sale_data = convert_sale_data_to_json_serializable(sale_data)
                await state.update_data(
                    user_id=user.id,
                    asset_id=asset.id,
                    sale_data=json_safe_sale_data,
                    action='add_position'
                )
                
                await message.answer(
                    f"🎁 <b>Найдена продажа позиции!</b>\n\n"
                    f"📊 <b>Актив:</b> {asset.gift_name}\n"
                    f"🏷️ <b>Модель:</b> {asset.gift_model}\n"
                    f"🖼️ <b>Backdrop:</b> {asset.gift_background}\n"
                    f"💰 <b>Цена продажи:</b> {sale_data['price']} {sale_data['currency']}\n"
                    f"🏪 <b>Маркет:</b> {sale_data['market'].upper()}\n\n"
                    f"❓ У вас нет этой позиции в портфеле.\n"
                    f"Введите цену, по которой вы купили эту позицию:",
                    parse_mode="HTML"
                )
                await state.set_state(SaleHandlerStates.waiting_for_buy_price)
                return
            
            # Позиция найдена - закрываем её
            await close_position_and_calculate_pnl(
                message, db, user, position, asset, sale_data
            )
            
        finally:
            db.close()
            
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Ошибка при обработке сообщения о продаже: {str(e)}", exc_info=True)
        
        await message.answer(
            "❌ Произошла ошибка при обработке сообщения о продаже.\n"
            "Попробуйте еще раз или обратитесь к администратору."
        )


@router.message(Command("test_sale_parser"))
async def test_sale_parser_command(message: Message):
    """Команда для тестирования парсера сообщений о продаже"""
    test_messages = {
        'tonnel': """🎉 Gift Sold! 🎉

Your gift has been sold in premarket: Input Key #2002 (https://t.me/nft/InputKey-2002) for 6 TON.
You have 21 days to send the gift to @giftrelayer, if you do not send the gift within 21 days, the buyer will receive your collateral of 1.200 TON.""",
        
        'portals': """🛒 Your premarket gift has been purchased!

🎁 Gift: Input Key #3328 (https://t.me/nft/inputkey-3328)
💰 Price: 10 TON
⏰ Transfer deadline: 23.09.2025 11:57

⚠️ Don't forget to transfer the gift on time to avoid penalties!""",
        
        'mrkt': """💸Ваш Stellar Rocket #33307 (http://t.me/nft/StellarRocket-33307) продан за 1.6 TON"""
    }
    
    result_text = "🧪 <b>Тестирование парсера сообщений о продаже</b>\n\n"
    
    for market, test_message in test_messages.items():
        result_text += f"📊 <b>{market.upper()}:</b>\n"
        
        # Проверяем, является ли сообщением о продаже
        is_sale = SaleMessageParser.is_sale_message(test_message)
        result_text += f"🔍 Это сообщение о продаже: {'✅ Да' if is_sale else '❌ Нет'}\n"
        
        # Парсим сообщение
        parsed_data = await SaleMessageParser.parse_sale_message(test_message)
        
        if parsed_data:
            result_text += f"✅ <b>Успешно распарсено:</b>\n"
            result_text += f"   🏪 Маркет: {parsed_data['market']}\n"
            result_text += f"   🎁 Подарок: {parsed_data['gift_name']}\n"
            result_text += f"   🔢 Номер: {parsed_data['gift_number']}\n"
            result_text += f"   💰 Цена: {parsed_data['price']} {parsed_data['currency']}\n"
            result_text += f"   🔗 Ссылка: {parsed_data['telegram_link']}\n"
        else:
            result_text += "❌ Не удалось распарсить\n"
        
        result_text += "\n"
    
    await message.answer(result_text, parse_mode="HTML")


@router.message(Command("demo_sale"))
async def demo_sale_command(message: Message):
    """Демонстрация работы с сообщениями о продаже"""
    demo_text = (
        "🎯 <b>Демонстрация работы с сообщениями о продаже</b>\n\n"
        "📱 <b>Как использовать:</b>\n\n"
        "1️⃣ Перешлите сообщение о продаже из любого из поддерживаемых маркетов:\n"
        "   • 🏪 <b>Tonnel</b> - сообщения о продаже подарков\n"
        "   • 🏪 <b>Portals</b> - уведомления о покупке подарков\n"
        "   • 🏪 <b>MRKT</b> - сообщения о продаже активов\n\n"
        "2️⃣ Бот автоматически:\n"
        "   • Распарсит сообщение и извлечет данные\n"
        "   • Найдет актив в базе данных\n"
        "   • Если позиция есть - закроет её и пересчитает PnL\n"
        "   • Если позиции нет - спросит цену покупки\n\n"
        "💡 <b>Поддерживаемые форматы:</b>\n"
        "• Tonnel: \"🎉 Gift Sold! 🎉 Your gift has been sold... for X TON\"\n"
        "• Portals: \"🛒 Your premarket gift has been purchased! Price: X TON\"\n"
        "• MRKT: \"💸Ваш [Asset] #XXX продан за X.X TON\"\n\n"
        "🔄 <b>Попробуйте переслать сообщение о продаже!</b>"
    )
    
    await message.answer(demo_text, parse_mode="HTML")


@router.message(Command("test_forward"))
async def test_forward_command(message: Message):
    """Команда для тестирования пересланных сообщений"""
    test_text = (
        "🧪 <b>Тестирование пересланных сообщений</b>\n\n"
        "📱 <b>Как протестировать:</b>\n\n"
        "1️⃣ Перешлите любое сообщение из любого чата\n"
        "2️⃣ Бот должен ответить с отладочной информацией\n"
        "3️⃣ Если это сообщение о продаже - бот его обработает\n"
        "4️⃣ Если нет - бот покажет поддерживаемые форматы\n\n"
        "💡 <b>Примеры сообщений о продаже:</b>\n"
        "• 🎉 Gift Sold! 🎉 Your gift has been sold... for 6 TON\n"
        "• 🛒 Your premarket gift has been purchased! Price: 10 TON\n"
        "• 💸Ваш Stellar Rocket #33307 продан за 1.6 TON\n\n"
        "🔄 <b>Попробуйте переслать сообщение!</b>"
    )
    
    await message.answer(test_text, parse_mode="HTML")


@router.message(F.text == "💰 Продажи")
async def sales_menu_handler(message: Message):
    """Обработчик кнопки меню продаж"""
    menu_text = (
        "💰 <b>Меню работы с продажами</b>\n\n"
        "📱 <b>Доступные действия:</b>\n\n"
        "🔄 <b>Переслать сообщение о продаже</b>\n"
        "   Просто перешлите сообщение из маркета - бот автоматически обработает его\n\n"
        "🧪 <b>Тестировать парсер</b>\n"
        "   Команда /test_sale_parser - показывает как работает парсер\n\n"
        "📖 <b>Демонстрация</b>\n"
        "   Команда /demo_sale - подробное описание работы\n\n"
        "💡 <b>Поддерживаемые маркеты:</b>\n"
        "• 🏪 <b>Tonnel</b> - сообщения о продаже подарков\n"
        "• 🏪 <b>Portals</b> - уведомления о покупке подарков\n"
        "• 🏪 <b>MRKT</b> - сообщения о продаже активов\n\n"
        "🔄 <b>Попробуйте переслать сообщение о продаже!</b>"
    )
    
    await message.answer(menu_text, parse_mode="HTML")


class SaleHandlerStates(StatesGroup):
    """Состояния для обработки продажи"""
    waiting_for_buy_price = State()


@router.message(F.forward_from)
async def handle_forwarded_message(message: Message, state: FSMContext):
    """Обработка пересланного сообщения"""
    try:
        # Логируем пересланное сообщение для диагностики
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"🔍 ОТЛАДКА: Получено пересланное сообщение от пользователя {message.from_user.id}")
        logger.info(f"🔍 ОТЛАДКА: Текст сообщения: {message.text[:200]}...")
        logger.info(f"🔍 ОТЛАДКА: От чата: {message.forward_from_chat.title if message.forward_from_chat else 'Неизвестно'}")
        
        # Проверяем, является ли сообщение сообщением о продаже
        is_sale = SaleMessageParser.is_sale_message(message.text)
        logger.info(f"🔍 ОТЛАДКА: Сообщение определено как продажа: {is_sale}")
        
        if not is_sale:
            logger.info("🔍 ОТЛАДКА: Сообщение не является сообщением о продаже, пропускаем")
            # Отправляем пользователю информацию о том, что сообщение получено, но не распознано
            await message.answer(
                f"🔍 <b>Сообщение получено, но не распознано как продажа</b>\n\n"
                f"📝 <b>Текст:</b> {message.text[:100]}...\n"
                f"🏪 <b>От чата:</b> {message.forward_from_chat.title if message.forward_from_chat else 'Неизвестно'}\n\n"
                f"💡 <b>Поддерживаемые форматы:</b>\n"
                f"• Tonnel: \"🎉 Gift Sold! 🎉 Your gift has been sold... for X TON\"\n"
                f"• Portals: \"🛒 Your premarket gift has been purchased! Price: X TON\"\n"
                f"• MRKT: \"💸Ваш [Asset] #XXX продан за X.X TON\"\n\n"
                f"🔄 Попробуйте переслать сообщение в одном из этих форматов.",
                parse_mode="HTML"
            )
            return  # Не обрабатываем, если это не сообщение о продаже
        
        # Парсим сообщение о продаже
        sale_data = await SaleMessageParser.parse_sale_message(message.text)
        if not sale_data:
            await message.answer(
                "❌ Не удалось распарсить сообщение о продаже.\n"
                "Убедитесь, что сообщение содержит информацию о продаже позиции."
            )
            return
        
        # Получаем пользователя
        db: Session = next(get_db())
        try:
            user = db.query(User).filter(User.tg_id == str(message.from_user.id)).first()
            if not user:
                await message.answer("❌ Пользователь не найден. Используйте /start")
                return
            
            # Ищем актив по названию подарка, модели и backdrop
            asset = db.query(Asset).filter(
                Asset.is_active == True,
                Asset.gift_name.ilike(f"%{sale_data['gift_name']}%"),
                Asset.gift_model.ilike(f"%{sale_data['gift_model']}%"),
                Asset.gift_background.ilike(f"%{sale_data['gift_backdrop']}%")
            ).first()
            
            if not asset:
                await message.answer(
                    f"❌ Актив '{sale_data['gift_name']}' (модель: {sale_data['gift_model']}, backdrop: {sale_data['gift_backdrop']}) не найден в базе данных.\n"
                    f"Сначала добавьте его в портфель через команду /add"
                )
                return
            
            # Ищем открытую позицию пользователя по этому активу
            position = db.query(Position).filter(
                Position.user_id == user.id,
                Position.asset_id == asset.id,
                Position.is_closed == False
            ).first()
            
            if not position:
                # Позиции нет - спрашиваем цену покупки
                # Конвертируем sale_data в JSON-совместимый формат
                json_safe_sale_data = convert_sale_data_to_json_serializable(sale_data)
                await state.update_data(
                    user_id=user.id,
                    asset_id=asset.id,
                    sale_data=json_safe_sale_data,
                    action='add_position'
                )
                
                await message.answer(
                    f"🎁 <b>Найдена продажа позиции!</b>\n\n"
                    f"📊 <b>Актив:</b> {asset.gift_name}\n"
                    f"🏷️ <b>Модель:</b> {asset.gift_model}\n"
                    f"🖼️ <b>Backdrop:</b> {asset.gift_background}\n"
                    f"💰 <b>Цена продажи:</b> {sale_data['price']} {sale_data['currency']}\n"
                    f"🏪 <b>Маркет:</b> {sale_data['market'].upper()}\n\n"
                    f"❓ У вас нет этой позиции в портфеле.\n"
                    f"Введите цену, по которой вы купили эту позицию:",
                    parse_mode="HTML"
                )
                await state.set_state(SaleHandlerStates.waiting_for_buy_price)
                return
            
            # Позиция найдена - закрываем её
            await close_position_and_calculate_pnl(
                message, db, user, position, asset, sale_data
            )
            
        finally:
            db.close()
            
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Ошибка при обработке пересланного сообщения: {str(e)}", exc_info=True)
        
        await message.answer(
            "❌ Произошла ошибка при обработке сообщения о продаже.\n"
            "Попробуйте еще раз или обратитесь к администратору."
        )


@router.message(SaleHandlerStates.waiting_for_buy_price)
async def process_buy_price_input(message: Message, state: FSMContext):
    """Обработка ввода цены покупки для новой позиции"""
    # Добавляем логирование для диагностики
    import logging
    logger = logging.getLogger(__name__)
    logger.info(f"🔍 ОТЛАДКА: Обработчик цены покупки сработал для пользователя {message.from_user.id}")
    logger.info(f"🔍 ОТЛАДКА: Введенная цена: {message.text}")
    
    try:
        price_text = message.text.strip().replace(',', '.')
        
        try:
            buy_price = Decimal(price_text)
            if buy_price < 0:
                raise ValueError("Цена не может быть отрицательной")
        except (InvalidOperation, ValueError):
            await message.answer("❌ Некорректная цена. Введите положительное число:")
            return
        
        # Получаем данные из состояния
        data = await state.get_data()
        user_id = data['user_id']
        asset_id = data['asset_id']
        sale_data = data['sale_data']
        
        # Создаем позицию и сразу закрываем её
        db: Session = next(get_db())
        try:
            user = db.query(User).filter(User.id == user_id).first()
            asset = db.query(Asset).filter(Asset.id == asset_id).first()
            
            if not user or not asset:
                await message.answer("❌ Ошибка: пользователь или актив не найден")
                await state.clear()
                return
            
            # Создаем позицию
            position = Position(
                user_id=user_id,
                asset_id=asset_id,
                qty=Decimal('1'),  # Предполагаем количество 1
                buy_price=buy_price,
                buy_currency=Currency.TON  # Предполагаем TON как валюту покупки
            )
            
            db.add(position)
            db.flush()  # Получаем ID позиции
            
            # Сразу закрываем позицию
            await close_position_and_calculate_pnl(
                message, db, user, position, asset, sale_data
            )
            
            await state.clear()
            
        finally:
            db.close()
            
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Ошибка при обработке цены покупки: {str(e)}", exc_info=True)
        
        await message.answer(
            "❌ Произошла ошибка при обработке цены покупки.\n"
            "Попробуйте еще раз или используйте /add для добавления позиции вручную."
        )
        await state.clear()


async def close_position_and_calculate_pnl(
    message: Message, 
    db: Session, 
    user: User, 
    position: Position, 
    asset: Asset, 
    sale_data: dict
):
    """Закрывает позицию и пересчитывает PnL пользователя"""
    try:
        # Закрываем позицию
        position.is_closed = True
        position.closed_at = db.query(func.now()).scalar()
        # Конвертируем в Decimal для сохранения в БД (может быть float или Decimal)
        if isinstance(sale_data['price'], (int, float)):
            position.sell_price = Decimal(str(sale_data['price']))
        else:
            position.sell_price = sale_data['price']
        position.sell_currency = Currency(sale_data['currency'])
        
        # Рассчитываем PnL
        buy_price_ton = position.buy_price
        sell_price_ton = position.sell_price
        
        # Конвертируем в базовую валюту пользователя если нужно
        if position.buy_currency != Currency.TON:
            # Здесь должна быть логика конвертации валют
            # Пока используем TON как базовую для расчета
            buy_price_ton = position.buy_price
        
        # Рассчитываем PnL
        pnl = sell_price_ton - buy_price_ton
        position.realized_pnl = pnl
        position.realized_pnl_currency = Currency.TON
        
        # Обновляем общий PnL пользователя
        user.total_realized_pnl += pnl
        user.total_realized_pnl_currency = Currency.TON
        
        db.commit()
        
        # Формируем сообщение об успешном закрытии
        pnl_text = "📈 Прибыль" if pnl > 0 else "📉 Убыток" if pnl < 0 else "📊 Без изменений"
        pnl_emoji = "🟢" if pnl > 0 else "🔴" if pnl < 0 else "⚪"
        
        success_text = (
            f"✅ <b>Позиция успешно закрыта!</b>\n\n"
            f"🎁 <b>Актив:</b> {asset.gift_name}\n"
            f"🏷️ <b>Модель:</b> {asset.gift_model}\n"
            f"🖼️ <b>Backdrop:</b> {asset.gift_background}\n"
            f"💰 <b>Цена покупки:</b> {position.buy_price} {position.buy_currency.value}\n"
            f"💰 <b>Цена продажи:</b> {position.sell_price} {position.sell_currency.value}\n"
            f"📊 <b>PnL:</b> {pnl_emoji} {pnl:.4f} TON ({pnl_text})\n"
            f"🏪 <b>Маркет продажи:</b> {sale_data['market'].upper()}\n\n"
            f"💵 <b>Общий PnL:</b> {user.total_realized_pnl:.4f} TON"
        )
        
        await message.answer(success_text, parse_mode="HTML")
        
    except Exception as e:
        db.rollback()
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Ошибка при закрытии позиции: {str(e)}", exc_info=True)
        
        await message.answer(
            "❌ Произошла ошибка при закрытии позиции.\n"
            "Попробуйте еще раз или обратитесь к администратору."
        )
