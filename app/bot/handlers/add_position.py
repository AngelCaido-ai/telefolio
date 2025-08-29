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
from app.bot.keyboards import get_main_menu, get_currency_keyboard, get_confirmation_keyboard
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
        
        # Получаем список активных активов
        assets = db.query(Asset).filter(Asset.is_active == True).all()
        
        if not assets:
            await message.answer("❌ Нет доступных активов в каталоге")
            return
        
        # Сохраняем пользователя в состоянии
        await state.update_data(user_id=user.id)
        
        # Показываем список активов с новыми полями
        text = "🎁 <b>Выберите актив для добавления в портфель:</b>\n\n"
        
        for i, asset in enumerate(assets[:10], 1):  # Показываем первые 10
            gift_name = asset.gift_name or "Не указано"
            gift_model = asset.gift_model or "Не указано"
            gift_background = asset.gift_background or "Не указано"
            
            text += f"{i}. 🎁 <b>{gift_name}</b>\n"
            text += f"   🎨 Модель: {gift_model}\n"
            text += f"   🖼️ Фон: {gift_background}\n\n"
        
        text += "💡 <i>Введите номер актива, название подарка для поиска или ссылку на Telegram NFT подарок:</i>"
        
        await message.answer(text, parse_mode="HTML")
        await state.set_state(AddPositionStates.waiting_for_asset)
        
    except Exception as e:
        await message.answer("❌ Ошибка при загрузке активов")
    finally:
        db.close()


@router.message(AddPositionStates.waiting_for_asset)
async def process_asset_selection(message: Message, state: FSMContext):
    """Обработка выбора актива"""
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
                asset_name = link_data.get('gift_name', 'Неизвестный подарок')
                model = link_data.get('model', 'Не указано')
                backdrop = link_data.get('backdrop', 'Не указано')
                
                await message.answer(
                    f"❌ <b>Актив не найден</b>\n\n"
                    f"🎁 <b>Подарок:</b> {asset_name}\n"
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
        
        await message.answer(
            f"📦 Количество: <b>{quantity}</b>\n\n"
            f"💰 Введите цену покупки (в Stars):",
            parse_mode="HTML"
        )
        await state.set_state(AddPositionStates.waiting_for_price)
        
    except Exception as e:
        await message.answer("❌ Ошибка при обработке количества")


@router.message(AddPositionStates.waiting_for_price)
async def process_price_input(message: Message, state: FSMContext):
    """Обработка ввода цены"""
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
        
        # Получаем данные пользователя для комиссии по умолчанию
        db: Session = next(get_db())
        try:
            data = await state.get_data()
            user = db.query(User).filter(User.id == data['user_id']).first()
            default_fee = float(user.default_fee_rate) if user else 0.05
            
            await message.answer(
                f"💰 Цена: <b>{price} Stars</b>\n\n"
                f"💸 Комиссия по умолчанию: <b>{default_fee:.2%}</b>\n\n"
                f"💸 Введите комиссию (например, 0.05 для 5%) или нажмите /skip для значения по умолчанию:",
                parse_mode="HTML"
            )
            await state.set_state(AddPositionStates.waiting_for_fee)
            
        finally:
            db.close()
        
    except Exception as e:
        await message.answer("❌ Ошибка при обработке цены")


@router.message(AddPositionStates.waiting_for_fee)
async def process_fee_input(message: Message, state: FSMContext):
    """Обработка ввода комиссии"""
    try:
        if message.text.strip().lower() == '/skip':
            # Используем комиссию по умолчанию
            db: Session = next(get_db())
            try:
                data = await state.get_data()
                user = db.query(User).filter(User.id == data['user_id']).first()
                fee_rate = float(user.default_fee_rate) if user else 0.05
            finally:
                db.close()
        else:
            fee_text = message.text.strip().replace(',', '.')
            
            try:
                fee_rate = Decimal(fee_text)
                if fee_rate < 0 or fee_rate > 1:
                    raise ValueError("Комиссия должна быть от 0 до 1 (0-100%)")
            except (InvalidOperation, ValueError):
                await message.answer("❌ Некорректная комиссия. Введите число от 0 до 1 (например, 0.05 для 5%):")
                return
        
        await state.update_data(fee_rate=float(fee_rate))
        
        # Показываем подтверждение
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
            
            confirmation_text += (
                f"📦 <b>Количество:</b> {data['quantity']}\n"
                f"💰 <b>Цена покупки:</b> {data['price']} Stars\n"
                f"💸 <b>Комиссия:</b> {data['fee_rate']:.2%}\n\n"
                f"💵 <b>Сумма покупки:</b> {data['quantity'] * data['price']:.2f} Stars\n"
                f"💸 <b>Комиссия:</b> {data['quantity'] * data['price'] * data['fee_rate']:.2f} Stars\n"
                f"💰 <b>Итого:</b> {data['quantity'] * data['price'] * (1 + data['fee_rate']):.2f} Stars\n\n"
                f"✅ Все данные верны?"
            )
        finally:
            db.close()
        
        await message.answer(
            confirmation_text,
            parse_mode="HTML",
            reply_markup=get_confirmation_keyboard("add_position")
        )
        await state.set_state(AddPositionStates.confirmation)
        
    except Exception as e:
        await message.answer("❌ Ошибка при обработке комиссии")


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
        
        # Создаём позицию с выбранным активом
        position = Position(
            user_id=data['user_id'],
            asset_id=data['asset_id'],
            qty=Decimal(str(data['quantity'])),
            buy_price=Decimal(str(data['price'])),
            buy_currency=Currency.STARS,
            fee_rate=Decimal(str(data['fee_rate']))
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
        
        success_text += (
            f"📦 <b>Количество:</b> {data['quantity']}\n"
            f"💰 <b>Цена:</b> {data['price']} Stars\n"
            f"💸 <b>Комиссия:</b> {data['fee_rate']:.2%}\n\n"
            f"📊 Используйте \"📊 Портфель\" для просмотра всех позиций"
        )
        
        await callback.message.edit_text(success_text, parse_mode="HTML")
        
        await state.clear()
        
    except Exception as e:
        await callback.answer("❌ Ошибка при сохранении позиции")
        db.rollback()
    finally:
        db.close()


@router.callback_query(F.data == "cancel_add_position")
async def cancel_add_position(callback: CallbackQuery, state: FSMContext):
    """Отмена добавления позиции"""
    await callback.message.edit_text(
        "❌ Добавление позиции отменено.\n\n"
        "Выберите действие из меню:",
        reply_markup=get_main_menu()
    )
    await state.clear()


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
