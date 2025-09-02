"""
Исключения для сервиса уникальных подарков
"""


class UniqueGiftsException(Exception):
    """Базовое исключение сервиса уникальных подарков"""
    pass


class ServiceUnavailableError(UniqueGiftsException):
    """Сервис недоступен"""
    pass


class ValidationError(UniqueGiftsException):
    """Ошибка валидации данных"""
    pass


class AuthenticationError(UniqueGiftsException):
    """Ошибка аутентификации"""
    pass


class RateLimitError(UniqueGiftsException):
    """Превышен лимит запросов"""
    def __init__(self, message: str, retry_after: int = 0):
        super().__init__(message)
        self.retry_after = retry_after


class FloodWaitError(RateLimitError):
    """Telegram FloodWait ошибка"""
    pass


class UserNotFoundError(UniqueGiftsException):
    """Пользователь не найден"""
    pass


class AccessDeniedError(UniqueGiftsException):
    """Доступ запрещен"""
    pass


class CacheError(UniqueGiftsException):
    """Ошибка кэширования"""
    pass


class DataProcessingError(UniqueGiftsException):
    """Ошибка обработки данных"""
    pass
