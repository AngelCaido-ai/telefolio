"""
Обработчик пересланных сообщений о продаже позиций
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy.orm import Session
from decimal import Decimal, InvalidOperation
from sqlalchemy import func
from typing import Dict, List
import asyncio

from app.database.base import get_db
from app.database.models import User, Position, Asset, Currency
from app.bot.keyboards import get_main_menu, get_confirmation_keyboard, get_batch_processing_keyboard, get_start_processing_keyboard, get_batch_confirmation_keyboard
from app.bot.utils.sale_message_parser import SaleMessageParser
from app.bot.utils.telegram_link_parser import parse_telegram_link, is_telegram_nft_link
from config import settings


async def send_long_message(message_or_callback, text: str, parse_mode: str = "HTML", max_length: int = 3500):
    """
    Отправляет длинное сообщение, разбивая его на части если необходимо.
    Сохраняет целостность логических блоков (позиций).
    
    Args:
        message_or_callback: Message или CallbackQuery объект
        text: Текст для отправки
        parse_mode: Режим парсинга (по умолчанию HTML)
        max_length: Максимальная длина одного сообщения
    """
    if len(text) <= max_length:
        await message_or_callback.answer(text, parse_mode=parse_mode)
        return
    
    # Разбиваем на части, сохраняя целостность позиций
    lines = text.split('\n')
    current_message = ""
    i = 0
    
    while i < len(lines):
        line = lines[i]
        
        # Проверяем, не является ли это началом новой позиции
        is_position_start = line.startswith('#') and '—' in line
        
        if is_position_start:
            # Это начало позиции - проверяем, есть ли следующая строка с деталями
            next_line = lines[i + 1] if i + 1 < len(lines) else ""
            is_details_line = next_line.startswith('   ') and ('Продажа:' in next_line or 'Цена продажи:' in next_line)
            
            if is_details_line:
                # Позиция состоит из двух строк - объединяем их
                position_block = line + '\n' + next_line + '\n'
                
                if len(current_message + position_block) > max_length:
                    # Отправляем текущую часть
                    if current_message:
                        await message_or_callback.answer(current_message, parse_mode=parse_mode)
                    current_message = position_block
                else:
                    current_message += position_block
                
                i += 2  # Пропускаем обе строки позиции
            else:
                # Обычная строка, начинающаяся с #
                if len(current_message + line + '\n') > max_length:
                    if current_message:
                        await message_or_callback.answer(current_message, parse_mode=parse_mode)
                    current_message = line + '\n'
                else:
                    current_message += line + '\n'
                i += 1
        else:
            # Обычная строка
            if len(current_message + line + '\n') > max_length:
                if current_message:
                    await message_or_callback.answer(current_message, parse_mode=parse_mode)
                current_message = line + '\n'
            else:
                current_message += line + '\n'
            i += 1
    
    # Отправляем последнюю часть
    if current_message:
        await message_or_callback.answer(current_message, parse_mode=parse_mode)

router = Router()

# Модульный кэш пакета по пользователю (fallback на случай проблем с FSM storage)
USER_BATCHES: Dict[str, List[dict]] = {}
USER_START_PROMPT_SENT: Dict[str, bool] = {}
USER_PROMPT_TASKS: Dict[str, asyncio.Task] = {}

# Ограничение одновременных БД-операций из обработчиков
DB_SEMAPHORE = asyncio.Semaphore(settings.db_max_concurrency)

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
        
        # Проверяем, является ли сообщение сообщением о продаже
        is_sale = SaleMessageParser.is_sale_message(message.text)
        logger.info(f"Сообщение определено как продажа: {is_sale}")
        
        if not is_sale:
            logger.info("Сообщение не является сообщением о продаже, пропускаем")
            return
        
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
        
        'portals_format1': """🛒 Your premarket gift has been purchased!

🎁 Gift: Input Key #3328 (https://t.me/nft/inputkey-3328)
💰 Price: 10 TON
⏰ Transfer deadline: 23.09.2025 11:57

⚠️ Don't forget to transfer the gift on time to avoid penalties!""",
        
        'portals_format2': """💰 Snoop Dogg #126606 (https://t.me/nft/snoopdogg-126606) has been sold
You received: 1.444 TON""",
        
        'portals_format3': """✅ Premarket transfer completed successfully!

🎁 Gift: Moon Pendant #69777 (https://t.me/nft/moonpendant-69777)
💰 You received: 2.85 TON
💰 Collateral returned: 1.5 TON
💰 Total: 4.35 TON

Thank you for completing the transfer on time!""",
        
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
        "• Tonnel: \"🎉 Gift Sold! 🎉 Your gift has been sold in premarket: [Gift] #XXX for X TON\"\n"
        "• Portals: \"🛒 Your premarket gift has been purchased! 🎁 Gift: [Gift] #XXX 💰 Price: X TON\"\n"
        "• Portals: \"💰 [Gift] #XXX has been sold You received: X TON\"\n"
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
        "• 🎉 Gift Sold! 🎉 Your gift has been sold in premarket: Input Key #2002 for 6 TON\n"
        "• 🛒 Your premarket gift has been purchased! 🎁 Gift: Input Key #3328 💰 Price: 10 TON\n"
        "• 💰 Snoop Dogg #126606 has been sold You received: 1.444 TON\n"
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
        "• 🏪 <b>Portals</b> - уведомления о покупке подарков (2 формата)\n"
        "• 🏪 <b>MRKT</b> - сообщения о продаже активов\n\n"
        "🔄 <b>Попробуйте переслать сообщение о продаже!</b>"
    )
    
    await message.answer(menu_text, parse_mode="HTML")


class SaleHandlerStates(StatesGroup):
    """Состояния для обработки продажи"""
    waiting_for_buy_price = State()           # Цена покупки для одной позиции
    waiting_for_quantity = State()            # Количество для позиции
    waiting_for_commission = State()          # Комиссия за покупку
    waiting_for_purchase_date = State()       # Дата покупки
    waiting_for_note = State()                # Заметка к позиции
    batch_processing = State()                # Обработка пакета продаж
    waiting_for_batch_confirmation = State()  # Подтверждение пакета


@router.message(F.forward_from)
async def handle_forwarded_message(message: Message, state: FSMContext):
    """Обработка пересланного сообщения"""
    try:
        # Логируем пересланное сообщение для диагностики
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"Получено пересланное сообщение от пользователя {message.from_user.id}: {message.text[:200]}...")
        
        # Проверяем, является ли сообщение сообщением о продаже
        is_sale = SaleMessageParser.is_sale_message(message.text)
        logger.info(f"Сообщение определено как продажа: {is_sale}")
        
        if not is_sale:
            logger.info("Сообщение не является сообщением о продаже, пропускаем")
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
        
        # Получаем пользователя с ограничением конкурентности
        async with DB_SEMAPHORE:
            db: Session = next(get_db())
            try:
                user = db.query(User).filter(User.tg_id == str(message.from_user.id)).first()
                if not user:
                    await message.answer("❌ Пользователь не найден. Используйте /start")
                    return
                
                # Ищем актив по названию подарка, модели и backdrop
                asset = db.query(Asset).filter(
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
                    # Позиции нет - добавляем в пакет для обработки
                    # Конвертируем sale_data в JSON-совместимый формат
                    json_safe_sale_data = convert_sale_data_to_json_serializable(sale_data)

                    # Убедимся, что находимся в состоянии пакетной обработки до чтения/записи данных
                    current_state_value = await state.get_state()
                    if not current_state_value:
                        await state.set_state(SaleHandlerStates.batch_processing)

                    # Псевдо-лок, чтобы избежать гонок при быстрых пересылках
                    import asyncio
                    for _ in range(10):
                        data_try = await state.get_data()
                        if data_try.get('batch_append_in_progress'):
                            await asyncio.sleep(0.2)
                            continue
                        await state.update_data(batch_append_in_progress=True)
                        break

                    try:
                        # Получаем текущие данные состояния уже в нужном состоянии
                        import logging
                        logger = logging.getLogger(__name__)
                        current_data = await state.get_data()
                        logger.info(f"BATCH DEBUG: before append, items={len(current_data.get('batch_sales', []))}, state={await state.get_state()}")

                        # Используем модульный кэш как источник истины
                        tg_key = str(message.from_user.id)
                        user_cache_list = USER_BATCHES.get(tg_key, [])
                        batch_sales = list(user_cache_list)

                        # Дедупликация по ссылке из телеграма (если доступна)
                        new_link = json_safe_sale_data.get('telegram_link')
                        if new_link:
                            for s in batch_sales:
                                if s.get('sale_data', {}).get('telegram_link') == new_link:
                                    logger.info("BATCH DEBUG: duplicate telegram_link detected, skipping append")
                                    await message.answer("ℹ️ Эта продажа уже есть в пакете. Пропускаю дубликат.")
                                    return

                        # Создаем новую продажу для обработки
                        new_sale = {
                            'asset_id': asset.id,
                            'asset_name': asset.gift_name,
                            'asset_model': asset.gift_model,
                            'asset_background': asset.gift_background,
                            'sale_data': json_safe_sale_data,
                            'buy_price': None,
                            'quantity': None,
                            'commission': None,
                            'purchase_date': None,
                            'note': None,
                            'status': 'pending'  # Статус: pending, processing, completed
                        }

                        # Добавляем в пакет
                        batch_sales.append(new_sale)
                        USER_BATCHES[tg_key] = batch_sales

                        await state.update_data(
                            user_id=user.id,
                            batch_sales=batch_sales,
                            current_sale_index=len(batch_sales) - 1,
                            action='batch_processing'
                        )
                        after_data = await state.get_data()
                        logger.info(f"BATCH DEBUG: after append, items(state)={len(after_data.get('batch_sales', []))}, items(cache)={len(USER_BATCHES.get(tg_key, []))}")

                        # Показываем информацию о добавленной продаже
                        await message.answer(
                            f"🎁 <b>Продажа #{len(batch_sales)} добавлена в пакет!</b>\n\n"
                            f"📊 <b>Актив:</b> {asset.gift_name}\n"
                            f"🏷️ <b>Модель:</b> {asset.gift_model}\n"
                            f"🖼️ <b>Backdrop:</b> {asset.gift_background}\n"
                            f"💰 <b>Цена продажи:</b> {sale_data['price']} {sale_data['currency']}\n"
                            f"🏪 <b>Маркет:</b> {sale_data['market'].upper()}\n\n"
                            f"📦 <b>В пакете:</b> {len(batch_sales)} продаж\n\n"
                            f"💡 <b>Следующие шаги:</b>\n"
                            f"• Переслать еще сообщения о продажах (если есть)\n"
                            f"• Или нажать 'Начать обработку' для ввода данных",
                            parse_mode="HTML",
                            reply_markup=get_batch_processing_keyboard()
                        )

                        # Отложенно показываем приглашение начать обработку, чтобы не вклиниваться между продажами
                        if not USER_START_PROMPT_SENT.get(tg_key, False):
                            # Сбросить предыдущий таймер, если есть
                            prev_task = USER_PROMPT_TASKS.get(tg_key)
                            if prev_task and not prev_task.done():
                                prev_task.cancel()

                            async def delayed_prompt():
                                try:
                                    await asyncio.sleep(1.5)
                                    # повторно проверим флаг и наличие элементов
                                    if USER_START_PROMPT_SENT.get(tg_key, False):
                                        return
                                    if len(USER_BATCHES.get(tg_key, [])) == 0:
                                        return
                                    await message.answer(
                                        "🚀 <b>Готовы начать ввод данных?</b>\n\n"
                                        "Нажмите 'Начать обработку' для пошагового ввода информации по каждой позиции.",
                                        parse_mode="HTML",
                                        reply_markup=get_start_processing_keyboard()
                                    )
                                    USER_START_PROMPT_SENT[tg_key] = True
                                    await state.update_data(start_prompt_sent=True)
                                except asyncio.CancelledError:
                                    return

                            USER_PROMPT_TASKS[tg_key] = asyncio.create_task(delayed_prompt())

                        return
                    finally:
                        await state.update_data(batch_append_in_progress=False)
                else:
                    # Позиция существовала — закрываем её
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
    """Обработка ввода цены покупки. Поддерживает пакетный режим."""
    import logging
    logger = logging.getLogger(__name__)
    try:
        price_text = message.text.strip().replace(',', '.')
        try:
            buy_price = Decimal(price_text)
            if buy_price < 0:
                raise ValueError("Цена не может быть отрицательной")
        except (InvalidOperation, ValueError):
            await message.answer("❌ Некорректная цена. Введите положительное число:")
            return

        data = await state.get_data()
        batch_sales = data.get('batch_sales')
        # Если пакетный режим
        if batch_sales:
            current_index = data.get('current_sale_index', 0)
            if current_index < 0 or current_index >= len(batch_sales):
                await message.answer("❌ Некорректный индекс текущей позиции. Отменяю процесс.")
                await state.update_data(action=None)
                await state.clear()
                return
            # Сохраняем цену покупки в текущую запись пакета (FSM + кэш)
            batch_sales[current_index]['buy_price'] = float(buy_price)
            batch_sales[current_index]['status'] = 'processing'
            await state.update_data(batch_sales=batch_sales)
            tg_key = str(message.from_user.id)
            cache_list = USER_BATCHES.get(tg_key) or []
            if 0 <= current_index < len(cache_list):
                cache_list[current_index]['buy_price'] = float(buy_price)
                cache_list[current_index]['status'] = 'processing'
                USER_BATCHES[tg_key] = cache_list

            await message.answer("✅ Цена покупки сохранена. Перехожу к следующей позиции...")
            next_index = current_index + 1
            # Если еще есть элементы — запросить для следующей
            if next_index < len(batch_sales):
                await state.update_data(current_sale_index=next_index)
                current = batch_sales[next_index]
                await message.answer(
                    f"✍️ Введите цену покупки для позиции: {current['asset_name']} ({current['asset_model']}, {current['asset_background']})"
                )
                # остаемся в этом же состоянии для следующего ввода
                return
            # Иначе — все цены собраны, показать резюме и спросить подтверждение
            summary_lines = ["📦 <b>Резюме пакета</b>\n"]
            for idx, s in enumerate(batch_sales, start=1):
                sd = s.get('sale_data', {})
                summary_lines.append(
                    f"#{idx} — {s['asset_name']} / {s['asset_model']} / {s['asset_background']}\n"
                    f"   Продажа: {sd.get('price')} {sd.get('currency')} | Покупка: {s.get('buy_price')} TON\n"
                )
            
            # Отправляем резюме с сохранением целостности позиций
            full_message = "\n".join(summary_lines)
            await send_long_message(message, full_message)
            await message.answer("✅ Подтвердите обработку всех позиций или отмените.", reply_markup=get_batch_confirmation_keyboard())
            await state.set_state(SaleHandlerStates.waiting_for_batch_confirmation)
            return

        # Одиночный режим (старое поведение)
        user_id = data['user_id']
        asset_id = data['asset_id']
        sale_data = data['sale_data']

        async with DB_SEMAPHORE:
            db: Session = next(get_db())
            try:
                user = db.query(User).filter(User.id == user_id).first()
                asset = db.query(Asset).filter(Asset.id == asset_id).first()
                if not user or not asset:
                    await message.answer("❌ Ошибка: пользователь или актив не найден")
                    await state.clear()
                    return
                position = Position(
                    user_id=user_id,
                    asset_id=asset_id,
                    qty=Decimal('1'),
                    buy_price=buy_price,
                    buy_currency=Currency.TON
                )
                db.add(position)
                db.flush()
                await close_position_and_calculate_pnl(message, db, user, position, asset, sale_data)
                await state.clear()
            finally:
                db.close()
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Ошибка в обработчике цены покупки: {e}", exc_info=True)
        await message.answer("❌ Ошибка при обработке цены. Попробуйте еще раз.")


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
        try:
            if isinstance(sale_data['price'], (int, float)):
                position.sell_price = Decimal(str(sale_data['price']))
            else:
                position.sell_price = sale_data['price']
        except (InvalidOperation, ValueError, TypeError) as e:
            logger.error(f"Некорректная цена продажи в close_position_and_calculate_pnl: {sale_data['price']} (тип: {type(sale_data['price'])}) - {e}")
            raise ValueError(f"Некорректная цена продажи: {sale_data['price']}")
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
        if user.total_realized_pnl is None:
            user.total_realized_pnl = Decimal('0')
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


@router.callback_query(F.data == "start_batch_processing")
async def on_start_batch_processing(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    batch_sales = data.get('batch_sales', [])
    if not batch_sales:
        await callback.message.answer("📦 Пакет пуст. Перешлите сообщения о продажах.")
        await callback.answer()
        return
    await state.update_data(current_sale_index=0)
    await callback.message.answer("🚀 Начинаем обработку пакета. Введите цену покупки для первой позиции:")
    await state.set_state(SaleHandlerStates.waiting_for_buy_price)
    await callback.answer()


@router.callback_query(F.data == "add_more_sales")
async def on_add_more_sales(callback: CallbackQuery):
    await callback.message.answer("↪️ Просто перешлите следующие сообщения о продажах. Они будут добавлены в пакет автоматически.")
    await callback.answer()


@router.callback_query(F.data == "view_batch")
async def on_view_batch(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    tg_key = str(callback.from_user.id)
    batch_sales = USER_BATCHES.get(tg_key) or data.get('batch_sales', [])
    if not batch_sales:
        await callback.message.answer("📦 Пакет пуст.")
        await callback.answer()
        return
    lines = ["📦 <b>Текущий пакет продаж</b>\n"]
    for idx, sale in enumerate(batch_sales, start=1):
        status = sale.get('status', 'pending')
        sale_info = sale.get('sale_data', {})
        lines.append(
            f"#{idx} — {sale.get('asset_name')} / {sale.get('asset_model')} / {sale.get('asset_background')}\n"
            f"   Цена продажи: {sale_info.get('price')} {sale_info.get('currency')} | Статус: {status}\n"
        )
    
    # Отправляем список пакета с сохранением целостности позиций
    full_message = "\n".join(lines)
    await send_long_message(callback.message, full_message)
    await callback.answer()


@router.callback_query(F.data == "cancel_batch_processing")
async def on_cancel_batch(callback: CallbackQuery, state: FSMContext):
    tg_key = str(callback.from_user.id)
    USER_BATCHES.pop(tg_key, None)
    USER_START_PROMPT_SENT.pop(tg_key, None)
    task = USER_PROMPT_TASKS.pop(tg_key, None)
    if task and not task.done():
        task.cancel()
    await state.update_data(batch_sales=[], current_sale_index=None, action=None, start_prompt_sent=False)
    await callback.message.answer("❌ Пакетная обработка отменена.")
    await callback.answer()


@router.callback_query(F.data == "start_data_input")
async def on_start_data_input(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    batch_sales = data.get('batch_sales', [])
    if not batch_sales:
        await callback.message.answer("📦 Пакет пуст. Перешлите сообщения о продажах.")
        await callback.answer()
        return
    await state.update_data(current_sale_index=0)
    current = batch_sales[0]
    await callback.message.answer(
        f"✍️ Введите цену покупки для позиции: {current['asset_name']} ({current['asset_model']}, {current['asset_background']})"
    )
    await state.set_state(SaleHandlerStates.waiting_for_buy_price)
    await callback.answer()


@router.callback_query(F.data == "confirm_all_sales")
async def on_confirm_all_sales(callback: CallbackQuery, state: FSMContext):
    from decimal import Decimal
    import logging
    logger = logging.getLogger(__name__)

    data = await state.get_data()
    tg_key = str(callback.from_user.id)
    batch_sales = USER_BATCHES.get(tg_key) or data.get('batch_sales', [])
    if not batch_sales:
        await callback.message.answer("📦 Пакет пуст. Нечего подтверждать.")
        await callback.answer()
        return

    async with DB_SEMAPHORE:
        db: Session = next(get_db())
        try:
            # Один заход: пользователь, активы, открытые позиции — и один коммит в конце
            with db.begin():
                user = db.query(User).filter(User.tg_id == str(callback.from_user.id)).with_for_update().first()
                if not user:
                    await callback.message.answer("❌ Пользователь не найден. Используйте /start")
                    await callback.answer()
                    return

                asset_ids = [s['asset_id'] for s in batch_sales if s.get('asset_id')]
                assets = db.query(Asset).filter(Asset.id.in_(asset_ids)).all()
                assets_map = {a.id: a for a in assets}

                open_positions = db.query(Position).filter(
                    Position.user_id == user.id,
                    Position.asset_id.in_(asset_ids),
                    Position.is_closed == False
                ).all()
                open_pos_map = {p.asset_id: p for p in open_positions}

                successes = 0
                failures = 0
                total_pnl_increment = Decimal('0')
                summary_lines = ["📦 <b>Результаты пакетной обработки</b>\n"]

                for idx, sale in enumerate(batch_sales, start=1):
                    try:
                        asset_id = sale.get('asset_id')
                        asset = assets_map.get(asset_id)
                        if not asset:
                            failures += 1
                            summary_lines.append(f"#{idx} — актив не найден")
                            continue

                        position = open_pos_map.get(asset_id)
                        
                        # Безопасное преобразование buy_price в Decimal
                        try:
                            buy_price_raw = sale.get('buy_price', '0')
                            if buy_price_raw is None:
                                buy_price_raw = '0'
                            buy_price = Decimal(str(buy_price_raw))
                        except (InvalidOperation, ValueError, TypeError) as e:
                            logger.warning(f"Некорректная цена покупки для позиции #{idx}: {buy_price_raw} (тип: {type(buy_price_raw)}) - {e}")
                            failures += 1
                            summary_lines.append(f"#{idx} — некорректная цена покупки: {buy_price_raw}")
                            continue
                        
                        if position is None:
                            if buy_price <= 0:
                                failures += 1
                                summary_lines.append(f"#{idx} — не указана корректная цена покупки")
                                continue
                            position = Position(
                                user_id=user.id,
                                asset_id=asset_id,
                                qty=Decimal('1'),
                                buy_price=buy_price,
                                buy_currency=Currency.TON,
                                is_closed=False
                            )
                            db.add(position)

                        sale_data = sale.get('sale_data', {})
                        sell_price_raw = sale_data.get('price')
                        sell_currency = sale_data.get('currency', Currency.TON.value)
                        
                        if sell_price_raw is None:
                            failures += 1
                            summary_lines.append(f"#{idx} — нет цены продажи")
                            continue
                        
                        # Безопасное преобразование sell_price в Decimal
                        try:
                            sell_price = Decimal(str(sell_price_raw))
                        except (InvalidOperation, ValueError, TypeError) as e:
                            logger.warning(f"Некорректная цена продажи для позиции #{idx}: {sell_price_raw} (тип: {type(sell_price_raw)}) - {e}")
                            failures += 1
                            summary_lines.append(f"#{idx} — некорректная цена продажи: {sell_price_raw}")
                            continue

                        position.is_closed = True
                        position.closed_at = db.query(func.now()).scalar()
                        position.sell_price = sell_price
                        position.sell_currency = Currency(sell_currency)

                        pnl = position.sell_price - position.buy_price
                        position.realized_pnl = pnl
                        position.realized_pnl_currency = Currency.TON

                        total_pnl_increment += pnl
                        successes += 1

                        pnl_text = "📈 Прибыль" if pnl > 0 else "📉 Убыток" if pnl < 0 else "📊 Без изменений"
                        summary_lines.append(
                            f"#{idx} — {asset.gift_name} / {asset.gift_model} / {asset.gift_background}: PnL {pnl:.4f} TON ({pnl_text})"
                        )
                    except Exception:
                        logger.exception("Batch sale item failed")
                        failures += 1
                        continue

                if user.total_realized_pnl is None:
                    user.total_realized_pnl = Decimal('0')
                user.total_realized_pnl += total_pnl_increment
                user.total_realized_pnl_currency = Currency.TON

            # Очистка после успешного коммита
            USER_BATCHES.pop(tg_key, None)
            USER_START_PROMPT_SENT.pop(tg_key, None)
            await state.update_data(batch_sales=[], current_sale_index=None, action=None, start_prompt_sent=False)
            await state.clear()

            summary_lines.append(f"\n✅ Успешно: {successes} | ❌ Ошибок: {failures}")
            
            # Отправляем результаты с сохранением целостности позиций
            full_message = "\n".join(summary_lines)
            await send_long_message(callback.message, full_message)
        finally:
            db.close()
    await callback.answer()
