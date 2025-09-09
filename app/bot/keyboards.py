"""
Клавиатуры для Telegram бота
"""
from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton, 
    InlineKeyboardMarkup, InlineKeyboardButton
)
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from typing import List, Optional

from app.database.models import Currency, AlertRuleType


def get_web_app_url() -> str:
    """Получить URL веб-приложения"""
    # GitHub Pages для продакшна
    return "https://angelcaido-ai.github.io/telefolio"
    # Для локальной разработки:
    # return "https://ways-guy-buffalo-km.trycloudflare.com"


def get_web_app_button() -> KeyboardButton:
    """Кнопка для открытия веб-приложения"""
    return KeyboardButton(
        text="🚀 Открыть веб-приложение", 
        web_app={"url": get_web_app_url()}
    )


def get_web_app_inline_button() -> InlineKeyboardButton:
    """Inline кнопка для открытия веб-приложения"""
    return InlineKeyboardButton(
        text="🚀 Открыть веб-приложение", 
        web_app={"url": get_web_app_url()}
    )


def get_main_menu() -> ReplyKeyboardMarkup:
    """Главное меню бота"""
    builder = ReplyKeyboardBuilder()
    
    # Большая кнопка для мини-приложения
    builder.row(get_web_app_button())
    
    builder.row(
        KeyboardButton(text="📊 Портфель"),
        KeyboardButton(text="➕ Добавить позицию")
    )
    builder.row(
        KeyboardButton(text="🎁 Подарки"),
        KeyboardButton(text="🔔 Алерты")
    )
    builder.row(
        KeyboardButton(text="💰 Продажи"),
        KeyboardButton(text="📈 Экспорт")
    )
    builder.row(
        KeyboardButton(text="⚙️ Настройки"),
        KeyboardButton(text="❓ Помощь")
    )
    return builder.as_markup(resize_keyboard=True)


def get_currency_keyboard(selected: Optional[Currency] = None, prefix: str = "currency") -> InlineKeyboardMarkup:
    """Клавиатура выбора валюты"""
    builder = InlineKeyboardBuilder()
    
    currencies = [
        (Currency.STARS, "⭐ Stars"),
        (Currency.TON, "💎 TON"),
        (Currency.USD, "🇺🇸 USD")
    ]
    
    for currency, label in currencies:
        if currency == selected:
            label = f"✅ {label}"
        builder.button(
            text=label,
            callback_data=f"{prefix}_{currency.value}"
        )
    
    builder.adjust(2)
    return builder.as_markup()


def get_batch_input_keyboard(current_index: int, total: int, has_link: bool) -> InlineKeyboardMarkup:
    """Клавиатура навигации по пакету при вводе цены покупки (единое сообщение)"""
    builder = InlineKeyboardBuilder()

    nav_buttons = []
    if current_index > 0:
        nav_buttons.append(InlineKeyboardButton(text="⬅️ Назад", callback_data="batch_prev_item"))
    nav_buttons.append(InlineKeyboardButton(text=f"{current_index + 1}/{total}", callback_data="batch_pos_info"))
    if current_index < total - 1:
        nav_buttons.append(InlineKeyboardButton(text="➡️ Далее", callback_data="batch_next_item"))
    if nav_buttons:
        builder.row(*nav_buttons)

    builder.row(
        InlineKeyboardButton(text="📋 Просмотреть пакет", callback_data="view_batch"),
        InlineKeyboardButton(text="❌ Отменить", callback_data="cancel_batch_processing")
    )

    return builder.as_markup()


def get_price_currency_keyboard(user_base_currency: Currency, prefix: str = "price_currency") -> InlineKeyboardMarkup:
    """Клавиатура выбора валюты для цены с выделением базовой валюты пользователя"""
    builder = InlineKeyboardBuilder()
    
    currencies = [
        (Currency.STARS, "⭐ Stars"),
        (Currency.TON, "💎 TON"),
        (Currency.USD, "🇺🇸 USD")
    ]
    
    for currency, label in currencies:
        if currency == user_base_currency:
            label = f"🏠 {label} (базовая)"
        builder.button(
            text=label,
            callback_data=f"{prefix}_{currency.value}"
        )
    
    builder.adjust(1)
    return builder.as_markup()


def get_alert_rule_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура типов правил алертов"""
    builder = InlineKeyboardBuilder()
    
    rules = [
        (AlertRuleType.PRICE_GT, "📈 Цена выше"),
        (AlertRuleType.PRICE_LT, "📉 Цена ниже"),
        (AlertRuleType.PRICE_GT_PCT, "📈 Цена выше на %"),
        (AlertRuleType.PRICE_LT_PCT, "📉 Цена ниже на %"),
        (AlertRuleType.CHANGE_PCT_24H, "📊 Изменение за 24ч")
    ]
    
    for rule, label in rules:
        builder.button(
            text=label,
            callback_data=f"alert_rule_{rule.value}"
        )
    
    builder.adjust(1)
    return builder.as_markup()


def get_alert_actions_keyboard() -> InlineKeyboardMarkup:
    """Действия с алертами"""
    builder = InlineKeyboardBuilder()
    
    # Кнопка веб-приложения
    builder.row(get_web_app_inline_button())
    
    builder.row(
        InlineKeyboardButton(text="➕ Создать алерт", callback_data="create_alert"),
        InlineKeyboardButton(text="📋 Мои алерты", callback_data="my_alerts")
    )
    builder.row(
        InlineKeyboardButton(text="🔔 Настройки уведомлений", callback_data="alert_settings")
    )
    return builder.as_markup()


def get_alert_management_keyboard(alert_id: int, is_active: bool) -> InlineKeyboardMarkup:
    """Управление конкретным алертом"""
    builder = InlineKeyboardBuilder()
    
    if is_active:
        builder.button(
            text="⏸️ Отключить",
            callback_data=f"alert_toggle_{alert_id}"
        )
    else:
        builder.button(
            text="▶️ Включить",
            callback_data=f"alert_toggle_{alert_id}"
        )
    
    builder.button(
        text="✏️ Редактировать",
        callback_data=f"alert_edit_{alert_id}"
    )
    builder.button(
        text="🗑️ Удалить",
        callback_data=f"alert_delete_{alert_id}"
    )
    
    builder.adjust(1)
    return builder.as_markup()


def get_auto_delete_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура выбора автоматического удаления"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Да, удалить после срабатывания", callback_data="auto_delete_yes"),
        InlineKeyboardButton(text="❌ Нет, оставить активным", callback_data="auto_delete_no")
    )
    return builder.as_markup()


def get_alert_creation_method_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура выбора способа создания алерта"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🔗 По ссылке на подарок", callback_data="alert_create_by_link"),
        InlineKeyboardButton(text="✏️ Ввести вручную", callback_data="alert_create_manual")
    )
    return builder.as_markup()


def get_portfolio_actions_keyboard() -> InlineKeyboardMarkup:
    """Действия с портфелем"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="📊 Обновить", callback_data="portfolio_refresh"),
        InlineKeyboardButton(text="📋 Все позиции", callback_data="portfolio_all_positions")
    )
    builder.row(
        InlineKeyboardButton(text="🔒 Закрытые позиции", callback_data="portfolio_closed_positions"),
        InlineKeyboardButton(text="💎 Прибыль", callback_data="portfolio_profit")
    )
  
    builder.row(
        InlineKeyboardButton(text="📈 Топ роста", callback_data="portfolio_top_gainers"),
        InlineKeyboardButton(text="📉 Топ падения", callback_data="portfolio_top_losers")
    )
    return builder.as_markup()


def get_position_actions_keyboard(position_id: int, is_closed: bool = False) -> InlineKeyboardMarkup:
    """Действия с позицией"""
    builder = InlineKeyboardBuilder()
    
    if not is_closed:
        builder.row(
            InlineKeyboardButton(text="✏️ Редактировать", callback_data=f"edit_pos_{position_id}"),
            InlineKeyboardButton(text="🔒 Закрыть", callback_data=f"close_pos_{position_id}")
        )
        builder.row(
            InlineKeyboardButton(text="🗑️ Удалить", callback_data=f"del_pos_{position_id}")
        )
    else:
        builder.row(
            InlineKeyboardButton(text="📊 Детали", callback_data=f"details_pos_{position_id}")
        )
    
    return builder.as_markup()


def get_export_type_keyboard() -> InlineKeyboardMarkup:
    """Типы экспорта"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="📄 CSV файл", callback_data="export_csv"),
        InlineKeyboardButton(text="📊 График PNG", callback_data="export_png")
    )
    return builder.as_markup()


def get_confirmation_keyboard(action: str, item_id: Optional[int] = None) -> InlineKeyboardMarkup:
    """Клавиатура подтверждения действия"""
    builder = InlineKeyboardBuilder()
    
    confirm_data = f"confirm_{action}"
    cancel_data = f"cancel_{action}"
    
    if item_id:
        confirm_data += f"_{item_id}"
        cancel_data += f"_{item_id}"
    
    builder.row(
        InlineKeyboardButton(text="✅ Подтвердить", callback_data=confirm_data),
        InlineKeyboardButton(text="❌ Отмена", callback_data=cancel_data)
    )
    return builder.as_markup()


def get_pagination_keyboard(
    page: int, 
    total_pages: int, 
    callback_prefix: str
) -> InlineKeyboardMarkup:
    """Клавиатура пагинации"""
    builder = InlineKeyboardBuilder()
    
    buttons = []
    
    # Кнопка "назад"
    if page > 1:
        buttons.append(InlineKeyboardButton(
            text="⬅️", 
            callback_data=f"{callback_prefix}_page_{page - 1}"
        ))
    
    # Текущая страница
    buttons.append(InlineKeyboardButton(
        text=f"{page}/{total_pages}", 
        callback_data="current_page"
    ))
    
    # Кнопка "вперёд"
    if page < total_pages:
        buttons.append(InlineKeyboardButton(
            text="➡️", 
            callback_data=f"{callback_prefix}_page_{page + 1}"
        ))
    
    if buttons:
        builder.row(*buttons)
    
    return builder.as_markup()


def get_asset_search_keyboard(assets: List[dict], page: int = 1) -> InlineKeyboardMarkup:
    """Клавиатура поиска активов"""
    builder = InlineKeyboardBuilder()
    
    # Активы на текущей странице
    items_per_page = 8
    start_idx = (page - 1) * items_per_page
    end_idx = start_idx + items_per_page
    page_assets = assets[start_idx:end_idx]
    
    for asset in page_assets:
        rarity_emoji = "💎" if asset.get("rarity") == "Legendary" else "🎁"
        builder.button(
            text=f"{rarity_emoji} {asset['name']}",
            callback_data=f"select_asset_{asset['id']}"
        )
    
    builder.adjust(1)
    
    # Пагинация
    total_pages = (len(assets) + items_per_page - 1) // items_per_page
    if total_pages > 1:
        pagination = get_pagination_keyboard(page, total_pages, "asset_search")
        builder.attach(InlineKeyboardBuilder.from_markup(pagination))
    
    return builder.as_markup()


def get_gift_name_keyboard(gift_names: List[str], page: int = 1) -> InlineKeyboardMarkup:
    """Клавиатура выбора названия подарка"""
    builder = InlineKeyboardBuilder()
    
    # Названия подарков на текущей странице
    items_per_page = 8
    start_idx = (page - 1) * items_per_page
    end_idx = start_idx + items_per_page
    page_gift_names = gift_names[start_idx:end_idx]
    
    for gift_name in page_gift_names:
        builder.button(
            text=f"🎁 {gift_name}",
            callback_data=f"select_gift_name_{gift_name}"
        )
    
    builder.adjust(1)
    
    # Пагинация
    total_pages = (len(gift_names) + items_per_page - 1) // items_per_page
    if total_pages > 1:
        pagination = get_pagination_keyboard(page, total_pages, "gift_name")
        builder.attach(InlineKeyboardBuilder.from_markup(pagination))
    
    return builder.as_markup()


def get_gift_model_keyboard(gift_models: List[str], page: int = 1) -> InlineKeyboardMarkup:
    """Клавиатура выбора модели подарка"""
    builder = InlineKeyboardBuilder()
    
    # Модели подарков на текущей странице
    items_per_page = 8
    start_idx = (page - 1) * items_per_page
    end_idx = start_idx + items_per_page
    page_gift_models = gift_models[start_idx:end_idx]
    
    for gift_model in page_gift_models:
        builder.button(
            text=f"🎨 {gift_model}",
            callback_data=f"select_gift_model_{gift_model}"
        )
    
    builder.adjust(1)
    
    # Кнопка "Назад"
    builder.button(
        text="🔙 Назад к названию подарка",
        callback_data="back_to_gift_name"
    )
    
    # Пагинация
    total_pages = (len(gift_models) + items_per_page - 1) // items_per_page
    if total_pages > 1:
        pagination = get_pagination_keyboard(page, total_pages, "gift_model")
        builder.attach(InlineKeyboardBuilder.from_markup(pagination))
    
    return builder.as_markup()


def get_gift_background_keyboard(gift_backgrounds: List[str], page: int = 1) -> InlineKeyboardMarkup:
    """Клавиатура выбора фона подарка"""
    builder = InlineKeyboardBuilder()
    
    # Фоны подарков на текущей странице
    items_per_page = 8
    start_idx = (page - 1) * items_per_page
    end_idx = start_idx + items_per_page
    page_gift_backgrounds = gift_backgrounds[start_idx:end_idx]
    
    for gift_background in page_gift_backgrounds:
        builder.button(
            text=f"🖼️ {gift_background}",
            callback_data=f"select_gift_background_{gift_background}"
        )
    
    builder.adjust(1)
    
    # Кнопка "Назад"
    builder.button(
        text="🔙 Назад к модели подарка",
        callback_data="back_to_gift_model"
    )
    
    # Пагинация
    total_pages = (len(gift_backgrounds) + items_per_page - 1) // items_per_page
    if total_pages > 1:
        pagination = get_pagination_keyboard(page, total_pages, "gift_background")
        builder.attach(InlineKeyboardBuilder.from_markup(pagination))
    
    return builder.as_markup()


def get_batch_processing_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для пакетной обработки продаж"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🚀 Начать обработку", callback_data="start_batch_processing"),
        InlineKeyboardButton(text="📦 Добавить еще", callback_data="add_more_sales")
    )
    builder.row(
        InlineKeyboardButton(text="❌ Отменить", callback_data="cancel_batch_processing")
    )
    return builder.as_markup()


def get_start_processing_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для начала обработки пакета"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🚀 Начать ввод данных", callback_data="start_data_input"),
        InlineKeyboardButton(text="📋 Просмотреть пакет", callback_data="view_batch")
    )
    builder.row(
        InlineKeyboardButton(text="❌ Отменить заполнение", callback_data="cancel_batch_processing")
    )
    return builder.as_markup()


def get_remove_from_batch_keyboard(index: int) -> InlineKeyboardMarkup:
    """Клавиатура для сообщения о добавлении продажи: удалить конкретную позицию из пакета"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🗑️ Удалить из пакета", callback_data=f"remove_sale_{index}")
    )
    return builder.as_markup()


def get_batch_confirmation_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для подтверждения пакета продаж"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Подтвердить все", callback_data="confirm_all_sales"),
        InlineKeyboardButton(text="❌ Отменить", callback_data="cancel_batch_processing")
    )
    return builder.as_markup()


def get_gifts_menu_keyboard() -> InlineKeyboardMarkup:
    """Меню действий с подарками"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🎁 Мои подарки", callback_data="my_gifts"),
        InlineKeyboardButton(text="🔍 Поиск подарков", callback_data="search_gifts")
    )
    builder.row(
        InlineKeyboardButton(text="📊 Статистика", callback_data="gifts_stats"),
        InlineKeyboardButton(text="🔄 Обновить", callback_data="refresh_gifts")
    )
    return builder.as_markup()


def get_gifts_filter_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура фильтров для подарков"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🎯 Все подарки", callback_data="gifts_filter_all"),
        InlineKeyboardButton(text="⭐ Закрепленные", callback_data="gifts_filter_pinned")
    )
    builder.row(
        InlineKeyboardButton(text="💎 Апгрейженные", callback_data="gifts_filter_upgraded"),
        InlineKeyboardButton(text="📈 С ценой", callback_data="gifts_filter_priced")
    )
    builder.row(
        InlineKeyboardButton(text="🔍 Выбрать коллекцию", callback_data="gifts_filter_collection")
    )
    return builder.as_markup()


def get_gifts_actions_keyboard(has_more: bool = False, offset: int = 0) -> InlineKeyboardMarkup:
    """Клавиатура действий со списком подарков"""
    builder = InlineKeyboardBuilder()
    
    # Навигация
    nav_buttons = []
    if offset > 0:
        nav_buttons.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"gifts_page_{max(0, offset - 20)}"))
    
    if has_more:
        nav_buttons.append(InlineKeyboardButton(text="➡️ Далее", callback_data=f"gifts_page_{offset + 20}"))
    
    if nav_buttons:
        builder.row(*nav_buttons)
    
    # Основные действия
    builder.row(
        InlineKeyboardButton(text="🔄 Обновить", callback_data="refresh_gifts"),
        InlineKeyboardButton(text="🎯 Фильтры", callback_data="gifts_filters")
    )
    
    builder.row(
        InlineKeyboardButton(text="🏠 В меню", callback_data="back_to_main")
    )
    
    return builder.as_markup()


def get_collection_search_keyboard(collections: List[str], page: int = 1) -> InlineKeyboardMarkup:
    """Клавиатура выбора коллекции"""
    builder = InlineKeyboardBuilder()
    
    # Коллекции на текущей странице
    items_per_page = 8
    start_idx = (page - 1) * items_per_page
    end_idx = start_idx + items_per_page
    page_collections = collections[start_idx:end_idx]
    
    for collection in page_collections:
        builder.button(
            text=f"📦 {collection}",
            callback_data=f"select_collection_{collection}"
        )
    
    builder.adjust(1)
    
    # Кнопка "Все коллекции"
    builder.row(
        InlineKeyboardButton(text="🎯 Все коллекции", callback_data="gifts_filter_all")
    )
    
    # Пагинация
    total_pages = (len(collections) + items_per_page - 1) // items_per_page
    if total_pages > 1:
        pagination = get_pagination_keyboard(page, total_pages, "collections")
        builder.attach(InlineKeyboardBuilder.from_markup(pagination))
    
    return builder.as_markup()