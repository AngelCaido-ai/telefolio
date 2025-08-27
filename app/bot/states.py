"""
Состояния FSM для диалогов бота
"""
from aiogram.fsm.state import State, StatesGroup


class AddPositionStates(StatesGroup):
    """Состояния добавления позиции"""
    waiting_for_asset = State()
    waiting_for_quantity = State()
    waiting_for_price = State()
    waiting_for_fee = State()
    confirmation = State()


class EditPositionStates(StatesGroup):
    """Состояния редактирования позиции"""
    waiting_for_position = State()
    waiting_for_field = State()
    waiting_for_value = State()
    confirmation = State()


class CreateAlertStates(StatesGroup):
    """Состояния создания алерта"""
    waiting_for_asset = State()
    waiting_for_rule_type = State()
    waiting_for_threshold = State()
    waiting_for_currency = State()
    confirmation = State()


class SettingsStates(StatesGroup):
    """Состояния настроек"""
    waiting_for_base_currency = State()
    waiting_for_fee_rate = State()
    confirmation = State()
