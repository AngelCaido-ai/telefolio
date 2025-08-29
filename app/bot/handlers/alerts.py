"""
Обработчики для алертов в Telegram боте
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import default_state
from sqlalchemy.orm import Session
from decimal import Decimal, InvalidOperation
import logging

from app.database.base import SessionLocal
from app.database.models import User, Alert, Asset, AlertRuleType, Currency
from app.bot.states import CreateAlertStates
from app.bot.keyboards import (
    get_alert_actions_keyboard,
    get_alert_rule_keyboard,
    get_currency_keyboard,
    get_confirmation_keyboard,
    get_alert_management_keyboard,
    get_auto_delete_keyboard,
    get_alert_creation_method_keyboard
)
from app.api.schemas import AlertCreateByAsset
from app.core.portfolio import PortfolioCalculator
from app.bot.utils.telegram_link_parser import parse_telegram_link, is_telegram_nft_link

logger = logging.getLogger(__name__)
router = Router()


@router.message(F.text == "🔔 Алерты")
async def alerts_menu(message: Message):
    """Главное меню алертов"""
    await message.answer(
        "🔔 <b>Управление алертами</b>\n\n"
        "Здесь вы можете создавать алерты для отслеживания изменений цен на активы.\n\n"
        "Выберите действие:",
        reply_markup=get_alert_actions_keyboard(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "create_alert")
async def start_create_alert(callback: CallbackQuery, state: FSMContext):
    """Начать создание алерта"""
    await callback.message.edit_text(
        "🎁 <b>Создание алерта</b>\n\n"
        "Выберите способ создания алерта:\n\n"
        "🔗 <b>По ссылке</b> - отправьте ссылку на подарок в Telegram\n"
        "✏️ <b>Вручную</b> - введите параметры подарка вручную",
        reply_markup=get_alert_creation_method_keyboard(),
        parse_mode="HTML"
    )
    await state.set_state(CreateAlertStates.waiting_for_creation_method)
    await callback.answer()


@router.callback_query(F.data == "alert_create_by_link", StateFilter(CreateAlertStates.waiting_for_creation_method))
async def start_create_alert_by_link(callback: CallbackQuery, state: FSMContext):
    """Начать создание алерта по ссылке"""
    await callback.message.edit_text(
        "🔗 <b>Создание алерта по ссылке</b>\n\n"
        "Отправьте ссылку на подарок в Telegram.\n\n"
        "Пример: <code>https://t.me/nft/SnoopDogg-550955</code>\n\n"
        "Бот автоматически извлечет информацию о подарке из ссылки.",
        parse_mode="HTML"
    )
    await state.set_state(CreateAlertStates.waiting_for_telegram_link)
    await callback.answer()


@router.callback_query(F.data == "alert_create_manual", StateFilter(CreateAlertStates.waiting_for_creation_method))
async def start_create_alert_manual(callback: CallbackQuery, state: FSMContext):
    """Начать создание алерта вручную"""
    await callback.message.edit_text(
        "✏️ <b>Создание алерта вручную</b>\n\n"
        "Укажите параметры актива для отслеживания:\n\n"
        "1️⃣ <b>Название коллекции</b> (например: Snoop Dogg)\n"
        "2️⃣ <b>Модель подарка</b> (например: Backdrop)\n"
        "3️⃣ <b>Фон подарка</b> (например: Gold) - опционально\n\n"
        "Отправьте название коллекции:",
        parse_mode="HTML"
    )
    await state.set_state(CreateAlertStates.waiting_for_asset)
    await callback.answer()


@router.message(StateFilter(CreateAlertStates.waiting_for_telegram_link))
async def process_telegram_link(message: Message, state: FSMContext):
    """Обработка ссылки на Telegram подарок"""
    link = message.text.strip()
    
    # Проверяем, является ли это ссылкой на Telegram NFT
    if not is_telegram_nft_link(link):
        await message.answer(
            "❌ Неверный формат ссылки.\n\n"
            "Отправьте ссылку на подарок в формате:\n"
            "<code>https://t.me/nft/CollectionName-ID</code>\n\n"
            "Пример: <code>https://t.me/nft/SnoopDogg-550955</code>",
            parse_mode="HTML"
        )
        return
    
    # Показываем, что обрабатываем ссылку
    processing_msg = await message.answer("🔄 Обрабатываю ссылку...")
    
    try:
        # Парсим ссылку
        nft_data = await parse_telegram_link(link)
        
        if not nft_data:
            await processing_msg.edit_text(
                "❌ Не удалось обработать ссылку.\n\n"
                "Попробуйте другую ссылку или создайте алерт вручную."
            )
            return
        
        # Сохраняем данные в состоянии
        await state.update_data(
            gift_name=nft_data.get('collection_name'),
            gift_model=nft_data.get('model'),
            gift_background=nft_data.get('backdrop'),
            nft_data=nft_data
        )
        
        # Формируем информацию о подарке
        asset_name = " ".join(filter(None, [
            nft_data.get('collection_name'),
            nft_data.get('model'),
            nft_data.get('backdrop')
        ]))
        
        # Удаляем сообщение об обработке
        await processing_msg.delete()
        
        # Показываем найденную информацию
        info_text = f"✅ <b>Найден подарок:</b> {asset_name}\n\n"
        
        if nft_data.get('model'):
            info_text += f"🎨 <b>Модель:</b> {nft_data['model']}\n"
        if nft_data.get('backdrop'):
            info_text += f"🖼️ <b>Фон:</b> {nft_data['backdrop']}\n"
        if nft_data.get('symbol'):
            info_text += f"🎵 <b>Символ:</b> {nft_data['symbol']}\n"
        
        info_text += "\nТеперь выберите тип алерта:"
        
        await message.answer(
            info_text,
            reply_markup=get_alert_rule_keyboard(),
            parse_mode="HTML"
        )
        await state.set_state(CreateAlertStates.waiting_for_rule_type)
        
    except Exception as e:
        logger.error(f"Ошибка обработки ссылки {link}: {e}")
        await processing_msg.edit_text(
            "❌ Ошибка при обработке ссылки.\n\n"
            "Попробуйте другую ссылку или создайте алерт вручную."
        )


@router.message(StateFilter(CreateAlertStates.waiting_for_asset))
async def process_asset_info(message: Message, state: FSMContext):
    """Обработка информации об активе"""
    text = message.text.strip()
    
    # Парсим информацию об активе
    parts = text.split()
    if len(parts) < 2:
        await message.answer(
            "❌ Неверный формат. Укажите как минимум название коллекции и модель.\n\n"
            "Пример: <code>Snoop Dogg Backdrop</code>",
            parse_mode="HTML"
        )
        return
    
    gift_name = parts[0]
    gift_model = parts[1] if len(parts) > 1 else None
    gift_background = parts[2] if len(parts) > 2 else None
    
    # Сохраняем данные в состоянии
    await state.update_data(
        gift_name=gift_name,
        gift_model=gift_model,
        gift_background=gift_background
    )
    
    # Показываем выбранный актив
    asset_name = " ".join(filter(None, [gift_name, gift_model, gift_background]))
    
    await message.answer(
        f"✅ <b>Выбранный актив:</b> {asset_name}\n\n"
        "Теперь выберите тип алерта:",
        reply_markup=get_alert_rule_keyboard(),
        parse_mode="HTML"
    )
    await state.set_state(CreateAlertStates.waiting_for_rule_type)


@router.callback_query(F.data.startswith("alert_rule_"), StateFilter(CreateAlertStates.waiting_for_rule_type))
async def process_rule_type(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора типа правила алерта"""
    rule_type_str = callback.data.replace("alert_rule_", "")
    
    try:
        rule_type = AlertRuleType(rule_type_str)
    except ValueError:
        await callback.answer("❌ Неверный тип правила", show_alert=True)
        return
    
    # Сохраняем строковое значение enum для сериализации в Redis
    await state.update_data(rule_type=rule_type.value)
    
    # Определяем текст для ввода порога
    if rule_type in [AlertRuleType.PRICE_GT, AlertRuleType.PRICE_LT]:
        threshold_text = "Введите пороговое значение цены:"
        example_text = "Пример: <code>100</code> (для цены 100 STARS)"
    elif rule_type in [AlertRuleType.PRICE_GT_PCT, AlertRuleType.PRICE_LT_PCT]:
        threshold_text = "Введите процент изменения:"
        example_text = "Пример: <code>10</code> (для изменения на 10%)"
    else:  # CHANGE_PCT_24H
        threshold_text = "Введите минимальное изменение за 24 часа в процентах:"
        example_text = "Пример: <code>5</code> (для изменения более 5%)"
    
    await callback.message.edit_text(
        f"📊 <b>Тип алерта:</b> {get_rule_type_description(rule_type)}\n\n"
        f"{threshold_text}\n\n"
        f"{example_text}",
        parse_mode="HTML"
    )
    await state.set_state(CreateAlertStates.waiting_for_threshold)
    await callback.answer()


@router.message(StateFilter(CreateAlertStates.waiting_for_threshold))
async def process_threshold(message: Message, state: FSMContext):
    """Обработка ввода порогового значения"""
    try:
        threshold = Decimal(message.text.strip())
        if threshold <= 0:
            raise ValueError("Значение должно быть положительным")
    except (InvalidOperation, ValueError):
        await message.answer(
            "❌ Неверное значение. Введите положительное число.\n\n"
            "Пример: <code>100</code> или <code>10.5</code>",
            parse_mode="HTML"
        )
        return
    
    # Сохраняем строковое значение Decimal для сериализации в Redis
    await state.update_data(threshold=str(threshold))
    
    await message.answer(
        "💰 Выберите валюту для алерта:",
        reply_markup=get_currency_keyboard(prefix="alert_currency")
    )
    await state.set_state(CreateAlertStates.waiting_for_currency)


@router.callback_query(F.data.startswith("alert_currency_"), StateFilter(CreateAlertStates.waiting_for_currency))
async def process_currency(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора валюты"""
    currency_str = callback.data.replace("alert_currency_", "")
    
    try:
        currency = Currency(currency_str)
    except ValueError:
        await callback.answer("❌ Неверная валюта", show_alert=True)
        return
    
    # Сохраняем строковое значение enum для сериализации в Redis
    await state.update_data(currency=currency.value)
    
    await callback.message.edit_text(
        "🗑️ <b>Автоматическое удаление</b>\n\n"
        "Хотите ли вы, чтобы алерт автоматически удалялся после первого срабатывания?\n\n"
        "• <b>Да</b> - алерт будет удален после срабатывания\n"
        "• <b>Нет</b> - алерт останется активным и может срабатывать повторно",
        reply_markup=get_auto_delete_keyboard(),
        parse_mode="HTML"
    )
    await state.set_state(CreateAlertStates.waiting_for_auto_delete)
    await callback.answer()


@router.callback_query(F.data.startswith("auto_delete_"), StateFilter(CreateAlertStates.waiting_for_auto_delete))
async def process_auto_delete(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора автоматического удаления"""
    auto_delete = callback.data == "auto_delete_yes"
    await state.update_data(auto_delete_after_trigger=auto_delete)
    
    # Получаем все данные из состояния
    data = await state.get_data()
    
    # Формируем сообщение подтверждения
    asset_name = " ".join(filter(None, [
        data.get("gift_name"),
        data.get("gift_model"),
        data.get("gift_background")
    ]))
    
    rule_type_str = data.get("rule_type")
    threshold_str = data.get("threshold")
    currency_str = data.get("currency")
    auto_delete_text = "Да" if auto_delete else "Нет"
    
    # Преобразуем строки обратно в нужные типы для отображения
    try:
        rule_type = AlertRuleType(rule_type_str)
        currency = Currency(currency_str)
        threshold = Decimal(threshold_str)
    except (ValueError, TypeError, InvalidOperation):
        await callback.answer("❌ Ошибка в данных алерта", show_alert=True)
        return
    
    # Определяем единицу измерения для порога
    if rule_type in [AlertRuleType.PRICE_GT_PCT, AlertRuleType.PRICE_LT_PCT, AlertRuleType.CHANGE_PCT_24H]:
        threshold_unit = "%"
    else:
        threshold_unit = currency.value
    
    confirmation_text = (
        f"🔔 <b>Подтверждение создания алерта</b>\n\n"
        f"🎁 <b>Актив:</b> {asset_name}\n"
        f"📊 <b>Тип:</b> {get_rule_type_description(rule_type)}\n"
        f"📈 <b>Порог:</b> {threshold} {threshold_unit}\n"
        f"🗑️ <b>Автоудаление:</b> {auto_delete_text}\n\n"
        f"Создать алерт?"
    )
    
    await callback.message.edit_text(
        confirmation_text,
        reply_markup=get_confirmation_keyboard("create_alert"),
        parse_mode="HTML"
    )
    await state.set_state(CreateAlertStates.confirmation)
    await callback.answer()


@router.callback_query(F.data == "confirm_create_alert", StateFilter(CreateAlertStates.confirmation))
async def confirm_create_alert(callback: CallbackQuery, state: FSMContext):
    """Подтверждение создания алерта"""
    data = await state.get_data()
    
    # Получаем пользователя
    db: Session = SessionLocal()
    try:
        user = db.query(User).filter(User.tg_id == str(callback.from_user.id)).first()
        if not user:
            await callback.message.edit_text(
                "❌ Пользователь не найден. Используйте /start для регистрации."
            )
            await state.clear()
            return
        
        # Преобразуем строки обратно в нужные типы
        try:
            rule_type = AlertRuleType(data.get("rule_type"))
            currency = Currency(data.get("currency"))
            threshold = Decimal(data.get("threshold"))
        except (ValueError, TypeError, InvalidOperation):
            await callback.message.edit_text(
                "❌ Ошибка в данных алерта. Попробуйте создать алерт заново."
            )
            await state.clear()
            return
        
        # Создаем алерт через API
        alert_data = AlertCreateByAsset(
            gift_name=data.get("gift_name"),
            gift_model=data.get("gift_model"),
            gift_background=data.get("gift_background"),
            rule_type=rule_type,
            threshold=threshold,
            currency=currency,
            user_id=user.id,
            auto_delete_after_trigger=data.get("auto_delete_after_trigger", False)
        )
        
        # Здесь должен быть вызов API для создания алерта
        # Пока создаем напрямую в базе
        asset = db.query(Asset).filter(
            Asset.gift_name == alert_data.gift_name,
            Asset.gift_model == alert_data.gift_model,
            Asset.gift_background == alert_data.gift_background
        ).first()
        
        if not asset:
            # Актив не найден в базе данных
            asset_name = " ".join(filter(None, [
                alert_data.gift_name,
                alert_data.gift_model,
                alert_data.gift_background
            ]))
            
            await callback.message.edit_text(
                f"❌ <b>Актив не найден</b>\n\n"
                f"🎁 <b>Подарок:</b> {asset_name}\n\n"
                f"Указанный подарок не найден в базе данных.\n"
                f"Проверьте правильность названия коллекции, модели и фона.\n\n"
                f"Попробуйте создать алерт заново или добавьте подарок в портфель.",
                parse_mode="HTML"
            )
            await state.clear()
            return
        
        # Получаем текущую цену для процентных алертов
        base_price = None
        base_currency = None
        
        if alert_data.rule_type in [AlertRuleType.PRICE_GT_PCT, AlertRuleType.PRICE_LT_PCT]:
            calculator = PortfolioCalculator(db)
            current_price = await calculator.get_current_price(asset, alert_data.currency)
            if current_price:
                base_price = current_price
                base_currency = alert_data.currency
        
        # Создаем алерт
        alert = Alert(
            user_id=user.id,
            asset_id=asset.id,
            rule_type=alert_data.rule_type,
            threshold=alert_data.threshold,
            currency=alert_data.currency,
            base_price=base_price,
            base_currency=base_currency,
            auto_delete_after_trigger=alert_data.auto_delete_after_trigger
        )
        
        db.add(alert)
        db.commit()
        db.refresh(alert)
        
        auto_delete_text = "Да" if alert_data.auto_delete_after_trigger else "Нет"
        
        # Определяем единицу измерения для порога
        if alert_data.rule_type in [AlertRuleType.PRICE_GT_PCT, AlertRuleType.PRICE_LT_PCT, AlertRuleType.CHANGE_PCT_24H]:
            threshold_unit = "%"
        else:
            threshold_unit = alert_data.currency.value
        
        await callback.message.edit_text(
            "✅ <b>Алерт успешно создан!</b>\n\n"
            f"🎁 <b>Актив:</b> {asset.name}\n"
            f"📊 <b>Тип:</b> {get_rule_type_description(alert_data.rule_type)}\n"
            f"📈 <b>Порог:</b> {alert_data.threshold} {threshold_unit}\n"
            f"🗑️ <b>Автоудаление:</b> {auto_delete_text}\n\n"
            "Вы будете уведомлены при срабатывании алерта.",
            parse_mode="HTML"
        )
        
    except Exception as e:
        logger.error(f"Ошибка создания алерта: {e}")
        await callback.message.edit_text(
            "❌ Ошибка создания алерта. Попробуйте позже."
        )
    finally:
        db.close()
        await state.clear()
    
    await callback.answer()


@router.callback_query(F.data == "cancel_create_alert")
async def cancel_create_alert(callback: CallbackQuery, state: FSMContext):
    """Отмена создания алерта"""
    await callback.message.edit_text(
        "❌ Создание алерта отменено.",
        reply_markup=get_alert_actions_keyboard()
    )
    await state.clear()
    await callback.answer()


@router.callback_query(F.data == "my_alerts")
async def show_my_alerts(callback: CallbackQuery):
    """Показать алерты пользователя"""
    db: Session = SessionLocal()
    try:
        user = db.query(User).filter(User.tg_id == str(callback.from_user.id)).first()
        if not user:
            await callback.message.edit_text(
                "❌ Пользователь не найден. Используйте /start для регистрации."
            )
            return
        
        alerts = db.query(Alert).filter(Alert.user_id == user.id).order_by(Alert.created_at.desc()).all()
        
        if not alerts:
            await callback.message.edit_text(
                "📋 <b>Ваши алерты</b>\n\n"
                "У вас пока нет созданных алертов.\n\n"
                "Создайте первый алерт для отслеживания изменений цен!",
                reply_markup=get_alert_actions_keyboard(),
                parse_mode="HTML"
            )
            return
        
        message_text = "📋 <b>Ваши алерты</b>\n\n"
        
        for i, alert in enumerate(alerts[:10], 1):  # Показываем первые 10
            status_emoji = "🟢" if alert.is_active else "🔴"
            message_text += (
                f"{i}. {status_emoji} <b>{alert.asset.name}</b>\n"
                f"   📊 {get_rule_type_description(alert.rule_type)}\n"
                f"   📈 {alert.threshold} {alert.currency.value}\n"
                f"   🕐 {alert.created_at.strftime('%d.%m.%Y %H:%M')}\n\n"
            )
        
        if len(alerts) > 10:
            message_text += f"... и еще {len(alerts) - 10} алертов"
        
        await callback.message.edit_text(
            message_text,
            reply_markup=get_alert_actions_keyboard(),
            parse_mode="HTML"
        )
        
    except Exception as e:
        logger.error(f"Ошибка получения алертов: {e}")
        await callback.message.edit_text(
            "❌ Ошибка получения алертов. Попробуйте позже."
        )
    finally:
        db.close()
    
    await callback.answer()


def get_rule_type_description(rule_type: AlertRuleType) -> str:
    """Получить описание типа правила алерта"""
    descriptions = {
        AlertRuleType.PRICE_GT: "Цена выше",
        AlertRuleType.PRICE_LT: "Цена ниже",
        AlertRuleType.PRICE_GT_PCT: "Цена выше на %",
        AlertRuleType.PRICE_LT_PCT: "Цена ниже на %",
        AlertRuleType.CHANGE_PCT_24H: "Изменение за 24ч"
    }
    return descriptions.get(rule_type, "Неизвестный тип")
