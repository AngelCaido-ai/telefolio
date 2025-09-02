"""
Обработчик FloodWait ошибок для Telegram API
"""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class FloodWaitInfo:
    """Информация о FloodWait"""
    wait_until: datetime
    wait_seconds: int
    method: str
    error_message: str
    attempt_count: int = 1


class FloodWaitHandler:
    """
    Обработчик FloodWait ошибок с возможностями:
    - Глобальный семафор запросов
    - Экспоненциальный backoff
    - Статистика и мониторинг
    - Адаптивные лимиты
    """
    
    def __init__(
        self,
        max_wait_time: int = 300,  # 5 минут максимум
        global_rate_limit: int = 10,  # 10 запросов в минуту
        backoff_multiplier: float = 1.5,
        max_concurrent_requests: int = 3
    ):
        self.max_wait_time = max_wait_time
        self.global_rate_limit = global_rate_limit
        self.backoff_multiplier = backoff_multiplier
        
        # Семафор для ограничения параллельных запросов
        self.semaphore = asyncio.Semaphore(max_concurrent_requests)
        
        # Активные FloodWait
        self.active_floods: Dict[str, FloodWaitInfo] = {}
        self.global_flood_until: Optional[datetime] = None
        
        # Статистика
        self.flood_count = 0
        self.total_wait_time = 0
        self.last_request_time: Optional[datetime] = None
        self.request_times: list = []  # Для подсчета rate limit
        
        # Адаптивные настройки
        self.adaptive_delays = {}
        self.success_count = 0
        self.consecutive_floods = 0
    
    async def acquire_request_slot(self) -> bool:
        """
        Получить слот для выполнения запроса
        
        Returns:
            True если можно выполнять запрос
        """
        # Проверяем глобальный FloodWait
        if await self.should_wait():
            return False
        
        # Проверяем rate limit
        if not self._check_rate_limit():
            return False
        
        # Получаем семафор
        await self.semaphore.acquire()
        
        # Записываем время запроса
        self.last_request_time = datetime.now()
        self.request_times.append(self.last_request_time)
        
        # Очищаем старые записи (старше минуты)
        cutoff = self.last_request_time - timedelta(minutes=1)
        self.request_times = [t for t in self.request_times if t > cutoff]
        
        return True
    
    def release_request_slot(self):
        """Освободить слот запроса"""
        try:
            self.semaphore.release()
        except ValueError:
            # Семафор уже освобожден
            pass
    
    async def handle_flood_wait(self, error: Exception):
        """
        Обработать FloodWait ошибку
        
        Args:
            error: Исключение FloodWait
        """
        # Извлекаем время ожидания из ошибки
        wait_seconds = self._extract_wait_time(error)
        
        if wait_seconds > self.max_wait_time:
            logger.error(f"FloodWait too long: {wait_seconds}s, max allowed: {self.max_wait_time}s")
            wait_seconds = self.max_wait_time
        
        # Применяем backoff для повторных флудов
        if self.consecutive_floods > 0:
            wait_seconds = int(wait_seconds * (self.backoff_multiplier ** self.consecutive_floods))
            wait_seconds = min(wait_seconds, self.max_wait_time)
        
        method = getattr(error, 'method', 'unknown')
        
        # Создаем информацию о флуде
        flood_info = FloodWaitInfo(
            wait_until=datetime.now() + timedelta(seconds=wait_seconds),
            wait_seconds=wait_seconds,
            method=method,
            error_message=str(error),
            attempt_count=self.active_floods.get(method, FloodWaitInfo(
                datetime.now(), 0, method, ""
            )).attempt_count + 1
        )
        
        self.active_floods[method] = flood_info
        self.global_flood_until = flood_info.wait_until
        
        # Обновляем статистику
        self.flood_count += 1
        self.total_wait_time += wait_seconds
        self.consecutive_floods += 1
        
        logger.warning(
            f"FloodWait triggered: {wait_seconds}s for {method} "
            f"(attempt #{flood_info.attempt_count})"
        )
        
        # Адаптивная задержка для метода
        self.adaptive_delays[method] = max(
            self.adaptive_delays.get(method, 0) * 1.2,
            wait_seconds * 0.1
        )
    
    async def should_wait(self) -> bool:
        """
        Проверить, нужно ли ждать из-за FloodWait
        
        Returns:
            True если нужно ждать
        """
        now = datetime.now()
        
        # Проверяем глобальный флуд
        if self.global_flood_until and now < self.global_flood_until:
            return True
        
        # Очищаем истекшие флуды
        expired_methods = []
        for method, flood_info in self.active_floods.items():
            if now >= flood_info.wait_until:
                expired_methods.append(method)
        
        for method in expired_methods:
            del self.active_floods[method]
            logger.info(f"FloodWait expired for {method}")
        
        # Сбрасываем глобальный флуд если все истекли
        if not self.active_floods:
            self.global_flood_until = None
            if self.consecutive_floods > 0:
                logger.info("All FloodWaits cleared")
                self.consecutive_floods = 0
        
        return len(self.active_floods) > 0
    
    async def get_wait_time(self) -> int:
        """
        Получить оставшееся время ожидания
        
        Returns:
            Время ожидания в секундах
        """
        if not await self.should_wait():
            return 0
        
        now = datetime.now()
        max_wait = 0
        
        for flood_info in self.active_floods.values():
            if flood_info.wait_until > now:
                wait_time = (flood_info.wait_until - now).total_seconds()
                max_wait = max(max_wait, wait_time)
        
        return int(max_wait)
    
    def _extract_wait_time(self, error: Exception) -> int:
        """Извлечь время ожидания из ошибки FloodWait"""
        error_str = str(error).lower()
        
        # Ищем число в сообщении об ошибке
        import re
        match = re.search(r'(\d+)', error_str)
        
        if match:
            return int(match.group(1))
        
        # Если не найдено, возвращаем значение по умолчанию
        logger.warning(f"Could not extract wait time from error: {error}")
        return 60  # 1 минута по умолчанию
    
    def _check_rate_limit(self) -> bool:
        """
        Проверить глобальный rate limit
        
        Returns:
            True если можно выполнять запрос
        """
        now = datetime.now()
        cutoff = now - timedelta(minutes=1)
        
        # Подсчитываем запросы за последнюю минуту
        recent_requests = len([t for t in self.request_times if t > cutoff])
        
        return recent_requests < self.global_rate_limit
    
    def on_request_success(self):
        """Обработать успешный запрос"""
        self.success_count += 1
        
        # Уменьшаем адаптивные задержки при успехе
        for method in self.adaptive_delays:
            self.adaptive_delays[method] *= 0.9
            if self.adaptive_delays[method] < 0.1:
                del self.adaptive_delays[method]
    
    async def get_adaptive_delay(self, method: str) -> float:
        """
        Получить адаптивную задержку для метода
        
        Args:
            method: Название метода API
            
        Returns:
            Задержка в секундах
        """
        return self.adaptive_delays.get(method, 0)
    
    def get_stats(self) -> Dict[str, Any]:
        """Получить статистику FloodWait"""
        return {
            "flood_count": self.flood_count,
            "total_wait_time": self.total_wait_time,
            "average_wait_time": self.total_wait_time / max(self.flood_count, 1),
            "active_floods": len(self.active_floods),
            "consecutive_floods": self.consecutive_floods,
            "success_count": self.success_count,
            "current_rate": len(self.request_times),
            "rate_limit": self.global_rate_limit,
            "adaptive_delays": dict(self.adaptive_delays),
            "global_flood_active": self.global_flood_until is not None,
            "wait_time_remaining": asyncio.create_task(self.get_wait_time()) if asyncio.iscoroutinefunction(self.get_wait_time) else 0
        }
    
    def reset_stats(self):
        """Сбросить статистику"""
        self.flood_count = 0
        self.total_wait_time = 0
        self.success_count = 0
        self.consecutive_floods = 0
        self.adaptive_delays.clear()
        logger.info("FloodWait statistics reset")
    
    async def wait_if_needed(self, method: str = "default"):
        """
        Ждать если необходимо перед выполнением запроса
        
        Args:
            method: Название метода для адаптивной задержки
        """
        # Ждем FloodWait
        while await self.should_wait():
            wait_time = await self.get_wait_time()
            logger.info(f"Waiting {wait_time}s due to FloodWait")
            await asyncio.sleep(min(wait_time, 30))  # Проверяем каждые 30 сек
        
        # Применяем адаптивную задержку
        adaptive_delay = await self.get_adaptive_delay(method)
        if adaptive_delay > 0:
            logger.debug(f"Applying adaptive delay: {adaptive_delay:.2f}s for {method}")
            await asyncio.sleep(adaptive_delay)
