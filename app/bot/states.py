"""
Состояния FSM для диалогов бота
"""
from aiogram.fsm.state import State, StatesGroup


class AddPositionStates(StatesGroup):
    """Состояния добавления позиции"""
    waiting_for_gift_name = State()  # Выбор названия подарка
    waiting_for_gift_model = State()  # Выбор модели подарка
    waiting_for_gift_background = State()  # Выбор фона подарка
    waiting_for_asset = State()  # Для обратной совместимости
    waiting_for_telegram_link = State()  # Новое состояние для парсинга ссылки
    waiting_for_quantity = State()
    waiting_for_currency_choice = State()  # Выбор действия с валютой
    waiting_for_price_currency = State()  # Выбор валюты для цены
    waiting_for_price = State()
    confirmation = State()


class EditPositionStates(StatesGroup):
    """Состояния редактирования позиции"""
    waiting_for_position = State()
    waiting_for_field = State()
    waiting_for_value = State()
    confirmation = State()


class CreateAlertStates(StatesGroup):
    """Состояния создания алерта"""
    waiting_for_creation_method = State()  # Выбор способа создания: ссылка или вручную
    waiting_for_telegram_link = State()    # Ввод ссылки на подарок
    waiting_for_asset = State()            # Ввод параметров актива вручную
    waiting_for_rule_type = State()
    waiting_for_threshold = State()
    waiting_for_currency = State()
    waiting_for_auto_delete = State()
    confirmation = State()


class SettingsStates(StatesGroup):
    """Состояния настроек"""
    waiting_for_base_currency = State()
    confirmation = State()


class ResetStates(StatesGroup):
    """Состояния сброса данных"""
    confirm_reset_stats = State()
    confirm_reset_portfolio = State()


class ClosePositionStates(StatesGroup):
    """Состояния закрытия позиции"""
    waiting_for_sell_price = State()
    waiting_for_sell_currency = State()
    waiting_for_note = State()
    confirmation = State()


class SaleHandlerStates(StatesGroup):
    """Состояния для обработки продажи"""
    waiting_for_buy_price = State()           # Цена покупки для одной позиции
    waiting_for_quantity = State()            # Количество для позиции
    waiting_for_commission = State()          # Комиссия за покупку
    waiting_for_purchase_date = State()       # Дата покупки
    waiting_for_note = State()                # Заметка к позиции
    batch_processing = State()                # Обработка пакета продаж
    waiting_for_batch_confirmation = State()  # Подтверждение пакета