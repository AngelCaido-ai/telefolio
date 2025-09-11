"""
Обработчик пересланных сообщений о продаже позиций (версия с БД)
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
from app.database.models import User, Position, Asset, Currency, SaleBatch, SaleBatchItem
from app.bot.keyboards import get_main_menu, get_confirmation_keyboard, get_batch_processing_keyboard, get_start_processing_keyboard, get_batch_confirmation_keyboard, get_batch_input_keyboard, get_remove_from_batch_keyboard
from app.bot.utils.sale_message_parser import SaleMessageParser
from app.bot.utils.telegram_link_parser import parse_telegram_link, is_telegram_nft_link
from config import settings


async def send_long_message(message_or_callback, text: str, parse_mode: str = "HTML", max_length: int = 3500):
    """
    Отправляет длинное сообщение, разбивая его на части если необходимо.
    Сохраняет целостность логических блоков (позиций).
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

# Кэш для сообщений (для удаления после обработки)
USER_BATCH_MESSAGE_IDS: Dict[str, List[int]] = {}
USER_START_PROMPT_MESSAGE_ID: Dict[str, int] = {}
USER_START_PROMPT_SENT: Dict[str, bool] = {}
USER_PROMPT_TASKS: Dict[str, asyncio.Task] = {}

# Ограничение одновременных БД-операций из обработчиков
DB_SEMAPHORE = asyncio.Semaphore(settings.db_max_concurrency)


def build_anchor_text(current_item: SaleBatchItem, index: int, total: int, notice_text: str | None = None) -> str:
    """Формирует текст якорного сообщения для ввода цены покупки."""
    sale_data = current_item.sale_data
    link = sale_data.get('telegram_link')
    sale_price = sale_data.get('price')
    sale_currency = sale_data.get('currency')
    buy_price = current_item.buy_price

    lines = []
    if notice_text:
        lines.append(notice_text)
        lines.append("")
    lines.append(
        f"✍️ Введите цену покупки для позиции: {current_item.asset.gift_name} ({current_item.asset.gift_model}, {current_item.asset.gift_background})"
    )
    if link:
        lines.append(f"🔗 {link}")
    lines.append(f"💰 Цена продажи: {sale_price} {sale_currency}")
    lines.append(f"📝 Текущая цена покупки: {buy_price if buy_price is not None else '—'} TON")
    return "\n".join(lines)


async def get_or_create_batch(db: Session, user_id: int) -> SaleBatch:
    """Получает активный пакет пользователя или создает новый"""
    import logging
    logger = logging.getLogger(__name__)
    
    try:
        logger.info(f"Ищем активный пакет для пользователя: {user_id}")
        batch = db.query(SaleBatch).filter(
            SaleBatch.user_id == user_id,
            SaleBatch.status == "pending"
        ).first()
        
        if not batch:
            logger.info("Активный пакет не найден, создаем новый")
            batch = SaleBatch(user_id=user_id, status="pending")
            db.add(batch)
            logger.info("Пакет добавлен в сессию, выполняем flush")
            db.flush()
            logger.info(f"Пакет создан с ID: {batch.id}")
        else:
            logger.info(f"Найден существующий пакет с ID: {batch.id}")
        
        return batch
        
    except Exception as e:
        logger.error(f"Ошибка в get_or_create_batch: {e}")
        import traceback
        logger.error(f"Трассировка: {traceback.format_exc()}")
        raise


async def add_sale_to_batch(db: Session, batch: SaleBatch, asset: Asset, sale_data: dict) -> SaleBatchItem:
    """Добавляет продажу в пакет"""
    import logging
    logger = logging.getLogger(__name__)
    
    try:
        logger.info(f"Добавляем продажу в пакет: batch_id={batch.id}, asset_id={asset.id}")
        logger.info(f"Данные продажи: {sale_data}")
        
        # Проверяем дубликаты по telegram_link
        if sale_data.get('telegram_link'):
            logger.info(f"Проверяем дубликаты по ссылке: {sale_data['telegram_link']}")
            from sqlalchemy import text
            existing = db.query(SaleBatchItem).filter(
                SaleBatchItem.batch_id == batch.id,
                text("sale_data->>'telegram_link'") == sale_data['telegram_link']
            ).first()
            if existing:
                logger.info(f"Найден дубликат: item_id={existing.id}")
                return existing
        
        logger.info("Создаем новый элемент пакета")
        item = SaleBatchItem(
            batch_id=batch.id,
            asset_id=asset.id,
            sale_data=sale_data,
            status="pending"
        )
        db.add(item)
        logger.info("Элемент добавлен в сессию, выполняем flush")
        db.flush()
        logger.info(f"Элемент создан с ID: {item.id}")
        return item
        
    except Exception as e:
        logger.error(f"Ошибка в add_sale_to_batch: {e}")
        import traceback
        logger.error(f"Трассировка: {traceback.format_exc()}")
        raise


async def find_first_unfilled_item(db: Session, batch_id: int) -> SaleBatchItem | None:
    """Находит первый элемент пакета без указанной цены покупки"""
    return db.query(SaleBatchItem).filter(
        SaleBatchItem.batch_id == batch_id,
        SaleBatchItem.buy_price.is_(None)
    ).order_by(SaleBatchItem.created_at).first()


def convert_sale_data_to_json_serializable(sale_data: dict) -> dict:
    """Конвертирует sale_data в JSON-совместимый формат"""
    return {
        'market': sale_data['market'],
        'price': float(sale_data['price']) if isinstance(sale_data['price'], (Decimal, str)) else sale_data['price'],
        'currency': sale_data['currency'],
        'gift_name': sale_data['gift_name'],
        'gift_model': sale_data['gift_model'],
        'gift_backdrop': sale_data['gift_backdrop'],
        'gift_number': sale_data['gift_number'],
        'telegram_link': sale_data['telegram_link']
    }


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
            return
        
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
                    json_safe_sale_data = convert_sale_data_to_json_serializable(sale_data)

                    # Получаем или создаем пакет
                    batch = await get_or_create_batch(db, user.id)
                    
                    # Добавляем продажу в пакет
                    try:
                        logger.info(f"Начинаем добавление продажи в пакет для пользователя {user.id}")
                        batch_item = await add_sale_to_batch(db, batch, asset, json_safe_sale_data)
                        logger.info("Продажа добавлена в пакет, выполняем commit")
                        db.commit()
                        logger.info("Commit выполнен успешно")
                    except Exception as e:
                        db.rollback()
                        logger.error(f"Ошибка при добавлении в пакет: {e}")
                        import traceback
                        logger.error(f"Трассировка ошибки: {traceback.format_exc()}")
                        await message.answer(
                            f"❌ <b>Ошибка при добавлении в пакет</b>\n\n"
                            f"Детали ошибки: {str(e)[:200]}\n\n"
                            f"Попробуйте еще раз или обратитесь к администратору."
                        )
                        return

                    # Получаем общее количество элементов в пакете
                    total_items = db.query(SaleBatchItem).filter(SaleBatchItem.batch_id == batch.id).count()

                    # Показываем информацию о добавленной продаже + ссылку для превью
                    preview_link = json_safe_sale_data.get('telegram_link')
                    text_lines = [
                        f"🎁 <b>Продажа добавлена в пакет!</b>",
                        "",
                        f"📊 <b>Актив:</b> {asset.gift_name}",
                        f"🏷️ <b>Модель:</b> {asset.gift_model}",
                        f"🖼️ <b>Backdrop:</b> {asset.gift_background}",
                        f"💰 <b>Цена продажи:</b> {sale_data['price']} {sale_data['currency']}",
                        f"🏪 <b>Маркет:</b> {sale_data['market'].upper()}",
                        "",
                        f"📦 <b>В пакете:</b> {total_items} продаж",
                    ]
                    if preview_link:
                        text_lines.append("")
                        text_lines.append(preview_link)
                    
                    sent_info = await message.answer(
                        "\n".join(text_lines),
                        parse_mode="HTML",
                        reply_markup=get_remove_from_batch_keyboard(batch_item.id)
                    )
                    
                    # Запомним id сообщения для последующего удаления
                    tg_key = str(message.from_user.id)
                    msg_list = USER_BATCH_MESSAGE_IDS.get(tg_key) or []
                    msg_list.append(sent_info.message_id)
                    USER_BATCH_MESSAGE_IDS[tg_key] = msg_list

                    # Отложенно показываем приглашение начать обработку
                    if not USER_START_PROMPT_SENT.get(tg_key, False):
                        prev_task = USER_PROMPT_TASKS.get(tg_key)
                        if prev_task and not prev_task.done():
                            prev_task.cancel()

                        async def delayed_prompt():
                            try:
                                await asyncio.sleep(1.5)
                                if USER_START_PROMPT_SENT.get(tg_key, False):
                                    return
                                sent_prompt = await message.answer(
                                    "🚀 <b>Готовы начать ввод данных?</b>\n\n"
                                    "Нажмите 'Начать обработку' для пошагового ввода информации по каждой позиции.",
                                    parse_mode="HTML",
                                    reply_markup=get_start_processing_keyboard()
                                )
                                USER_START_PROMPT_SENT[tg_key] = True
                                USER_START_PROMPT_MESSAGE_ID[tg_key] = sent_prompt.message_id
                                await state.update_data(start_prompt_sent=True)
                            except asyncio.CancelledError:
                                return

                        USER_PROMPT_TASKS[tg_key] = asyncio.create_task(delayed_prompt())

                    return
                else:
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
        # Конвертируем в Decimal для сохранения в БД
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
    """Начать обработку пакета"""
    async with DB_SEMAPHORE:
        db: Session = next(get_db())
        try:
            user = db.query(User).filter(User.tg_id == str(callback.from_user.id)).first()
            if not user:
                await callback.message.answer("❌ Пользователь не найден. Используйте /start")
                await callback.answer()
                return
            
            # Получаем активный пакет
            batch = db.query(SaleBatch).filter(
                SaleBatch.user_id == user.id,
                SaleBatch.status == "pending"
            ).first()
            
            if not batch:
                await callback.message.answer("📦 Пакет пуст. Перешлите сообщения о продажах.")
                await callback.answer()
                return
            
            # Находим первый незаполненный элемент
            first_item = await find_first_unfilled_item(db, batch.id)
            if not first_item:
                await callback.message.answer("✅ Все позиции в пакете уже заполнены!")
                await callback.answer()
                return
            
            # Обновляем статус пакета
            batch.status = "processing"
            db.commit()
            
            # Сохраняем данные в FSM
            await state.update_data(
                batch_id=batch.id,
                current_item_id=first_item.id,
                user_id=user.id
            )
            
            # Показываем первый элемент для заполнения
            total_items = db.query(SaleBatchItem).filter(SaleBatchItem.batch_id == batch.id).count()
            text = build_anchor_text(first_item, 0, total_items)
            
            try:
                await callback.message.edit_text(
                    text,
                    reply_markup=get_batch_input_keyboard(
                        current_index=0,
                        total=total_items,
                        has_link=bool(first_item.sale_data.get('telegram_link'))
                    )
                )
            except Exception:
                sent = await callback.message.answer(
                    text,
                    reply_markup=get_batch_input_keyboard(
                        current_index=0,
                        total=total_items,
                        has_link=bool(first_item.sale_data.get('telegram_link'))
                    )
                )
                await state.update_data(anchor_message_id=sent.message_id, anchor_chat_id=sent.chat.id)
            else:
                await state.update_data(anchor_message_id=callback.message.message_id, anchor_chat_id=callback.message.chat.id)
            
            await state.set_state(SaleHandlerStates.waiting_for_buy_price)
            await callback.answer()
            
        finally:
            db.close()


@router.callback_query(F.data == "cancel_batch_processing")
async def on_cancel_batch(callback: CallbackQuery, state: FSMContext):
    """Отменить обработку пакета"""
    async with DB_SEMAPHORE:
        db: Session = next(get_db())
        try:
            user = db.query(User).filter(User.tg_id == str(callback.from_user.id)).first()
            if not user:
                await callback.message.answer("❌ Пользователь не найден. Используйте /start")
                await callback.answer()
                return
            
            # Отменяем активный пакет
            batch = db.query(SaleBatch).filter(
                SaleBatch.user_id == user.id,
                SaleBatch.status.in_(["pending", "processing"])
            ).first()
            
            if batch:
                batch.status = "cancelled"
                batch.completed_at = db.query(func.now()).scalar()
                db.commit()
            
            # Очищаем кэш сообщений
            tg_key = str(callback.from_user.id)
            USER_START_PROMPT_SENT.pop(tg_key, None)
            task = USER_PROMPT_TASKS.pop(tg_key, None)
            if task and not task.done():
                task.cancel()
            
            # Удаляем сообщения
            data = await state.get_data()
            msg_ids = USER_BATCH_MESSAGE_IDS.pop(tg_key, [])
            for mid in msg_ids:
                try:
                    await callback.message.bot.delete_message(callback.message.chat.id, mid)
                except Exception:
                    pass
            
            # Удаляем якорное сообщение
            try:
                anchor_chat_id = data.get('anchor_chat_id')
                anchor_message_id = data.get('anchor_message_id')
                if anchor_chat_id and anchor_message_id:
                    await callback.message.bot.delete_message(anchor_chat_id, anchor_message_id)
            except Exception:
                pass
            
            # Удаляем промпт
            try:
                start_prompt_id = USER_START_PROMPT_MESSAGE_ID.pop(tg_key, None)
                if start_prompt_id:
                    await callback.message.bot.delete_message(callback.message.chat.id, start_prompt_id)
            except Exception:
                pass
            
            await state.clear()
            await callback.message.answer("❌ Пакетная обработка отменена.")
            await callback.answer()
            
        finally:
            db.close()


@router.message(SaleHandlerStates.waiting_for_buy_price)
async def process_buy_price_input(message: Message, state: FSMContext):
    """Обработка ввода цены покупки"""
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
        batch_id = data.get('batch_id')
        current_item_id = data.get('current_item_id')
        
        if not batch_id or not current_item_id:
            await message.answer("❌ Ошибка состояния. Попробуйте еще раз.")
            await state.clear()
            return

        async with DB_SEMAPHORE:
            db: Session = next(get_db())
            try:
                # Обновляем цену покупки для текущего элемента
                item = db.query(SaleBatchItem).filter(SaleBatchItem.id == current_item_id).first()
                if not item:
                    await message.answer("❌ Элемент пакета не найден.")
                    await state.clear()
                    return
                
                item.buy_price = buy_price
                item.status = "processing"
                db.commit()
                
                # Ищем следующий незаполненный элемент
                next_item = await find_first_unfilled_item(db, batch_id)
                
                if next_item:
                    # Есть еще элементы для заполнения
                    total_items = db.query(SaleBatchItem).filter(SaleBatchItem.batch_id == batch_id).count()
                    text = build_anchor_text(
                        next_item, 
                        0,  # индекс будет пересчитан
                        total_items, 
                        "✅ Цена покупки сохранена. Перехожу к следующей позиции..."
                    )
                    
                    await state.update_data(current_item_id=next_item.id)
                    
                    # Обновляем якорное сообщение
                    anchor_chat_id = data.get('anchor_chat_id')
                    anchor_message_id = data.get('anchor_message_id')
                    if anchor_chat_id and anchor_message_id:
                        try:
                            await message.bot.edit_message_text(
                                text=text,
                                chat_id=anchor_chat_id,
                                message_id=anchor_message_id,
                                reply_markup=get_batch_input_keyboard(
                                    current_index=0,  # будет пересчитан
                                    total=total_items,
                                    has_link=bool(next_item.sale_data.get('telegram_link'))
                                )
                            )
                        except Exception:
                            # fallback: отправим новое
                            sent = await message.answer(
                                text,
                                reply_markup=get_batch_input_keyboard(
                                    current_index=0,
                                    total=total_items,
                                    has_link=bool(next_item.sale_data.get('telegram_link'))
                                )
                            )
                            await state.update_data(anchor_message_id=sent.message_id, anchor_chat_id=sent.chat.id)
                    else:
                        sent = await message.answer(
                            text,
                            reply_markup=get_batch_input_keyboard(
                                current_index=0,
                                total=total_items,
                                has_link=bool(next_item.sale_data.get('telegram_link'))
                            )
                        )
                        await state.update_data(anchor_message_id=sent.message_id, anchor_chat_id=sent.chat.id)
                else:
                    # Все элементы заполнены - показываем резюме
                    await show_batch_summary(message, state, db, batch_id)
                    
            finally:
                db.close()
                
    except Exception as e:
        logger.error(f"Ошибка в обработчике цены покупки: {e}", exc_info=True)
        await message.answer("❌ Ошибка при обработке цены. Попробуйте еще раз.")


async def show_batch_summary(message: Message, state: FSMContext, db: Session, batch_id: int):
    """Показывает резюме пакета и запрашивает подтверждение"""
    # Получаем все элементы пакета
    items = db.query(SaleBatchItem).filter(SaleBatchItem.batch_id == batch_id).all()
    
    summary_lines = ["📦 <b>Резюме пакета</b>\n"]
    for idx, item in enumerate(items, start=1):
        sale_data = item.sale_data
        summary_lines.append(
            f"#{idx} — {item.asset.gift_name} / {item.asset.gift_model} / {item.asset.gift_background}\n"
            f"   Продажа: {sale_data.get('price')} {sale_data.get('currency')} | Покупка: {item.buy_price} TON\n"
        )
    
    # Отправляем резюме
    full_message = "\n".join(summary_lines)
    await send_long_message(message, full_message)
    await message.answer("✅ Подтвердите обработку всех позиций или отмените.", reply_markup=get_batch_confirmation_keyboard())
    await state.set_state(SaleHandlerStates.waiting_for_batch_confirmation)


@router.callback_query(F.data == "confirm_all_sales")
async def on_confirm_all_sales(callback: CallbackQuery, state: FSMContext):
    """Подтвердить обработку всех продаж в пакете"""
    from decimal import Decimal
    import logging
    logger = logging.getLogger(__name__)

    data = await state.get_data()
    batch_id = data.get('batch_id')
    
    if not batch_id:
        await callback.message.answer("❌ Пакет не найден.")
        await callback.answer()
        return

    async with DB_SEMAPHORE:
        db: Session = next(get_db())
        try:
            with db.begin():
                user = db.query(User).filter(User.tg_id == str(callback.from_user.id)).with_for_update().first()
                if not user:
                    await callback.message.answer("❌ Пользователь не найден. Используйте /start")
                    await callback.answer()
                    return

                # Получаем пакет и его элементы
                batch = db.query(SaleBatch).filter(SaleBatch.id == batch_id).first()
                if not batch:
                    await callback.message.answer("❌ Пакет не найден.")
                    await callback.answer()
                    return
                
                items = db.query(SaleBatchItem).filter(SaleBatchItem.batch_id == batch_id).all()
                
                successes = 0
                failures = 0
                total_pnl_increment = Decimal('0')
                summary_lines = ["📦 <b>Результаты пакетной обработки</b>\n"]

                for idx, item in enumerate(items, start=1):
                    try:
                        # Создаем или находим позицию
                        position = db.query(Position).filter(
                            Position.user_id == user.id,
                            Position.asset_id == item.asset_id,
                            Position.is_closed == False
                        ).first()
                        
                        if position is None:
                            if item.buy_price <= 0:
                                failures += 1
                                summary_lines.append(f"#{idx} — не указана корректная цена покупки")
                                continue
                            position = Position(
                                user_id=user.id,
                                asset_id=item.asset_id,
                                qty=Decimal('1'),
                                buy_price=item.buy_price,
                                buy_currency=Currency.TON,
                                is_closed=False
                            )
                            db.add(position)

                        # Закрываем позицию
                        sale_data = item.sale_data
                        sell_price = Decimal(str(sale_data.get('price')))
                        sell_currency = Currency(sale_data.get('currency', Currency.TON.value))

                        position.is_closed = True
                        position.closed_at = db.query(func.now()).scalar()
                        position.sell_price = sell_price
                        position.sell_currency = sell_currency

                        pnl = position.sell_price - position.buy_price
                        position.realized_pnl = pnl
                        position.realized_pnl_currency = Currency.TON

                        total_pnl_increment += pnl
                        successes += 1

                        pnl_text = "📈 Прибыль" if pnl > 0 else "📉 Убыток" if pnl < 0 else "📊 Без изменений"
                        summary_lines.append(
                            f"#{idx} — {item.asset.gift_name} / {item.asset.gift_model} / {item.asset.gift_background}: PnL {pnl:.4f} TON ({pnl_text})"
                        )
                        
                        # Обновляем статус элемента
                        item.status = "completed"
                        
                    except Exception:
                        logger.exception("Batch sale item failed")
                        failures += 1
                        continue

                # Обновляем общий PnL пользователя
                if user.total_realized_pnl is None:
                    user.total_realized_pnl = Decimal('0')
                user.total_realized_pnl += total_pnl_increment
                user.total_realized_pnl_currency = Currency.TON
                
                # Завершаем пакет
                batch.status = "completed"
                batch.completed_at = db.query(func.now()).scalar()

            # Очистка после успешного коммита
            tg_key = str(callback.from_user.id)
            USER_BATCH_MESSAGE_IDS.pop(tg_key, None)
            USER_START_PROMPT_SENT.pop(tg_key, None)
            start_prompt_id = USER_START_PROMPT_MESSAGE_ID.pop(tg_key, None)
            if start_prompt_id:
                try:
                    await callback.message.bot.delete_message(callback.message.chat.id, start_prompt_id)
                except Exception:
                    pass
            
            await state.clear()

            summary_lines.append(f"\n✅ Успешно: {successes} | ❌ Ошибок: {failures}")
            
            # Отправляем результаты
            full_message = "\n".join(summary_lines)
            await send_long_message(callback.message, full_message)
            
        finally:
            db.close()
    await callback.answer()

