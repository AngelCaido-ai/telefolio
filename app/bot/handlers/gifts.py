"""
Обработчики для работы с подарками пользователей
"""
import asyncio
import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy.orm import Session

from app.database.base import get_db
from app.database.models import User
from app.bot.keyboards import (
    get_main_menu, get_gifts_menu_keyboard, get_gifts_filter_keyboard,
    get_gifts_actions_keyboard, get_collection_search_keyboard
)
from app.bot.utils.gifts_api_client import GiftsAPIClient, GiftsResponse

logger = logging.getLogger(__name__)
router = Router()

# Инициализация клиента API подарков
gifts_client = GiftsAPIClient(
    base_url="http://localhost:8002",  # URL нашего сервиса подарков
    timeout=30,
    max_retries=2
)


class GiftsStates(StatesGroup):
    """Состояния для работы с подарками"""
    waiting_for_collection_search = State()


@router.message(Command("gifts"))
@router.message(F.text == "🎁 Подарки")
async def gifts_menu(message: Message):
    """Главное меню подарков"""
    # Проверяем доступность сервиса
    is_available = await gifts_client.is_service_available()
    
    if not is_available:
        await message.answer(
            "⚠️ <b>Сервис подарков временно недоступен</b>\n\n"
            "🔧 Сервис находится на обслуживании или испытывает нагрузку.\n"
            "Попробуйте позже.\n\n"
            "📊 Тем временем вы можете использовать другие функции бота.",
            parse_mode="HTML",
            reply_markup=get_main_menu()
        )
        return
    
    await message.answer(
        "🎁 <b>Ваши подарки Telegram</b>\n\n"
        "Здесь вы можете просматривать свои уникальные подарки, "
        "фильтровать их по коллекциям и получать статистику.\n\n"
        "🎯 Выберите действие:",
        parse_mode="HTML",
        reply_markup=get_gifts_menu_keyboard()
    )


@router.callback_query(F.data == "my_gifts")
async def show_my_gifts(callback: CallbackQuery):
    """Показать подарки пользователя"""
    await callback.answer("🔍 Загружаю ваши подарки...")
    
    # Получаем пользователя из базы данных
    db: Session = next(get_db())
    try:
        user = db.query(User).filter(User.tg_id == str(callback.from_user.id)).first()
        if not user:
            await callback.message.edit_text(
                "❌ Пользователь не найден. Используйте /start",
                reply_markup=get_main_menu()
            )
            return
        
        # Получаем подарки через API
        gifts_response = await gifts_client.get_user_gifts(
            user=str(callback.from_user.id),
            limit=20,
            offset=0,
            viewer=str(callback.from_user.id)
        )
        
        if gifts_response is None:
            await callback.message.edit_text(
                "❌ <b>Не удалось загрузить подарки</b>\n\n"
                "🔧 Сервис подарков временно недоступен.\n"
                "Попробуйте позже.",
                parse_mode="HTML",
                reply_markup=get_gifts_menu_keyboard()
            )
            return
        
        # Форматируем и отправляем список подарков
        gifts_text = gifts_client.format_gifts_list(gifts_response, current_offset=0)
        
        await callback.message.edit_text(
            gifts_text,
            parse_mode="HTML",
            reply_markup=get_gifts_actions_keyboard(
                has_more=gifts_response.has_more,
                offset=0
            )
        )
        
    except Exception as e:
        logger.error(f"Error getting user gifts: {e}")
        await callback.message.edit_text(
            "❌ Произошла ошибка при загрузке подарков.\n\n"
            "Попробуйте позже.",
            reply_markup=get_gifts_menu_keyboard()
        )
    finally:
        db.close()


@router.callback_query(F.data.startswith("gifts_page_"))
async def handle_gifts_pagination(callback: CallbackQuery):
    """Обработка пагинации подарков"""
    try:
        offset = int(callback.data.split("_")[-1])
    except (ValueError, IndexError):
        offset = 0
    
    await callback.answer("🔄 Загружаю следующую страницу...")
    
    # Получаем подарки с новым offset
    gifts_response = await gifts_client.get_user_gifts(
        user=str(callback.from_user.id),
        limit=20,
        offset=offset,
        viewer=str(callback.from_user.id)
    )
    
    if gifts_response is None:
        await callback.answer("❌ Ошибка загрузки", show_alert=True)
        return
    
    # Обновляем сообщение
    gifts_text = gifts_client.format_gifts_list(gifts_response, current_offset=offset)
    
    try:
        await callback.message.edit_text(
            gifts_text,
            parse_mode="HTML",
            reply_markup=get_gifts_actions_keyboard(
                has_more=gifts_response.has_more,
                offset=offset
            )
        )
    except Exception as e:
        logger.error(f"Error updating gifts page: {e}")
        await callback.answer("❌ Ошибка обновления", show_alert=True)


@router.callback_query(F.data == "refresh_gifts")
async def refresh_gifts(callback: CallbackQuery):
    """Обновить список подарков"""
    await callback.answer("🔄 Обновляю список подарков...")
    
    # Получаем свежие данные (не из кэша)
    gifts_response = await gifts_client.get_user_gifts(
        user=str(callback.from_user.id),
        limit=20,
        offset=0,
        viewer=str(callback.from_user.id)
    )
    
    if gifts_response is None:
        await callback.answer("❌ Ошибка обновления", show_alert=True)
        return
    
    # Обновляем сообщение
    gifts_text = gifts_client.format_gifts_list(gifts_response, current_offset=0)
    
    try:
        await callback.message.edit_text(
            gifts_text,
            parse_mode="HTML",
            reply_markup=get_gifts_actions_keyboard(
                has_more=gifts_response.has_more,
                offset=0
            )
        )
    except Exception as e:
        logger.error(f"Error refreshing gifts: {e}")
        await callback.answer("❌ Ошибка обновления", show_alert=True)


@router.callback_query(F.data == "gifts_filters")
async def show_gifts_filters(callback: CallbackQuery):
    """Показать фильтры подарков"""
    await callback.message.edit_text(
        "🎯 <b>Фильтры подарков</b>\n\n"
        "Выберите фильтр для отображения определенных типов подарков:",
        parse_mode="HTML",
        reply_markup=get_gifts_filter_keyboard()
    )
    await callback.answer()


@router.callback_query(F.data == "gifts_filter_all")
async def filter_all_gifts(callback: CallbackQuery):
    """Показать все подарки"""
    await callback.answer("🎯 Показываю все подарки...")
    
    gifts_response = await gifts_client.get_user_gifts(
        user=str(callback.from_user.id),
        limit=20,
        offset=0,
        viewer=str(callback.from_user.id)
    )
    
    if gifts_response is None:
        await callback.answer("❌ Ошибка загрузки", show_alert=True)
        return
    
    gifts_text = "🎯 <b>Все подарки</b>\n\n" + gifts_client.format_gifts_list(gifts_response)
    
    await callback.message.edit_text(
        gifts_text,
        parse_mode="HTML",
        reply_markup=get_gifts_actions_keyboard(
            has_more=gifts_response.has_more,
            offset=0
        )
    )


@router.callback_query(F.data == "gifts_filter_pinned")
async def filter_pinned_gifts(callback: CallbackQuery):
    """Показать только закрепленные подарки"""
    await callback.answer("📌 Загружаю закрепленные подарки...")
    
    # Получаем все подарки и фильтруем закрепленные на клиенте
    # В будущем можно добавить серверную фильтрацию
    gifts_response = await gifts_client.get_user_gifts(
        user=str(callback.from_user.id),
        limit=100,  # Больше лимит для фильтрации
        offset=0,
        viewer=str(callback.from_user.id)
    )
    
    if gifts_response is None:
        await callback.answer("❌ Ошибка загрузки", show_alert=True)
        return
    
    # Фильтруем закрепленные
    pinned_gifts = [gift for gift in gifts_response.gifts if gift.pinned]
    
    if not pinned_gifts:
        await callback.message.edit_text(
            "📌 <b>Закрепленные подарки</b>\n\n"
            "У вас нет закрепленных подарков.",
            parse_mode="HTML",
            reply_markup=get_gifts_filter_keyboard()
        )
        return
    
    # Создаем новый ответ с отфильтрованными подарками
    from app.bot.utils.gifts_api_client import GiftsResponse as FilteredResponse
    filtered_response = FilteredResponse(
        gifts=pinned_gifts,
        total_count=len(pinned_gifts),
        has_more=False,
        partial=gifts_response.partial,
        cache_hit=gifts_response.cache_hit
    )
    
    gifts_text = "📌 <b>Закрепленные подарки</b>\n\n" + gifts_client.format_gifts_list(filtered_response)
    
    await callback.message.edit_text(
        gifts_text,
        parse_mode="HTML",
        reply_markup=get_gifts_actions_keyboard(has_more=False, offset=0)
    )


@router.callback_query(F.data == "gifts_filter_upgraded")
async def filter_upgraded_gifts(callback: CallbackQuery):
    """Показать только апгрейженные подарки"""
    await callback.answer("💎 Загружаю апгрейженные подарки...")
    
    gifts_response = await gifts_client.get_user_gifts(
        user=str(callback.from_user.id),
        limit=100,
        offset=0,
        viewer=str(callback.from_user.id)
    )
    
    if gifts_response is None:
        await callback.answer("❌ Ошибка загрузки", show_alert=True)
        return
    
    # Фильтруем апгрейженные
    upgraded_gifts = [gift for gift in gifts_response.gifts if gift.is_upgraded]
    
    if not upgraded_gifts:
        await callback.message.edit_text(
            "💎 <b>Апгрейженные подарки</b>\n\n"
            "У вас нет апгрейженных подарков.",
            parse_mode="HTML",
            reply_markup=get_gifts_filter_keyboard()
        )
        return
    
    # Создаем ответ с отфильтрованными подарками
    from app.bot.utils.gifts_api_client import GiftsResponse as FilteredResponse
    filtered_response = FilteredResponse(
        gifts=upgraded_gifts,
        total_count=len(upgraded_gifts),
        has_more=False,
        partial=gifts_response.partial,
        cache_hit=gifts_response.cache_hit
    )
    
    gifts_text = "💎 <b>Апгрейженные подарки</b>\n\n" + gifts_client.format_gifts_list(filtered_response)
    
    await callback.message.edit_text(
        gifts_text,
        parse_mode="HTML",
        reply_markup=get_gifts_actions_keyboard(has_more=False, offset=0)
    )


@router.callback_query(F.data == "gifts_filter_priced")
async def filter_priced_gifts(callback: CallbackQuery):
    """Показать подарки с ценой"""
    await callback.answer("💰 Загружаю подарки с ценой...")
    
    gifts_response = await gifts_client.get_user_gifts(
        user=str(callback.from_user.id),
        limit=100,
        offset=0,
        viewer=str(callback.from_user.id)
    )
    
    if gifts_response is None:
        await callback.answer("❌ Ошибка загрузки", show_alert=True)
        return
    
    # Фильтруем подарки с ценой
    priced_gifts = [gift for gift in gifts_response.gifts if gift.price is not None]
    
    if not priced_gifts:
        await callback.message.edit_text(
            "💰 <b>Подарки с ценой</b>\n\n"
            "У вас нет подарков с указанной ценой.",
            parse_mode="HTML",
            reply_markup=get_gifts_filter_keyboard()
        )
        return
    
    # Сортируем по цене (по убыванию)
    priced_gifts.sort(key=lambda x: x.price or 0, reverse=True)
    
    # Создаем ответ с отфильтрованными подарками
    from app.bot.utils.gifts_api_client import GiftsResponse as FilteredResponse
    filtered_response = FilteredResponse(
        gifts=priced_gifts,
        total_count=len(priced_gifts),
        has_more=False,
        partial=gifts_response.partial,
        cache_hit=gifts_response.cache_hit
    )
    
    gifts_text = "💰 <b>Подарки с ценой</b>\n\n" + gifts_client.format_gifts_list(filtered_response)
    
    await callback.message.edit_text(
        gifts_text,
        parse_mode="HTML",
        reply_markup=get_gifts_actions_keyboard(has_more=False, offset=0)
    )


@router.callback_query(F.data == "gifts_filter_collection")
async def show_collection_filter(callback: CallbackQuery):
    """Показать фильтр по коллекциям"""
    collections = await gifts_client.get_collections_list()
    
    await callback.message.edit_text(
        "📦 <b>Фильтр по коллекциям</b>\n\n"
        "Выберите коллекцию для отображения подарков:",
        parse_mode="HTML",
        reply_markup=get_collection_search_keyboard(collections)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("select_collection_"))
async def filter_by_collection(callback: CallbackQuery):
    """Фильтровать подарки по коллекции"""
    collection_name = callback.data.replace("select_collection_", "")
    
    await callback.answer(f"📦 Загружаю подарки из коллекции {collection_name}...")
    
    # Получаем подарки с фильтром по коллекции
    gifts_response = await gifts_client.get_user_gifts(
        user=str(callback.from_user.id),
        collection=collection_name,
        limit=20,
        offset=0,
        viewer=str(callback.from_user.id)
    )
    
    if gifts_response is None:
        await callback.answer("❌ Ошибка загрузки", show_alert=True)
        return
    
    if not gifts_response.gifts:
        await callback.message.edit_text(
            f"📦 <b>Коллекция: {collection_name}</b>\n\n"
            f"У вас нет подарков из коллекции \"{collection_name}\".",
            parse_mode="HTML",
            reply_markup=get_gifts_filter_keyboard()
        )
        return
    
    gifts_text = f"📦 <b>Коллекция: {collection_name}</b>\n\n" + gifts_client.format_gifts_list(gifts_response)
    
    await callback.message.edit_text(
        gifts_text,
        parse_mode="HTML",
        reply_markup=get_gifts_actions_keyboard(
            has_more=gifts_response.has_more,
            offset=0
        )
    )


@router.callback_query(F.data == "gifts_stats")
async def show_gifts_stats(callback: CallbackQuery):
    """Показать статистику подарков"""
    await callback.answer("📊 Собираю статистику...")
    
    # Получаем все подарки для статистики
    gifts_response = await gifts_client.get_user_gifts(
        user=str(callback.from_user.id),
        limit=100,
        offset=0,
        viewer=str(callback.from_user.id)
    )
    
    if gifts_response is None:
        await callback.answer("❌ Ошибка загрузки статистики", show_alert=True)
        return
    
    if not gifts_response.gifts:
        await callback.message.edit_text(
            "📊 <b>Статистика подарков</b>\n\n"
            "У вас пока нет подарков для анализа.",
            parse_mode="HTML",
            reply_markup=get_gifts_menu_keyboard()
        )
        return
    
    # Собираем статистику
    total_gifts = len(gifts_response.gifts)
    pinned_count = sum(1 for gift in gifts_response.gifts if gift.pinned)
    upgraded_count = sum(1 for gift in gifts_response.gifts if gift.is_upgraded)
    priced_count = sum(1 for gift in gifts_response.gifts if gift.price is not None)
    
    # Подсчет по коллекциям
    collections = {}
    total_value = 0
    
    for gift in gifts_response.gifts:
        if gift.collection_name:
            collections[gift.collection_name] = collections.get(gift.collection_name, 0) + 1
        
        if gift.price:
            total_value += gift.price
    
    # Топ-3 коллекции
    top_collections = sorted(collections.items(), key=lambda x: x[1], reverse=True)[:3]
    
    # Формируем статистику
    stats_text = f"📊 <b>Статистика ваших подарков</b>\n\n"
    stats_text += f"🎁 <b>Общее количество:</b> {total_gifts}\n"
    stats_text += f"📌 <b>Закрепленные:</b> {pinned_count}\n"
    stats_text += f"💎 <b>Апгрейженные:</b> {upgraded_count}\n"
    stats_text += f"💰 <b>С ценой:</b> {priced_count}\n"
    
    if total_value > 0:
        stats_text += f"💵 <b>Общая стоимость:</b> {total_value:,.0f} STARS\n"
    
    if top_collections:
        stats_text += f"\n📦 <b>Топ коллекции:</b>\n"
        for i, (collection, count) in enumerate(top_collections, 1):
            stats_text += f"   {i}. {collection}: {count} подарков\n"
    
    # Информация о сервисе
    if gifts_response.partial:
        stats_text += f"\n⚠️ <i>Показаны частичные данные</i>"
    elif gifts_response.cache_hit:
        stats_text += f"\n⚡ <i>Данные из кэша</i>"
    
    await callback.message.edit_text(
        stats_text,
        parse_mode="HTML",
        reply_markup=get_gifts_menu_keyboard()
    )


@router.callback_query(F.data == "search_gifts")
async def search_gifts(callback: CallbackQuery, state: FSMContext):
    """Поиск подарков по названию коллекции"""
    await callback.message.edit_text(
        "🔍 <b>Поиск подарков</b>\n\n"
        "Введите название коллекции для поиска подарков:\n\n"
        "Примеры: <code>Snoop Dogg</code>, <code>Pepe</code>, <code>Christmas</code>",
        parse_mode="HTML"
    )
    await state.set_state(GiftsStates.waiting_for_collection_search)
    await callback.answer()


@router.message(GiftsStates.waiting_for_collection_search)
async def process_collection_search(message: Message, state: FSMContext):
    """Обработка поиска по коллекции"""
    collection_query = message.text.strip()
    
    if not collection_query:
        await message.answer("❌ Введите название коллекции для поиска.")
        return
    
    search_msg = await message.answer("🔍 Ищу подарки...")
    
    # Ищем подарки по коллекции
    gifts_response = await gifts_client.get_user_gifts(
        user=str(message.from_user.id),
        collection=collection_query,
        limit=20,
        offset=0,
        viewer=str(message.from_user.id)
    )
    
    await state.clear()
    
    if gifts_response is None:
        await search_msg.edit_text(
            "❌ Ошибка поиска. Попробуйте позже.",
            reply_markup=get_gifts_menu_keyboard()
        )
        return
    
    if not gifts_response.gifts:
        await search_msg.edit_text(
            f"🔍 <b>Поиск: \"{collection_query}\"</b>\n\n"
            f"Подарки не найдены.\n\n"
            f"Попробуйте другое название коллекции.",
            parse_mode="HTML",
            reply_markup=get_gifts_menu_keyboard()
        )
        return
    
    gifts_text = f"🔍 <b>Поиск: \"{collection_query}\"</b>\n\n" + gifts_client.format_gifts_list(gifts_response)
    
    await search_msg.edit_text(
        gifts_text,
        parse_mode="HTML",
        reply_markup=get_gifts_actions_keyboard(
            has_more=gifts_response.has_more,
            offset=0
        )
    )


@router.callback_query(F.data == "back_to_main")
async def back_to_main_menu(callback: CallbackQuery):
    """Вернуться в главное меню"""
    await callback.message.delete()
    await callback.message.answer(
        "🏠 <b>Главное меню</b>\n\n"
        "Выберите действие:",
        parse_mode="HTML",
        reply_markup=get_main_menu()
    )
    await callback.answer()


# Функция очистки ресурсов при остановке бота
async def cleanup_gifts_client():
    """Очистка ресурсов клиента подарков"""
    await gifts_client.close()
