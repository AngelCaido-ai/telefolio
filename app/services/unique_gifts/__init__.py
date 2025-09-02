"""
Unique User Gifts Service

Микросервисная архитектура для работы с уникальными подарками пользователей.
Состоит из двух основных компонентов:
1. Unique Gifts API - основная бизнес-логика
2. Gifts Data Service - userbot с Telegram сессией
"""

from .api.main import UniqueGiftsAPI
from .data_service.main import GiftsDataService

__all__ = ["UniqueGiftsAPI", "GiftsDataService"]
