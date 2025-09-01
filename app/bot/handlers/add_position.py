"""
Обработчики для добавления позиций в портфель
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy.orm import Session
from decimal import Decimal, InvalidOperation

from app.database.base import get_db
from app.database.models import User, Position, Asset, Currency, AssetType, AssetDomain
from app.bot.keyboards import get_main_menu, get_currency_keyboard, get_confirmation_keyboard, get_gift_name_keyboard, get_gift_model_keyboard, get_gift_background_keyboard, get_price_currency_keyboard
from app.bot.states import AddPositionStates
from app.bot.utils.telegram_link_parser import parse_telegram_link, is_telegram_nft_link
from app.bot.utils.asset_creator import find_asset_from_link_data, format_asset_info

router = Router()


@router.message(Command("add"))
@router.message(F.text == "➕ Добавить позицию")
async def start_add_position(message: Message, state: FSMContext):
    """Начать процесс добавления позиции"""
    db: Session = next(get_db())
    
    try:
        # Проверяем пользователя
        user = db.query(User).filter(User.tg_id == str(message.from_user.id)).first()
        if not user:
            await message.answer("❌ Пользователь не найден. Используйте /start")
            return
        
        # Сохраняем пользователя в состоянии
        await state.update_data(user_id=user.id)
        
        # Получаем уникальные названия подарков из активных активов
        gift_names = db.query(Asset.gift_name).filter(
            Asset.is_active == True,
            Asset.gift_name.isnot(None),
            Asset.gift_name != ""
        ).distinct().all()
        
        if not gift_names:
            await message.answer("❌ Нет доступных подарков в каталоге")
            return
        
        # Преобразуем в список строк
        gift_names_list = [name[0] for name in gift_names if name[0]]
        gift_names_list.sort()  # Сортируем по алфавиту
        
        # Показываем клавиатуру с названиями подарков
        text = "🎁 <b>Выберите название подарка:</b>\n\n"
        text += "💡 <i>Выберите подарок из списка или введите ссылку на Telegram NFT подарок:</i>"
        
        await message.answer(
            text, 
            parse_mode="HTML",
            reply_markup=get_gift_name_keyboard(gift_names_list)
        )
        await state.set_state(AddPositionStates.waiting_for_gift_name)
        
    except Exception as e:
        await message.answer("❌ Ошибка при загрузке подарков")
    finally:
        db.close()


@router.message(AddPositionStates.waiting_for_gift_name)
async def process_gift_name_selection(message: Message, state: FSMContext):
    """Обработка выбора названия подарка"""
    # Проверяем, не является ли сообщение командой главного меню
    if message.text in ["📊 Портфель", "🔔 Алерты", "📈 Экспорт", "⚙️ Настройки", "❓ Помощь"]:
        # Если это команда меню, очищаем состояние и позволяем главному меню обработать её
        await state.clear()
        # НЕ отправляем сообщение - позволяем соответствующему обработчику обработать команду
        return
    
    db: Session = next(get_db())
    
    try:
        search_query = message.text.strip()
        
        # Проверяем, является ли ввод ссылкой на Telegram NFT
        if is_telegram_nft_link(search_query):
            await message.answer("🔍 Парсинг ссылки на подарок...")
            
            # Парсим ссылку
            link_data = await parse_telegram_link(search_query)
            if not link_data:
                await message.answer("❌ Не удалось распарсить ссылку на подарок. Проверьте формат ссылки.")
                return
            
            # Ищем существующий актив
            asset = find_asset_from_link_data(db, link_data)
            
            if not asset:
                # Актив не найден в базе данных
                collection_name = link_data.get('collection_name', 'Неизвестный подарок')
                model = link_data.get('model', 'Не указано')
                backdrop = link_data.get('backdrop', 'Не указано')
                
                await message.answer(
                    f"❌ <b>Актив не найден</b>\n\n"
                    f"🎁 <b>Подарок:</b> {collection_name}\n"
                    f"🎨 <b>Модель:</b> {model}\n"
                    f"🖼️ <b>Фон:</b> {backdrop}\n\n"
                    f"Указанный подарок не найден в базе данных.\n"
                    f"Проверьте правильность ссылки или добавьте подарок в каталог.\n\n"
                    f"Попробуйте выбрать подарок из списка или вернитесь в главное меню.",
                    parse_mode="HTML",
                    reply_markup=get_main_menu()
                )
                await state.clear()
                return
            
            # Сохраняем данные актива в состоянии
            await state.update_data(
                asset_id=asset.id, 
                asset_name=asset.name,
                telegram_link=search_query,
                link_data=link_data
            )
            
            # Показываем информацию о найденном подарке
            asset_info = format_asset_info(asset)
            await message.answer(
                f"✅ <b>Найден подарок по ссылке:</b>\n\n"
                f"{asset_info}\n\n"
                f"📦 Введите количество:",
                parse_mode="HTML"
            )
            await state.set_state(AddPositionStates.waiting_for_quantity)
            return
        
        # Если это не ссылка, то это название подарка
        # Сохраняем выбранное название подарка
        await state.update_data(selected_gift_name=search_query)
        
        # Получаем доступные модели для выбранного подарка
        gift_models = db.query(Asset.gift_model).filter(
            Asset.is_active == True,
            Asset.gift_name == search_query,
            Asset.gift_model.isnot(None),
            Asset.gift_model != ""
        ).distinct().all()
        
        if not gift_models:
            await message.answer(
                f"❌ Для подарка '{search_query}' не найдено моделей.\n"
                f"Попробуйте выбрать другой подарок или вернитесь в главное меню.",
                reply_markup=get_main_menu()
            )
            await state.clear()
            return
        
        # Преобразуем в список строк
        gift_models_list = [model[0] for model in gift_models if model[0]]
        gift_models_list.sort()  # Сортируем по алфавиту
        
        # Показываем клавиатуру с моделями подарка
        text = f"🎁 <b>Выбран подарок:</b> {search_query}\n\n"
        text += "🎨 <b>Выберите модель подарка:</b>\n\n"
        text += "💡 <i>Выберите модель из списка:</i>"
        
        await message.answer(
            text, 
            parse_mode="HTML",
            reply_markup=get_gift_model_keyboard(gift_models_list)
        )
        await state.set_state(AddPositionStates.waiting_for_gift_model)
        
    except Exception as e:
        await message.answer("❌ Ошибка при обработке выбора подарка")
    finally:
        db.close()


@router.message(AddPositionStates.waiting_for_gift_model)
async def process_gift_model_selection(message: Message, state: FSMContext):
    """Обработка выбора модели подарка"""
    # Проверяем, не является ли сообщение командой главного меню
    if message.text in ["📊 Портфель", "🔔 Алерты", "📈 Экспорт", "⚙️ Настройки", "❓ Помощь"]:
        # Если это команда меню, очищаем состояние и позволяем главному меню обработать её
        await state.clear()
        # НЕ отправваем сообщение - позволяем соответствующему обработчику обработать команду
        return
    
    db: Session = next(get_db())
    
    try:
        selected_model = message.text.strip()
        data = await state.get_data()
        selected_gift_name = data.get('selected_gift_name')
        
        if not selected_gift_name:
            await message.answer("❌ Ошибка: не выбрано название подарка")
            await state.clear()
            return
        
        # Сохраняем выбранную модель
        await state.update_data(selected_gift_model=selected_model)
        
        # Получаем доступные фоны для выбранного подарка и модели
        gift_backgrounds = db.query(Asset.gift_background).filter(
            Asset.is_active == True,
            Asset.gift_name == selected_gift_name,
            Asset.gift_model == selected_model,
            Asset.gift_background.isnot(None),
            Asset.gift_background != ""
        ).distinct().all()
        
        if not gift_backgrounds:
            await message.answer(
                f"❌ Для подарка '{selected_gift_name}' и модели '{selected_model}' не найдено фонов.\n"
                f"Попробуйте выбрать другую модель или вернитесь в главное меню.",
                reply_markup=get_main_menu()
            )
            await state.clear()
            return
        
        # Преобразуем в список строк
        gift_backgrounds_list = [bg[0] for bg in gift_backgrounds if bg[0]]
        gift_backgrounds_list.sort()  # Сортируем по алфавиту
        
        # Показываем клавиатуру с фонами подарка
        text = f"🎁 <b>Подарок:</b> {selected_gift_name}\n"
        text += f"🎨 <b>Модель:</b> {selected_model}\n\n"
        text += "🖼️ <b>Выберите фон подарка:</b>\n\n"
        text += "💡 <i>Выберите фон из списка:</i>"
        
        await message.answer(
            text, 
            parse_mode="HTML",
            reply_markup=get_gift_background_keyboard(gift_backgrounds_list)
        )
        await state.set_state(AddPositionStates.waiting_for_gift_background)
        
    except Exception as e:
        await message.answer("❌ Ошибка при обработке выбора модели")
    finally:
        db.close()


@router.message(AddPositionStates.waiting_for_gift_background)
async def process_gift_background_selection(message: Message, state: FSMContext):
    """Обработка выбора фона подарка"""
    # Проверяем, не является ли сообщение командой главного меню
    if message.text in ["📊 Портфель", "🔔 Алерты", "📈 Экспорт", "⚙️ Настройки", "❓ Помощь"]:
        # Если это команда меню, очищаем состояние и позволяем главному меню обработать её
        await state.clear()
        # Отправляем сообщение о том, что процесс добавления позиции отменен
        await message.answer(
            "❌ Процесс добавления позиции отменен.\n\n"
            "Выберите действие из меню:",
            reply_markup=get_main_menu()
        )
        return
    
    db: Session = next(get_db())
    
    try:
        selected_background = message.text.strip()
        data = await state.get_data()
        selected_gift_name = data.get('selected_gift_name')
        selected_gift_model = data.get('selected_gift_model')
        
        if not selected_gift_name or not selected_gift_model:
            await message.answer("❌ Ошибка: не выбраны название подарка или модель")
            await state.clear()
            return
        
        # Ищем существующий актив с выбранными параметрами
        asset = db.query(Asset).filter(
            Asset.is_active == True,
            Asset.gift_name == selected_gift_name,
            Asset.gift_model == selected_gift_model,
            Asset.gift_background == selected_background
        ).first()
        
        if not asset:
            await message.answer(
                f"❌ Актив не найден с параметрами:\n"
                f"🎁 Подарок: {selected_gift_name}\n"
                f"🎨 Модель: {selected_gift_model}\n"
                f"🖼️ Фон: {selected_background}\n\n"
                f"Попробуйте выбрать другие параметры или вернитесь в главное меню.",
                reply_markup=get_main_menu()
            )
            await state.clear()
            return
        
        # Сохраняем данные актива в состоянии
        await state.update_data(
            asset_id=asset.id, 
            asset_name=asset.name
        )
        
        await message.answer(
            f"✅ <b>Выбран актив:</b>\n\n"
            f"🎁 <b>Название подарка:</b> {selected_gift_name}\n"
            f"🎨 <b>Модель подарка:</b> {selected_gift_model}\n"
            f"🖼️ <b>Фон подарка:</b> {selected_background}\n\n"
            f"📦 Введите количество:",
            parse_mode="HTML"
        )
        await state.set_state(AddPositionStates.waiting_for_quantity)
        
    except Exception as e:
        await message.answer("❌ Ошибка при обработке выбора фона")
    finally:
        db.close()


@router.message(AddPositionStates.waiting_for_asset)
async def process_asset_selection(message: Message, state: FSMContext):
    """Обработка выбора актива"""
    # Проверяем, не является ли сообщение командой главного меню
    if message.text in ["📊 Портфель", "🔔 Алерты", "📈 Экспорт", "⚙️ Настройки", "❓ Помощь"]:
        # Если это команда меню, очищаем состояние и позволяем главному меню обработать её
        await state.clear()
        # Отправляем сообщение о том, что процесс добавления позиции отменен
        await message.answer(
            "❌ Процесс добавления позиции отменен.\n\n"
            "Выберите действие из меню:",
            reply_markup=get_main_menu()
        )
        return
    
    db: Session = next(get_db())
    
    try:
        search_query = message.text.strip()
        
        # Проверяем, является ли ввод ссылкой на Telegram NFT
        if is_telegram_nft_link(search_query):
            await message.answer("🔍 Парсинг ссылки на подарок...")
            
            # Парсим ссылку
            link_data = await parse_telegram_link(search_query)
            if not link_data:
                await message.answer("❌ Не удалось распарсить ссылку на подарок. Проверьте формат ссылки.")
                return
            
            # Ищем существующий актив
            asset = find_asset_from_link_data(db, link_data)
            
            if not asset:
                # Актив не найден в базе данных
                collection_name = link_data.get('collection_name', 'Неизвестный подарок')
                model = link_data.get('model', 'Не указано')
                backdrop = link_data.get('backdrop', 'Не указано')
                
                await message.answer(
                    f"❌ <b>Актив не найден</b>\n\n"
                    f"🎁 <b>Подарок:</b> {collection_name}\n"
                    f"🎨 <b>Модель:</b> {model}\n"
                    f"🖼️ <b>Фон:</b> {backdrop}\n\n"
                    f"Указанный подарок не найден в базе данных.\n"
                    f"Проверьте правильность ссылки или добавьте подарок в каталог.\n\n"
                    f"Попробуйте выбрать актив из списка или вернитесь в главное меню.",
                    parse_mode="HTML",
                    reply_markup=get_main_menu()
                )
                await state.clear()
                return
            
            # Сохраняем данные актива в состоянии
            await state.update_data(
                asset_id=asset.id, 
                asset_name=asset.name,
                telegram_link=search_query,
                link_data=link_data
            )
            
            # Показываем информацию о найденном подарке
            asset_info = format_asset_info(asset)
            
            # Получаем базовую валюту пользователя
            user = db.query(User).filter(User.id == data['user_id']).first()
            
            await message.answer(
                f"✅ <b>Найден подарок по ссылке:</b>\n\n"
                f"{asset_info}\n\n"
                f"📦 Введите количество:",
                parse_mode="HTML"
            )
            await state.set_state(AddPositionStates.waiting_for_quantity)
            return
        
        # Проверяем, не является ли ввод номером из списка
        data = await state.get_data()
        if 'available_assets' in data:
            try:
                asset_index = int(search_query) - 1
                if 0 <= asset_index < len(data['available_assets']):
                    asset = data['available_assets'][asset_index]
                    await state.update_data(asset_id=asset.id, asset_name=asset.name)
                    
                    gift_name = asset.gift_name or "Не указано"
                    gift_model = asset.gift_model or "Не указано"
                    gift_background = asset.gift_background or "Не указано"
                    
                    # Получаем базовую валюту пользователя
                    user = db.query(User).filter(User.id == data['user_id']).first()
                    base_currency = user.base_currency if user.base_currency else Currency.USD
                    
                    await message.answer(
                        f"✅ Выбран актив: <b>{gift_name}</b>\n"
                        f"🎨 Модель: {gift_model}\n"
                        f"🖼️ Фон: {gift_background}\n\n"
                        f"📦 Введите количество:",
                        parse_mode="HTML"
                    )
                    await state.set_state(AddPositionStates.waiting_for_quantity)
                    return
            except ValueError:
                pass  # Не число, продолжаем поиск
        
        # Поиск по названию подарка
        search_query = search_query.lower()
        
        # Ищем активы по названию подарка
        assets = db.query(Asset).filter(
            Asset.is_active == True,
            Asset.gift_name.ilike(f"%{search_query}%")
        ).limit(10).all()
        
        if not assets:
            await message.answer(
                "❌ Актив не найден. Попробуйте другое название или вернитесь в главное меню.",
                reply_markup=get_main_menu()
            )
            await state.clear()
            return
        
        if len(assets) == 1:
            # Если найден только один актив, выбираем его автоматически
            asset = assets[0]
            await state.update_data(asset_id=asset.id, asset_name=asset.name)
            
            gift_name = asset.gift_name or "Не указано"
            gift_model = asset.gift_model or "Не указано"
            gift_background = asset.gift_background or "Не указано"
            
            # Получаем базовую валюту пользователя
            user = db.query(User).filter(User.id == data['user_id']).first()
            base_currency = user.base_currency if user.base_currency else Currency.USD
            
            await message.answer(
                f"✅ Выбран актив: <b>{gift_name}</b>\n"
                f"🎨 Модель: {gift_model}\n"
                f"🖼️ Фон: {gift_background}\n\n"
                f"📦 Введите количество:",
                parse_mode="HTML"
            )
            await state.set_state(AddPositionStates.waiting_for_quantity)
            
        else:
            # Показываем список найденных активов
            text = "🎁 <b>Найденные активы:</b>\n\n"
            for i, asset in enumerate(assets, 1):
                gift_name = asset.gift_name or "Не указано"
                gift_model = asset.gift_model or "Не указано"
                gift_background = asset.gift_background or "Не указано"
                
                text += f"{i}. 🎁 <b>{gift_name}</b>\n"
                text += f"   🎨 Модель: {gift_model}\n"
                text += f"   🖼️ Фон: {gift_background}\n\n"
            
            text += "💡 <i>Введите номер актива или его точное название:</i>"
            
            await message.answer(text, parse_mode="HTML")
            await state.update_data(available_assets=assets)
            
    except Exception as e:
        await message.answer("❌ Ошибка при поиске актива")
    finally:
        db.close()


@router.message(AddPositionStates.waiting_for_quantity)
async def process_quantity_input(message: Message, state: FSMContext):
    """Обработка ввода количества"""
    # Проверяем, не является ли сообщение командой главного меню
    if message.text in ["📊 Портфель", "🔔 Алерты", "📈 Экспорт", "⚙️ Настройки", "❓ Помощь"]:
        # Если это команда меню, очищаем состояние и позволяем главному меню обработать её
        await state.clear()
        # Отправляем сообщение о том, что процесс добавления позиции отменен
        await message.answer(
            "❌ Процесс добавления позиции отменен.\n\n"
            "Выберите действие из меню:",
            reply_markup=get_main_menu()
        )
        return
    
    try:
        quantity_text = message.text.strip().replace(',', '.')
        
        try:
            quantity = Decimal(quantity_text)
            if quantity <= 0:
                raise ValueError("Количество должно быть больше 0")
        except (InvalidOperation, ValueError):
            await message.answer("❌ Некорректное количество. Введите положительное число:")
            return
        
        await state.update_data(quantity=float(quantity))
        
        # Получаем базовую валюту пользователя
        db: Session = next(get_db())
        try:
            # Получаем пользователя по Telegram ID
            user = db.query(User).filter(User.tg_id == str(message.from_user.id)).first()
            if not user:
                await message.answer("❌ Пользователь не найден. Используйте /start")
                return
            
            # Сохраняем user_id в состоянии, если его там нет
            data = await state.get_data()
            if 'user_id' not in data:
                await state.update_data(user_id=user.id)
            
            base_currency = user.base_currency if user.base_currency else Currency.USD
            
            # Создаем клавиатуру с кнопкой изменения валюты
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            builder = InlineKeyboardBuilder()
            builder.button(
                text=f"💰 Цена в {base_currency.value} (базовая)",
                callback_data="use_default_currency"
            )
            builder.button(
                text="🔄 Изменить валюту",
                callback_data="change_price_currency"
            )
            builder.adjust(1)
            
            await message.answer(
                f"📦 Количество: <b>{quantity}</b>\n\n"
                f"💰 Цена будет в {base_currency.value} (базовая валюта)\n\n"
                f"Выберите действие:",
                parse_mode="HTML",
                reply_markup=builder.as_markup()
            )
            await state.set_state(AddPositionStates.waiting_for_currency_choice)
        finally:
            db.close()
        
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Ошибка при обработке количества для пользователя {message.from_user.id}: {str(e)}", exc_info=True)
        
        await message.answer(
            f"❌ Ошибка при обработке количества\n\n"
            f"Детали: {str(e)}\n\n"
            f"Попробуйте еще раз или используйте /start для перезапуска процесса.",
            reply_markup=get_main_menu()
        )





@router.callback_query(F.data == "use_default_currency")
async def use_default_currency_callback(callback: CallbackQuery, state: FSMContext):
    """Использование базовой валюты пользователя"""
    try:
        # Получаем базовую валюту пользователя
        db: Session = next(get_db())
        try:
            user = db.query(User).filter(User.tg_id == str(callback.from_user.id)).first()
            base_currency = user.base_currency if user.base_currency else Currency.USD
            
            # Сохраняем базовую валюту в состоянии
            await state.update_data(price_currency=base_currency.value)
            
            await callback.message.edit_text(
                f"💰 <b>Используется базовая валюта:</b> {base_currency.value}\n\n"
                f"📝 Введите цену покупки:",
                parse_mode="HTML"
            )
            await state.set_state(AddPositionStates.waiting_for_price)
        finally:
            db.close()
        
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Ошибка при использовании базовой валюты для пользователя {callback.from_user.id}: {str(e)}", exc_info=True)
        
        await callback.answer("❌ Ошибка при выборе валюты", show_alert=True)


@router.callback_query(F.data == "change_price_currency")
async def change_price_currency_callback(callback: CallbackQuery, state: FSMContext):
    """Показать клавиатуру выбора валюты"""
    try:
        # Получаем базовую валюту пользователя
        db: Session = next(get_db())
        try:
            user = db.query(User).filter(User.tg_id == str(callback.from_user.id)).first()
            base_currency = user.base_currency if user.base_currency else Currency.USD
            
            await callback.message.edit_text(
                f"💰 <b>Выберите валюту для цены покупки:</b>\n\n"
                f"🏠 Базовая валюта пользователя выделена",
                parse_mode="HTML",
                reply_markup=get_price_currency_keyboard(base_currency, "price_currency")
            )
            await state.set_state(AddPositionStates.waiting_for_price_currency)
        finally:
            db.close()
        
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Ошибка при показе выбора валюты для пользователя {callback.from_user.id}: {str(e)}", exc_info=True)
        
        await callback.answer("❌ Ошибка при показе выбора валюты", show_alert=True)


@router.callback_query(F.data.startswith("price_currency_"))
async def process_price_currency_selection(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора валюты для цены"""
    try:
        # Проверяем, что у нас есть все необходимые данные
        data = await state.get_data()
        if 'user_id' not in data or 'asset_id' not in data or 'quantity' not in data:
            await callback.answer("❌ Недостаточно данных. Начните процесс заново.", show_alert=True)
            await callback.message.edit_text(
                "❌ Ошибка: недостаточно данных для продолжения.\n\n"
                "Используйте /add для перезапуска процесса добавления позиции.",
                reply_markup=get_main_menu()
            )
            await state.clear()
            return
        
        currency_value = callback.data.replace("price_currency_", "")
        selected_currency = Currency(currency_value)
        
        # Сохраняем выбранную валюту в состоянии (только значение, не объект)
        await state.update_data(price_currency=selected_currency.value)
        
        await callback.message.edit_text(
            f"💰 <b>Выбрана валюта:</b> {selected_currency.value}\n\n"
            f"📝 Введите цену покупки:",
            parse_mode="HTML"
        )
        await state.set_state(AddPositionStates.waiting_for_price)
        
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Ошибка при выборе валюты для пользователя {callback.from_user.id}: {str(e)}", exc_info=True)
        
        await callback.answer("❌ Ошибка при выборе валюты", show_alert=True)


@router.message(AddPositionStates.waiting_for_price)
async def process_price_input(message: Message, state: FSMContext):
    """Обработка ввода цены"""
    # Проверяем, не является ли сообщение командой главного меню
    if message.text in ["📊 Портфель", "🔔 Алерты", "📈 Экспорт", "⚙️ Настройки", "❓ Помощь"]:
        # Если это команда меню, очищаем состояние и позволяем главному меню обработать её
        await state.clear()
        # Отправляем сообщение о том, что процесс добавления позиции отменен
        await message.answer(
            "❌ Процесс добавления позиции отменен.\n\n"
            "Выберите действие из меню:",
            reply_markup=get_main_menu()
        )
        return
    
    try:
        price_text = message.text.strip().replace(',', '.')
        
        try:
            price = Decimal(price_text)
            if price < 0:
                raise ValueError("Цена не может быть отрицательной")
        except (InvalidOperation, ValueError):
            await message.answer("❌ Некорректная цена. Введите положительное число:")
            return
        
        await state.update_data(price=float(price))
        
        # Сразу переходим к подтверждению
        data = await state.get_data()
        
        # Получаем данные актива для отображения
        db: Session = next(get_db())
        try:
            asset = db.query(Asset).filter(Asset.id == data['asset_id']).first()
            if not asset:
                await message.answer("❌ Ошибка: актив не найден")
                return
            
            gift_name = asset.gift_name or "Не указано"
            gift_model = asset.gift_model or "Не указано"
            gift_background = asset.gift_background or "Не указано"
            
            confirmation_text = (
                f"📋 <b>Подтвердите данные позиции:</b>\n\n"
                f"🎁 <b>Название подарка:</b> {gift_name}\n"
                f"🎨 <b>Модель подарка:</b> {gift_model}\n"
                f"🖼️ <b>Фон подарка:</b> {gift_background}\n"
            )
            
            # Добавляем информацию о ссылке, если она была использована
            if 'telegram_link' in data:
                confirmation_text += f"🔗 <b>Источник:</b> <a href='{data['telegram_link']}'>Telegram NFT</a>\n"
            
            # Получаем выбранную валюту для цены или используем базовую валюту пользователя для отображения
            price_currency_value = data.get('price_currency')
            if not price_currency_value:
                user = db.query(User).filter(User.id == data['user_id']).first()
                price_currency = user.base_currency if user.base_currency else Currency.USD
            else:
                # Преобразуем строковое значение обратно в Currency enum
                price_currency = Currency(price_currency_value)
            
            confirmation_text += (
                f"\n📦 <b>Количество:</b> {data['quantity']}\n"
                f"💰 <b>Цена покупки:</b> {data['price']} {price_currency.value}\n"
                f"💵 <b>Общая стоимость:</b> {data['quantity'] * data['price']:.2f} {price_currency.value}\n\n"
                f"Подтвердите добавление позиции:"
            )
            
            await message.answer(
                confirmation_text, 
                parse_mode="HTML",
                reply_markup=get_confirmation_keyboard("add_position")
            )
            await state.set_state(AddPositionStates.confirmation)
            
        finally:
            db.close()
        
    except Exception as e:
        await message.answer("❌ Ошибка при обработке цены")


@router.callback_query(F.data == "confirm_add_position")
async def confirm_add_position(callback: CallbackQuery, state: FSMContext):
    """Подтверждение добавления позиции"""
    db: Session = next(get_db())
    
    try:
        data = await state.get_data()
        
        # Получаем данные актива
        asset = db.query(Asset).filter(Asset.id == data['asset_id']).first()
        if not asset:
            await callback.answer("❌ Ошибка: актив не найден")
            return
        
        # Получаем выбранную валюту для цены или используем базовую валюту пользователя
        price_currency_value = data.get('price_currency')
        if not price_currency_value:
            user = db.query(User).filter(User.id == data['user_id']).first()
            price_currency = user.base_currency if user.base_currency else Currency.USD
        else:
            # Преобразуем строковое значение обратно в Currency enum
            price_currency = Currency(price_currency_value)
        
        # Создаём позицию с выбранным активом
        position = Position(
            user_id=data['user_id'],
            asset_id=data['asset_id'],
            qty=Decimal(str(data['quantity'])),
            buy_price=Decimal(str(data['price'])),
            buy_currency=price_currency
        )
        
        db.add(position)
        db.commit()
        
        gift_name = asset.gift_name or "Не указано"
        gift_model = asset.gift_model or "Не указано"
        gift_background = asset.gift_background or "Не указано"
        
        success_text = (
            f"✅ <b>Позиция успешно добавлена!</b>\n\n"
            f"🎁 <b>Название подарка:</b> {gift_name}\n"
            f"🎨 <b>Модель подарка:</b> {gift_model}\n"
            f"🖼️ <b>Фон подарка:</b> {gift_background}\n"
        )
        
        # Добавляем информацию о ссылке, если она была использована
        if 'telegram_link' in data:
            success_text += f"🔗 <b>Источник:</b> <a href='{data['telegram_link']}'>Telegram NFT</a>\n"
        
        # Получаем выбранную валюту для цены или используем базовую валюту пользователя для отображения
        price_currency_value = data.get('price_currency')
        if not price_currency_value:
            user = db.query(User).filter(User.id == data['user_id']).first()
            price_currency = user.base_currency if user.base_currency else Currency.USD
        else:
            # Преобразуем строковое значение обратно в Currency enum
            price_currency = Currency(price_currency_value)
        
        success_text += (
            f"📦 <b>Количество:</b> {data['quantity']}\n"
            f"💰 <b>Цена:</b> {data['price']} {price_currency.value}\n"
            f"💵 <b>Общая стоимость:</b> {data['quantity'] * data['price']:.2f} {price_currency.value}\n\n"
            f"📊 Используйте \"📊 Портфель\" для просмотра всех позиций"
        )
        
        await callback.message.edit_text(success_text, parse_mode="HTML")
        
        await state.clear()
        
    except Exception as e:
        import traceback
        print(f"❌ Ошибка при добавлении позиции: {e}")
        print(f"❌ Детали ошибки: {traceback.format_exc()}")
        
        # Отправляем сообщение об ошибке пользователю
        await callback.message.edit_text(
            f"❌ <b>Ошибка при добавлении позиции</b>\n\n"
            f"Произошла ошибка при сохранении позиции в базу данных.\n"
            f"Попробуйте еще раз или обратитесь к администратору.\n\n"
            f"Выберите действие из меню:",
            parse_mode="HTML",
            reply_markup=get_main_menu()
        )
        
        # Отвечаем на callback
        await callback.answer("❌ Ошибка при сохранении позиции")
        
        db.rollback()
        await state.clear()
    finally:
        db.close()


@router.callback_query(F.data == "cancel_add_position")
async def cancel_add_position(callback: CallbackQuery, state: FSMContext):
    """Отмена добавления позиции"""
    # Создаем inline-клавиатуру для возврата в главное меню
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    builder.button(
        text="🏠 Вернуться в главное меню",
        callback_data="back_to_main_menu"
    )
    
    await callback.message.edit_text(
        "❌ Добавление позиции отменено.\n\n"
        "Используйте кнопку ниже для возврата в главное меню:",
        reply_markup=builder.as_markup()
    )
    await state.clear()


@router.callback_query(F.data == "back_to_main_menu")
async def back_to_main_menu_callback(callback: CallbackQuery, state: FSMContext):
    """Возврат в главное меню"""
    # Отправляем новое сообщение с главным меню
    await callback.message.delete()
    await callback.message.answer(
        "🏠 <b>Главное меню</b>\n\n"
        "Выберите действие:",
        parse_mode="HTML",
        reply_markup=get_main_menu()
    )
    await state.clear()


@router.message(Command("confirm"))
async def confirm_add_position_command(message: Message, state: FSMContext):
    """Подтверждение добавления позиции по команде"""
    current_state = await state.get_state()
    if current_state == AddPositionStates.confirmation:
        # Выполняем ту же логику, что и в confirm_add_position, но для Message
        db: Session = next(get_db())
        
        try:
            data = await state.get_data()
            
            # Получаем данные актива
            asset = db.query(Asset).filter(Asset.id == data['asset_id']).first()
            if not asset:
                await message.answer("❌ Ошибка: актив не найден")
                return
            
            # Получаем выбранную валюту для цены или используем базовую валюту пользователя
            price_currency_value = data.get('price_currency')
            if not price_currency_value:
                user = db.query(User).filter(User.id == data['user_id']).first()
                price_currency = user.base_currency if user.base_currency else Currency.USD
            else:
                # Преобразуем строковое значение обратно в Currency enum
                price_currency = Currency(price_currency_value)
            
            # Создаём позицию с выбранным активом
            position = Position(
                user_id=data['user_id'],
                asset_id=data['asset_id'],
                qty=Decimal(str(data['quantity'])),
                buy_price=Decimal(str(data['price'])),
                buy_currency=price_currency
            )
            
            db.add(position)
            db.commit()
            
            gift_name = asset.gift_name or "Не указано"
            gift_model = asset.gift_model or "Не указано"
            gift_background = asset.gift_background or "Не указано"
            
            success_text = (
                f"✅ <b>Позиция успешно добавлена!</b>\n\n"
                f"🎁 <b>Название подарка:</b> {gift_name}\n"
                f"🎨 <b>Модель подарка:</b> {gift_model}\n"
                f"🖼️ <b>Фон подарка:</b> {gift_background}\n"
            )
            
            # Добавляем информацию о ссылке, если она была использована
            if 'telegram_link' in data:
                success_text += f"🔗 <b>Источник:</b> <a href='{data['telegram_link']}'>Telegram NFT</a>\n"
            
            # Получаем выбранную валюту для цены или используем базовую валюту пользователя для отображения
            price_currency_value = data.get('price_currency')
            if not price_currency_value:
                user = db.query(User).filter(User.id == data['user_id']).first()
                price_currency = user.base_currency if user.base_currency else Currency.USD
            else:
                # Преобразуем строковое значение обратно в Currency enum
                price_currency = Currency(price_currency_value)
            
            success_text += (
                f"📦 <b>Количество:</b> {data['quantity']}\n"
                f"💰 <b>Цена:</b> {data['price']} {price_currency.value}\n"
                f"💵 <b>Общая стоимость:</b> {data['quantity'] * data['price']:.2f} {price_currency.value}\n\n"
                f"📊 Используйте \"📊 Портфель\" для просмотра всех позиций"
            )
            
            await message.answer(success_text, parse_mode="HTML")
            await state.clear()
            
        except Exception as e:
            import traceback
            print(f"❌ Ошибка при добавлении позиции (команда): {e}")
            print(f"❌ Детали ошибки: {traceback.format_exc()}")
            
            await message.answer(
                f"❌ <b>Ошибка при добавлении позиции</b>\n\n"
                f"Произошла ошибка при сохранении позиции в базу данных.\n"
                f"Попробуйте еще раз или обратитесь к администратору.\n\n"
                f"Выберите действие из меню:",
                parse_mode="HTML",
                reply_markup=get_main_menu()
            )
            
            db.rollback()
            await state.clear()
        finally:
            db.close()
    else:
        await message.answer("❌ Нет активного процесса подтверждения позиции")


@router.message(Command("cancel"))
async def cancel_add_position_command(message: Message, state: FSMContext):
    """Отмена добавления позиции по команде"""
    current_state = await state.get_state()
    if current_state and current_state.startswith("AddPositionStates"):
        await message.answer(
            "❌ Добавление позиции отменено.\n\n"
            "Выберите действие из меню:",
            reply_markup=get_main_menu()
        )
        await state.clear()
    else:
        await message.answer("❌ Нет активного процесса добавления позиции")


# Обработчики callback-кнопок для выбора подарков
@router.callback_query(F.data.startswith("select_gift_name_"))
async def handle_gift_name_selection(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора названия подарка через callback"""
    gift_name = callback.data.replace("select_gift_name_", "")
    
    # Сохраняем выбранное название подарка
    await state.update_data(selected_gift_name=gift_name)
    
    # Получаем доступные модели для выбранного подарка
    db: Session = next(get_db())
    try:
        gift_models = db.query(Asset.gift_model).filter(
            Asset.is_active == True,
            Asset.gift_name == gift_name,
            Asset.gift_model.isnot(None),
            Asset.gift_model != ""
        ).distinct().all()
        
        if not gift_models:
            await callback.message.edit_text(
                f"❌ Для подарка '{gift_name}' не найдено моделей.\n"
                f"Попробуйте выбрать другой подарок или вернитесь в главное меню.",
                reply_markup=get_main_menu()
            )
            await state.clear()
            return
        
        # Преобразуем в список строк
        gift_models_list = [model[0] for model in gift_models if model[0]]
        gift_models_list.sort()  # Сортируем по алфавиту
        
        # Показываем клавиатуру с моделями подарка
        text = f"🎁 <b>Выбран подарок:</b> {gift_name}\n\n"
        text += "🎨 <b>Выберите модель подарка:</b>\n\n"
        text += "💡 <i>Выберите модель из списка:</i>"
        
        await callback.message.edit_text(
            text, 
            parse_mode="HTML",
            reply_markup=get_gift_model_keyboard(gift_models_list)
        )
        await state.set_state(AddPositionStates.waiting_for_gift_model)
        
    except Exception as e:
        await callback.message.edit_text("❌ Ошибка при обработке выбора подарка")
    finally:
        db.close()


@router.callback_query(F.data.startswith("select_gift_model_"))
async def handle_gift_model_selection(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора модели подарка через callback"""
    gift_model = callback.data.replace("select_gift_model_", "")
    data = await state.get_data()
    selected_gift_name = data.get('selected_gift_name')
    
    if not selected_gift_name:
        await callback.message.edit_text("❌ Ошибка: не выбрано название подарка")
        await state.clear()
        return
    
    # Сохраняем выбранную модель
    await state.update_data(selected_gift_model=gift_model)
    
    # Получаем доступные фоны для выбранного подарка и модели
    db: Session = next(get_db())
    try:
        gift_backgrounds = db.query(Asset.gift_background).filter(
            Asset.is_active == True,
            Asset.gift_name == selected_gift_name,
            Asset.gift_model == gift_model,
            Asset.gift_background.isnot(None),
            Asset.gift_background != ""
        ).distinct().all()
        
        if not gift_backgrounds:
            await callback.message.edit_text(
                f"❌ Для подарка '{selected_gift_name}' и модели '{gift_model}' не найдено фонов.\n"
                f"Попробуйте выбрать другую модель или вернитесь в главное меню.",
                reply_markup=get_main_menu()
            )
            await state.clear()
            return
        
        # Преобразуем в список строк
        gift_backgrounds_list = [bg[0] for bg in gift_backgrounds if bg[0]]
        gift_backgrounds_list.sort()  # Сортируем по алфавиту
        
        # Показываем клавиатуру с фонами подарка
        text = f"🎁 <b>Подарок:</b> {selected_gift_name}\n"
        text += f"🎨 <b>Модель:</b> {gift_model}\n\n"
        text += "🖼️ <b>Выберите фон подарка:</b>\n\n"
        text += "💡 <i>Выберите фон из списка:</i>"
        
        await callback.message.edit_text(
            text, 
            parse_mode="HTML",
            reply_markup=get_gift_background_keyboard(gift_backgrounds_list)
        )
        await state.set_state(AddPositionStates.waiting_for_gift_background)
        
    except Exception as e:
        await callback.message.edit_text("❌ Ошибка при обработке выбора модели")
    finally:
        db.close()


@router.callback_query(F.data.startswith("select_gift_background_"))
async def handle_gift_background_selection(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора фона подарка через callback"""
    gift_background = callback.data.replace("select_gift_background_", "")
    data = await state.get_data()
    selected_gift_name = data.get('selected_gift_name')
    selected_gift_model = data.get('selected_gift_model')
    
    if not selected_gift_name or not selected_gift_model:
        await callback.message.edit_text("❌ Ошибка: не выбраны название подарка или модель")
        await state.clear()
        return
    
    # Ищем существующий актив с выбранными параметрами
    db: Session = next(get_db())
    try:
        asset = db.query(Asset).filter(
            Asset.is_active == True,
            Asset.gift_name == selected_gift_name,
            Asset.gift_model == selected_gift_model,
            Asset.gift_background == gift_background
        ).first()
        
        if not asset:
            await callback.message.edit_text(
                f"❌ Актив не найден с параметрами:\n"
                f"🎁 Подарок: {selected_gift_name}\n"
                f"🎨 Модель: {selected_gift_model}\n"
                f"🖼️ Фон: {gift_background}\n\n"
                f"Попробуйте выбрать другие параметры или вернитесь в главное меню.",
                reply_markup=get_main_menu()
            )
            await state.clear()
            return
        
        # Сохраняем данные актива в состоянии
        await state.update_data(
            asset_id=asset.id, 
            asset_name=asset.name
        )
        
        # Показываем информацию о выбранном подарке
        
        # Получаем базовую валюту пользователя
        user = db.query(User).filter(User.id == data['user_id']).first()
        base_currency = user.base_currency if user.base_currency else Currency.USD
        
        await callback.message.edit_text(
            f"✅ <b>Выбран актив:</b>\n\n"
            f"🎁 <b>Название подарка:</b> {selected_gift_name}\n"
            f"🎨 <b>Модель подарка:</b> {selected_gift_model}\n"
            f"🖼️ <b>Фон подарка:</b> {gift_background}\n\n"
            f"📦 Введите количество:",
            parse_mode="HTML"
        )
        await state.set_state(AddPositionStates.waiting_for_quantity)
        
    except Exception as e:
        await callback.message.edit_text("❌ Ошибка при обработке выбора фона")
    finally:
        db.close()


# Обработчики кнопок "Назад"
@router.callback_query(F.data == "back_to_gift_name")
async def back_to_gift_name(callback: CallbackQuery, state: FSMContext):
    """Возврат к выбору названия подарка"""
    db: Session = next(get_db())
    
    try:
        # Получаем уникальные названия подарков
        gift_names = db.query(Asset.gift_name).filter(
            Asset.is_active == True,
            Asset.gift_name.isnot(None),
            Asset.gift_name != ""
        ).distinct().all()
        
        gift_names_list = [name[0] for name in gift_names if name[0]]
        gift_names_list.sort()
        
        # Показываем клавиатуру с названиями подарков
        text = "🎁 <b>Выберите название подарка:</b>\n\n"
        text += "💡 <i>Выберите подарок из списка или введите ссылку на Telegram NFT подарок:</i>"
        
        await callback.message.edit_text(
            text, 
            parse_mode="HTML",
            reply_markup=get_gift_name_keyboard(gift_names_list)
        )
        await state.set_state(AddPositionStates.waiting_for_gift_name)
        
    except Exception as e:
        await callback.message.edit_text("❌ Ошибка при загрузке подарков")
    finally:
        db.close()


@router.callback_query(F.data == "back_to_gift_model")
async def back_to_gift_model(callback: CallbackQuery, state: FSMContext):
    """Возврат к выбору модели подарка"""
    data = await state.get_data()
    selected_gift_name = data.get('selected_gift_name')
    
    if not selected_gift_name:
        await callback.message.edit_text("❌ Ошибка: не выбрано название подарка")
        await state.clear()
        return
    
    db: Session = next(get_db())
    try:
        # Получаем доступные модели для выбранного подарка
        gift_models = db.query(Asset.gift_model).filter(
            Asset.is_active == True,
            Asset.gift_name == selected_gift_name,
            Asset.gift_model.isnot(None),
            Asset.gift_model != ""
        ).distinct().all()
        
        gift_models_list = [model[0] for model in gift_models if model[0]]
        gift_models_list.sort()
        
        # Показываем клавиатуру с моделями подарка
        text = f"🎁 <b>Выбран подарок:</b> {selected_gift_name}\n\n"
        text += "🎨 <b>Выберите модель подарка:</b>\n\n"
        text += "💡 <i>Выберите модель из списка:</i>"
        
        await callback.message.edit_text(
            text, 
            parse_mode="HTML",
            reply_markup=get_gift_model_keyboard(gift_models_list)
        )
        await state.set_state(AddPositionStates.waiting_for_gift_model)
        
    except Exception as e:
        await callback.message.edit_text("❌ Ошибка при загрузке моделей")
    finally:
        db.close()


# Обработчики пагинации для клавиатур выбора подарков
@router.callback_query(F.data.startswith("gift_name_page_"))
async def handle_gift_name_pagination(callback: CallbackQuery, state: FSMContext):
    """Обработка пагинации для выбора названия подарка"""
    page = int(callback.data.replace("gift_name_page_", ""))
    
    db: Session = next(get_db())
    try:
        # Получаем уникальные названия подарков
        gift_names = db.query(Asset.gift_name).filter(
            Asset.is_active == True,
            Asset.gift_name.isnot(None),
            Asset.gift_name != ""
        ).distinct().all()
        
        gift_names_list = [name[0] for name in gift_names if name[0]]
        gift_names_list.sort()
        
        # Показываем клавиатуру с новой страницей
        text = "🎁 <b>Выберите название подарка:</b>\n\n"
        text += "💡 <i>Выберите подарок из списка или введите ссылку на Telegram NFT подарок:</i>"
        
        await callback.message.edit_text(
            text, 
            parse_mode="HTML",
            reply_markup=get_gift_name_keyboard(gift_names_list, page)
        )
        
    except Exception as e:
        await callback.message.edit_text("❌ Ошибка при загрузке подарков")
    finally:
        db.close()


@router.callback_query(F.data.startswith("gift_model_page_"))
async def handle_gift_model_pagination(callback: CallbackQuery, state: FSMContext):
    """Обработка пагинации для выбора модели подарка"""
    page = int(callback.data.replace("gift_model_page_", ""))
    data = await state.get_data()
    selected_gift_name = data.get('selected_gift_name')
    
    if not selected_gift_name:
        await callback.message.edit_text("❌ Ошибка: не выбрано название подарка")
        await state.clear()
        return
    
    db: Session = next(get_db())
    try:
        # Получаем доступные модели для выбранного подарка
        gift_models = db.query(Asset.gift_model).filter(
            Asset.is_active == True,
            Asset.gift_name == selected_gift_name,
            Asset.gift_model.isnot(None),
            Asset.gift_model != ""
        ).distinct().all()
        
        gift_models_list = [model[0] for model in gift_models if model[0]]
        gift_models_list.sort()
        
        # Показываем клавиатуру с новой страницей
        text = f"🎁 <b>Выбран подарок:</b> {selected_gift_name}\n\n"
        text += "🎨 <b>Выберите модель подарка:</b>\n\n"
        text += "💡 <i>Выберите модель из списка:</i>"
        
        await callback.message.edit_text(
            text, 
            parse_mode="HTML",
            reply_markup=get_gift_model_keyboard(gift_models_list, page)
        )
        
    except Exception as e:
        await callback.message.edit_text("❌ Ошибка при загрузке моделей")
    finally:
        db.close()


@router.callback_query(F.data.startswith("gift_background_page_"))
async def handle_gift_background_pagination(callback: CallbackQuery, state: FSMContext):
    """Обработка пагинации для выбора фона подарка"""
    page = int(callback.data.replace("gift_background_page_", ""))
    data = await state.get_data()
    selected_gift_name = data.get('selected_gift_name')
    selected_gift_model = data.get('selected_gift_model')
    
    if not selected_gift_name or not selected_gift_model:
        await callback.message.edit_text("❌ Ошибка: не выбраны название подарка или модель")
        await state.clear()
        return
    
    db: Session = next(get_db())
    try:
        # Получаем доступные фоны для выбранного подарка и модели
        gift_backgrounds = db.query(Asset.gift_background).filter(
            Asset.is_active == True,
            Asset.gift_name == selected_gift_name,
            Asset.gift_model == selected_gift_model,
            Asset.gift_background.isnot(None),
            Asset.gift_background != ""
        ).distinct().all()
        
        gift_backgrounds_list = [bg[0] for bg in gift_backgrounds if bg[0]]
        gift_backgrounds_list.sort()
        
        # Показываем клавиатуру с новой страницей
        text = f"🎁 <b>Подарок:</b> {selected_gift_name}\n"
        text += f"🎨 <b>Модель:</b> {selected_gift_model}\n\n"
        text += "🖼️ <b>Выберите фон подарка:</b>\n\n"
        text += "💡 <i>Выберите фон из списка:</i>"
        
        await callback.message.edit_text(
            text, 
            parse_mode="HTML",
            reply_markup=get_gift_background_keyboard(gift_backgrounds_list, page)
        )
        
    except Exception as e:
        await callback.message.edit_text("❌ Ошибка при загрузке фонов")
    finally:
        db.close()
