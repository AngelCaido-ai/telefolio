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


def get_main_menu() -> ReplyKeyboardMarkup:
    """Главное меню бота"""
    builder = ReplyKeyboardBuilder()
    builder.row(
        KeyboardButton(text="📊 Портфель"),
        KeyboardButton(text="➕ Добавить позицию")
    )
    builder.row(
        KeyboardButton(text="🔔 Алерты"),
        KeyboardButton(text="📈 Экспорт")
    )
    builder.row(
        KeyboardButton(text="⚙️ Настройки"),
        KeyboardButton(text="❓ Помощь")
    )
    return builder.as_markup(resize_keyboard=True)


def get_currency_keyboard(selected: Optional[Currency] = None) -> InlineKeyboardMarkup:
    """Клавиатура выбора валюты"""
    builder = InlineKeyboardBuilder()
    
    currencies = [
        (Currency.STARS, "⭐ Stars"),
        (Currency.TON, "💎 TON"),
        (Currency.EUR, "🇪🇺 EUR"),
        (Currency.USD, "🇺🇸 USD")
    ]
    
    for currency, label in currencies:
        if currency == selected:
            label = f"✅ {label}"
        builder.button(
            text=label,
            callback_data=f"currency_{currency.value}"
        )
    
    builder.adjust(2)
    return builder.as_markup()


def get_alert_rule_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура типов правил алертов"""
    builder = InlineKeyboardBuilder()
    
    rules = [
        (AlertRuleType.PRICE_GT, "📈 Цена выше"),
        (AlertRuleType.PRICE_LT, "📉 Цена ниже"),
        (AlertRuleType.CHANGE_PCT_24H, "📊 Изменение за 24ч")
    ]
    
    for rule, label in rules:
        builder.button(
            text=label,
            callback_data=f"alert_rule_{rule.value}"
        )
    
    builder.adjust(1)
    return builder.as_markup()


def get_portfolio_actions_keyboard() -> InlineKeyboardMarkup:
    """Действия с портфелем"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="📊 Обновить", callback_data="portfolio_refresh"),
        InlineKeyboardButton(text="💰 По валютам", callback_data="portfolio_by_currency")
    )
    builder.row(
        InlineKeyboardButton(text="📈 Топ роста", callback_data="portfolio_top_gainers"),
        InlineKeyboardButton(text="📉 Топ падения", callback_data="portfolio_top_losers")
    )
    return builder.as_markup()


def get_position_actions_keyboard(position_id: int) -> InlineKeyboardMarkup:
    """Действия с позицией"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✏️ Редактировать", callback_data=f"edit_pos_{position_id}"),
        InlineKeyboardButton(text="🗑️ Удалить", callback_data=f"del_pos_{position_id}")
    )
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
