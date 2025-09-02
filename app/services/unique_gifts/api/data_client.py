"""
HTTP клиент для взаимодействия с Gifts Data Service
"""
import aiohttp
import asyncio
import logging
from typing import Optional, Dict, Any
from datetime import datetime, timedelta

from models import (
    RawGiftsRequest, RawGiftsResponse, 
    UpgradedGiftRequest, UpgradedGiftResponse,
    GiftsCountRequest, GiftsCountResponse
)
from exceptions import ServiceUnavailableError, ValidationError

logger = logging.getLogger(__name__)


class DataServiceClient:
    """
    HTTP клиент для взаимодействия с Gifts Data Service
    
    Обеспечивает:
    - Ретраи при временных ошибках
    - Таймауты
    - Обработка FloodWait
    - Circuit breaker паттерн
    """
    
    def __init__(
        self,
        base_url: str,
        timeout: int = 30,
        max_retries: int = 3,
        retry_delay: float = 1.0,
        circuit_breaker_threshold: int = 5,
        circuit_breaker_timeout: int = 60
    ):
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        
        # Circuit breaker
        self.circuit_breaker_threshold = circuit_breaker_threshold
        self.circuit_breaker_timeout = circuit_breaker_timeout
        self.failure_count = 0
        self.last_failure_time: Optional[datetime] = None
        self.circuit_open = False
        
        # HTTP сессия
        self._session: Optional[aiohttp.ClientSession] = None
    
    @property
    def session(self) -> aiohttp.ClientSession:
        """Получить HTTP сессию (lazy initialization)"""
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=self.timeout)
            self._session = aiohttp.ClientSession(
                timeout=timeout,
                headers={
                    "User-Agent": "UniqueGiftsAPI/1.0",
                    "Accept": "application/json",
                    "Content-Type": "application/json"
                }
            )
        return self._session
    
    async def get_chat_gifts(
        self,
        user: str,
        visibility: str = "shown",
        exclude_upgraded: bool = False,
        only_upgraded: bool = False,
        limit: int = 100,
        offset: int = 0
    ) -> RawGiftsResponse:
        """
        Получить подарки чата пользователя
        
        Args:
            user: ID или username пользователя
            visibility: Видимость подарков (shown/hidden)
            exclude_upgraded: Исключить апгрейженные подарки
            only_upgraded: Только апгрейженные подарки
            limit: Максимальное количество результатов
            offset: Смещение для пагинации
            
        Returns:
            Ответ с подарками пользователя
            
        Raises:
            ServiceUnavailableError: Сервис недоступен
            ValidationError: Неверные параметры запроса
        """
        request = RawGiftsRequest(
            user=user,
            visibility=visibility,
            exclude_upgraded=exclude_upgraded,
            only_upgraded=only_upgraded,
            limit=limit,
            offset=offset
        )
        
        params = request.model_dump(exclude_none=True)
        return await self._make_request("GET", "/raw/chat-gifts", params=params, response_model=RawGiftsResponse)
    
    async def get_upgraded_gift(self, slug: str) -> UpgradedGiftResponse:
        """
        Получить детализацию апгрейженного подарка
        
        Args:
            slug: Slug подарка
            
        Returns:
            Детализация подарка
        """
        request = UpgradedGiftRequest(slug=slug)
        params = request.model_dump()
        
        return await self._make_request("GET", "/raw/upgraded-gift", params=params, response_model=UpgradedGiftResponse)
    
    async def get_chat_gifts_count(self, user: str, visibility: str = "shown") -> GiftsCountResponse:
        """
        Получить количество подарков пользователя
        
        Args:
            user: ID или username пользователя
            visibility: Видимость подарков
            
        Returns:
            Количество подарков
        """
        request = GiftsCountRequest(user=user, visibility=visibility)
        params = request.model_dump()
        
        return await self._make_request("GET", "/raw/chat-gifts-count", params=params, response_model=GiftsCountResponse)
    
    async def health_check(self) -> bool:
        """
        Проверка здоровья Data Service
        
        Returns:
            True если сервис доступен
        """
        try:
            await self._make_request("GET", "/health", timeout=5)
            return True
        except Exception:
            return False
    
    async def _make_request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        json_data: Optional[Dict[str, Any]] = None,
        response_model: Optional[type] = None,
        timeout: Optional[int] = None
    ) -> Any:
        """
        Выполнить HTTP запрос с ретраями и circuit breaker
        
        Args:
            method: HTTP метод
            path: Путь запроса
            params: Параметры запроса
            json_data: JSON данные
            response_model: Модель для десериализации ответа
            timeout: Таймаут запроса
            
        Returns:
            Десериализованный ответ или None
            
        Raises:
            ServiceUnavailableError: Сервис недоступен
            ValidationError: Ошибка валидации
        """
        # Проверяем circuit breaker
        if self._is_circuit_open():
            raise ServiceUnavailableError("Data service circuit breaker is open")
        
        url = f"{self.base_url}{path}"
        request_timeout = timeout or self.timeout
        
        last_exception = None
        
        for attempt in range(self.max_retries + 1):
            try:
                # Добавляем задержку между попытками
                if attempt > 0:
                    await asyncio.sleep(self.retry_delay * attempt)
                
                async with self.session.request(
                    method=method,
                    url=url,
                    params=params,
                    json=json_data,
                    timeout=aiohttp.ClientTimeout(total=request_timeout)
                ) as response:
                    
                    # Логируем запрос
                    logger.debug(f"{method} {url} -> {response.status}")
                    
                    if response.status == 200:
                        # Успешный ответ - сбрасываем circuit breaker
                        self._reset_circuit_breaker()
                        
                        if response_model:
                            data = await response.json()
                            return response_model(**data)
                        else:
                            return await response.json()
                    
                    elif response.status == 400:
                        # Ошибка валидации - не ретраим
                        error_data = await response.json() if response.content_type == "application/json" else {}
                        raise ValidationError(f"Validation error: {error_data}")
                    
                    elif response.status == 429:
                        # Rate limiting / FloodWait - специальная обработка
                        retry_after = response.headers.get('Retry-After')
                        if retry_after:
                            wait_time = int(retry_after)
                            logger.warning(f"Rate limited, waiting {wait_time} seconds")
                            await asyncio.sleep(wait_time)
                            continue
                        else:
                            # Экспоненциальная задержка
                            wait_time = self.retry_delay * (2 ** attempt)
                            await asyncio.sleep(wait_time)
                            continue
                    
                    elif response.status >= 500:
                        # Серверная ошибка - ретраим
                        error_text = await response.text()
                        last_exception = ServiceUnavailableError(
                            f"Server error {response.status}: {error_text}"
                        )
                    
                    else:
                        # Другие ошибки клиента - не ретраим
                        error_text = await response.text()
                        raise ServiceUnavailableError(
                            f"HTTP error {response.status}: {error_text}"
                        )
            
            except asyncio.TimeoutError:
                last_exception = ServiceUnavailableError("Request timeout")
                logger.warning(f"Request timeout on attempt {attempt + 1}")
            
            except aiohttp.ClientError as e:
                last_exception = ServiceUnavailableError(f"Connection error: {e}")
                logger.warning(f"Connection error on attempt {attempt + 1}: {e}")
            
            except Exception as e:
                last_exception = e
                logger.error(f"Unexpected error on attempt {attempt + 1}: {e}")
        
        # Все попытки исчерпаны
        self._record_failure()
        
        if last_exception:
            raise last_exception
        else:
            raise ServiceUnavailableError("All retry attempts failed")
    
    def _is_circuit_open(self) -> bool:
        """Проверить, открыт ли circuit breaker"""
        if not self.circuit_open:
            return False
        
        # Проверяем, можно ли закрыть circuit breaker
        if self.last_failure_time:
            time_since_failure = (datetime.now() - self.last_failure_time).total_seconds()
            if time_since_failure >= self.circuit_breaker_timeout:
                self.circuit_open = False
                return False
        
        return True
    
    def _record_failure(self):
        """Записать ошибку для circuit breaker"""
        self.failure_count += 1
        self.last_failure_time = datetime.now()
        
        if self.failure_count >= self.circuit_breaker_threshold:
            self.circuit_open = True
            logger.warning("Data service circuit breaker opened")
    
    def _reset_circuit_breaker(self):
        """Сбросить circuit breaker после успешного запроса"""
        if self.failure_count > 0 or self.circuit_open:
            self.failure_count = 0
            self.circuit_open = False
            self.last_failure_time = None
            logger.info("Data service circuit breaker reset")
    
    def get_stats(self) -> Dict[str, Any]:
        """Получить статистику клиента"""
        return {
            "circuit_open": self.circuit_open,
            "failure_count": self.failure_count,
            "last_failure_time": self.last_failure_time.isoformat() if self.last_failure_time else None,
            "base_url": self.base_url,
            "max_retries": self.max_retries,
            "timeout": self.timeout
        }
    
    async def close(self):
        """Закрыть HTTP сессию"""
        if self._session and not self._session.closed:
            await self._session.close()
