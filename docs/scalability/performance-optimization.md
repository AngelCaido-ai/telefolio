# Оптимизация производительности

## Обзор

Оптимизация производительности включает в себя улучшение кода, архитектуры и конфигурации для достижения максимальной пропускной способности при минимальном использовании ресурсов.

## Оптимизация кода

### 1. Асинхронное программирование

#### Правильное использование async/await

```python
# ❌ Плохо - блокирующие операции
async def bad_example():
    # Синхронная операция блокирует event loop
    result = requests.get("https://api.example.com/data")
    return result.json()

# ✅ Хорошо - асинхронные операции
async def good_example():
    async with aiohttp.ClientSession() as session:
        async with session.get("https://api.example.com/data") as response:
            return await response.json()
```

#### Параллельная обработка

```python
# ❌ Плохо - последовательная обработка
async def process_messages_sequential(messages):
    results = []
    for message in messages:
        result = await process_message(message)
        results.append(result)
    return results

# ✅ Хорошо - параллельная обработка
async def process_messages_parallel(messages):
    tasks = [process_message(message) for message in messages]
    return await asyncio.gather(*tasks)
```

### 2. Кэширование

#### Redis кэш для часто запрашиваемых данных

```python
# app/cache/redis_cache.py
import redis
import json
from typing import Optional, Any
from functools import wraps

redis_client = redis.Redis.from_url(settings.redis_url)

def cache_result(expire_seconds: int = 300):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Создаем ключ кэша
            cache_key = f"{func.__name__}:{hash(str(args) + str(kwargs))}"
            
            # Пытаемся получить из кэша
            cached = await redis_client.get(cache_key)
            if cached:
                return json.loads(cached)
            
            # Выполняем функцию
            result = await func(*args, **kwargs)
            
            # Сохраняем в кэш
            await redis_client.setex(
                cache_key, 
                expire_seconds, 
                json.dumps(result, default=str)
            )
            
            return result
        return wrapper
    return decorator

# Использование
@cache_result(expire_seconds=600)  # Кэш на 10 минут
async def get_user_portfolio(user_id: int):
    # Тяжелый запрос к БД
    db = next(get_db())
    return db.query(Position).filter(Position.user_id == user_id).all()
```

#### In-memory кэш для быстрого доступа

```python
# app/cache/memory_cache.py
from typing import Dict, Any
import time
from threading import RLock

class MemoryCache:
    def __init__(self, default_ttl: int = 300):
        self._cache: Dict[str, tuple] = {}
        self._lock = RLock()
        self._default_ttl = default_ttl
    
    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            if key in self._cache:
                value, expire_time = self._cache[key]
                if time.time() < expire_time:
                    return value
                else:
                    del self._cache[key]
            return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None):
        with self._lock:
            expire_time = time.time() + (ttl or self._default_ttl)
            self._cache[key] = (value, expire_time)
    
    def clear(self):
        with self._lock:
            self._cache.clear()

# Глобальный кэш
memory_cache = MemoryCache()

# Использование
async def get_asset_info(asset_id: int):
    cache_key = f"asset:{asset_id}"
    
    # Проверяем кэш
    cached = memory_cache.get(cache_key)
    if cached:
        return cached
    
    # Загружаем из БД
    db = next(get_db())
    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    
    # Сохраняем в кэш
    memory_cache.set(cache_key, asset, ttl=1800)  # 30 минут
    
    return asset
```

### 3. Батчинг операций

#### Пакетная обработка БД операций

```python
# app/database/batch_operations.py
from sqlalchemy.orm import Session
from typing import List, Dict, Any

class BatchProcessor:
    def __init__(self, db: Session, batch_size: int = 100):
        self.db = db
        self.batch_size = batch_size
        self._batch = []
    
    def add_operation(self, operation: Dict[str, Any]):
        self._batch.append(operation)
        
        if len(self._batch) >= self.batch_size:
            self.flush()
    
    def flush(self):
        if not self._batch:
            return
        
        # Группируем операции по типу
        operations_by_type = {}
        for op in self._batch:
            op_type = op['type']
            if op_type not in operations_by_type:
                operations_by_type[op_type] = []
            operations_by_type[op_type].append(op)
        
        # Выполняем операции пакетами
        for op_type, operations in operations_by_type.items():
            if op_type == 'insert':
                self._batch_insert(operations)
            elif op_type == 'update':
                self._batch_update(operations)
            elif op_type == 'delete':
                self._batch_delete(operations)
        
        self.db.commit()
        self._batch.clear()
    
    def _batch_insert(self, operations: List[Dict]):
        # Bulk insert
        objects = [op['data'] for op in operations]
        self.db.bulk_insert_mappings(Model, objects)
    
    def _batch_update(self, operations: List[Dict]):
        # Bulk update
        for op in operations:
            self.db.query(Model).filter(
                Model.id == op['id']
            ).update(op['data'])
    
    def _batch_delete(self, operations: List[Dict]):
        # Bulk delete
        ids = [op['id'] for op in operations]
        self.db.query(Model).filter(Model.id.in_(ids)).delete()

# Использование
async def process_sales_batch(sales_data: List[Dict]):
    db = next(get_db())
    processor = BatchProcessor(db)
    
    try:
        for sale in sales_data:
            processor.add_operation({
                'type': 'insert',
                'data': sale
            })
        
        processor.flush()
    finally:
        db.close()
```

### 4. Оптимизация SQL запросов

#### Избегание N+1 проблем

```python
# ❌ Плохо - N+1 запросы
async def get_users_with_positions():
    db = next(get_db())
    users = db.query(User).all()
    
    for user in users:
        # Отдельный запрос для каждого пользователя
        user.positions = db.query(Position).filter(
            Position.user_id == user.id
        ).all()
    
    return users

# ✅ Хорошо - один запрос с JOIN
async def get_users_with_positions():
    db = next(get_db())
    users = db.query(User).options(
        joinedload(User.positions)
    ).all()
    return users
```

#### Использование индексов

```python
# app/database/models.py
from sqlalchemy import Index

class Position(Base):
    __tablename__ = 'positions'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    asset_id = Column(Integer, ForeignKey('assets.id'), nullable=False)
    is_closed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Составной индекс для частых запросов
    __table_args__ = (
        Index('idx_user_asset_closed', 'user_id', 'asset_id', 'is_closed'),
        Index('idx_user_created', 'user_id', 'created_at'),
    )
```

#### Оптимизация запросов

```python
# ❌ Плохо - неэффективный запрос
async def get_user_positions(user_id: int):
    db = next(get_db())
    # Загружает все поля
    positions = db.query(Position).filter(
        Position.user_id == user_id
    ).all()
    return positions

# ✅ Хорошо - оптимизированный запрос
async def get_user_positions(user_id: int):
    db = next(get_db())
    # Загружает только нужные поля
    positions = db.query(
        Position.id,
        Position.asset_id,
        Position.qty,
        Position.buy_price
    ).filter(
        Position.user_id == user_id,
        Position.is_closed == False
    ).all()
    return positions
```

## Оптимизация архитектуры

### 1. Микросервисная архитектура

#### Выделение тяжелых операций

```python
# app/services/portfolio_service.py
class PortfolioService:
    def __init__(self):
        self.celery_app = celery_app
    
    async def calculate_portfolio_value(self, user_id: int):
        # Асинхронная задача для тяжелых вычислений
        task = self.celery_app.send_task(
            'calculate_portfolio_value',
            args=[user_id]
        )
        return task.id
    
    async def get_portfolio_value(self, task_id: str):
        # Получение результата
        result = self.celery_app.AsyncResult(task_id)
        return result.get()
```

#### Celery задачи

```python
# app/jobs/tasks/portfolio_tasks.py
from celery import Celery

celery_app = Celery('telefolio')

@celery_app.task
def calculate_portfolio_value(user_id: int):
    """Тяжелая задача расчета портфеля"""
    db = next(get_db())
    
    try:
        # Сложные вычисления
        positions = db.query(Position).filter(
            Position.user_id == user_id,
            Position.is_closed == False
        ).all()
        
        total_value = 0
        for position in positions:
            # Получение текущей цены
            current_price = get_current_price(position.asset_id)
            total_value += position.qty * current_price
        
        return total_value
    finally:
        db.close()
```

### 2. Кэширование на уровне приложения

#### Кэш для статических данных

```python
# app/cache/static_cache.py
class StaticDataCache:
    def __init__(self):
        self._assets_cache = None
        self._last_update = None
        self._cache_ttl = 3600  # 1 час
    
    async def get_assets(self):
        if self._should_refresh():
            await self._refresh_assets()
        return self._assets_cache
    
    def _should_refresh(self):
        if self._assets_cache is None:
            return True
        
        if self._last_update is None:
            return True
        
        return time.time() - self._last_update > self._cache_ttl
    
    async def _refresh_assets(self):
        db = next(get_db())
        try:
            self._assets_cache = db.query(Asset).filter(
                Asset.is_active == True
            ).all()
            self._last_update = time.time()
        finally:
            db.close()

# Глобальный кэш
static_cache = StaticDataCache()
```

### 3. Оптимизация FSM

#### Минимальное использование FSM

```python
# ❌ Плохо - FSM для простых операций
class SimpleStates(StatesGroup):
    waiting_for_input = State()

@router.message(SimpleStates.waiting_for_input)
async def handle_input(message: Message, state: FSMContext):
    # Простая обработка
    result = process_simple_data(message.text)
    await message.answer(result)
    await state.clear()

# ✅ Хорошо - обработка без FSM
@router.message()
async def handle_simple_input(message: Message):
    # Прямая обработка без состояния
    result = process_simple_data(message.text)
    await message.answer(result)
```

#### Оптимизация FSM данных

```python
# ❌ Плохо - сохранение больших объектов
await state.update_data(
    large_object=big_data_structure,
    user_data=complex_user_object
)

# ✅ Хорошо - сохранение только необходимых данных
await state.update_data(
    user_id=user.id,
    current_step="input_price",
    temp_data=json.dumps(minimal_data)
)
```

## Оптимизация конфигурации

### 1. Настройки PostgreSQL

```sql
-- Оптимизация для высокой нагрузки
ALTER SYSTEM SET shared_buffers = '256MB';
ALTER SYSTEM SET effective_cache_size = '1GB';
ALTER SYSTEM SET maintenance_work_mem = '64MB';
ALTER SYSTEM SET checkpoint_completion_target = 0.9;
ALTER SYSTEM SET wal_buffers = '16MB';
ALTER SYSTEM SET default_statistics_target = 100;

-- Перезагрузка конфигурации
SELECT pg_reload_conf();
```

### 2. Настройки Redis

```conf
# redis.conf
# Оптимизация памяти
maxmemory 512mb
maxmemory-policy allkeys-lru

# Оптимизация производительности
tcp-keepalive 60
timeout 300

# Персистентность
save 900 1
save 300 10
save 60 10000
```

### 3. Настройки Python

```python
# Оптимизация asyncio
import asyncio

# Увеличиваем лимиты
asyncio.set_event_loop_policy(asyncio.DefaultEventLoopPolicy())

# Настройки для высокой нагрузки
import uvloop
asyncio.set_event_loop_policy(uvloop.EventLoopPolicy())
```

## Профилирование и анализ

### 1. Профилирование кода

```python
# app/utils/profiling.py
import cProfile
import pstats
import io
from functools import wraps

def profile_function(func):
    @wraps(func)
    async def wrapper(*args, **kwargs):
        profiler = cProfile.Profile()
        profiler.enable()
        
        try:
            result = await func(*args, **kwargs)
            return result
        finally:
            profiler.disable()
            
            # Анализ результатов
            s = io.StringIO()
            ps = pstats.Stats(profiler, stream=s).sort_stats('cumulative')
            ps.print_stats(20)
            
            logger.info(f"Profile for {func.__name__}:\n{s.getvalue()}")
    
    return wrapper
```

### 2. Мониторинг производительности

```python
# app/monitoring/performance.py
import time
from prometheus_client import Histogram, Counter

# Метрики производительности
function_execution_time = Histogram(
    'function_execution_seconds',
    'Function execution time',
    ['function_name']
)

function_calls = Counter(
    'function_calls_total',
    'Total function calls',
    ['function_name']
)

def monitor_performance(func):
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start_time = time.time()
        function_calls.labels(function_name=func.__name__).inc()
        
        try:
            result = await func(*args, **kwargs)
            return result
        finally:
            execution_time = time.time() - start_time
            function_execution_time.labels(
                function_name=func.__name__
            ).observe(execution_time)
    
    return wrapper
```

### 3. Анализ узких мест

```python
# app/analysis/bottleneck_analysis.py
import asyncio
import time
from typing import Dict, List

class BottleneckAnalyzer:
    def __init__(self):
        self.metrics = {}
    
    async def analyze_message_processing(self, message: Message):
        start_time = time.time()
        stages = {}
        
        # Парсинг сообщения
        parse_start = time.time()
        sale_data = await SaleMessageParser.parse_sale_message(message.text)
        stages['parsing'] = time.time() - parse_start
        
        # Поиск пользователя
        user_start = time.time()
        user = await self.get_user(message.from_user.id)
        stages['user_lookup'] = time.time() - user_start
        
        # Поиск актива
        asset_start = time.time()
        asset = await self.find_asset(sale_data)
        stages['asset_lookup'] = time.time() - asset_start
        
        # Обработка позиции
        position_start = time.time()
        await self.process_position(user, asset, sale_data)
        stages['position_processing'] = time.time() - position_start
        
        total_time = time.time() - start_time
        
        # Анализ узких мест
        bottleneck = max(stages.items(), key=lambda x: x[1])
        
        logger.info(f"Message processing analysis:")
        logger.info(f"  Total time: {total_time:.3f}s")
        logger.info(f"  Bottleneck: {bottleneck[0]} ({bottleneck[1]:.3f}s)")
        
        for stage, duration in stages.items():
            percentage = (duration / total_time) * 100
            logger.info(f"  {stage}: {duration:.3f}s ({percentage:.1f}%)")
        
        return stages
```

## Рекомендации по оптимизации

### 1. Приоритеты оптимизации

1. **Профилирование** - найти реальные узкие места
2. **Кэширование** - кэшировать часто запрашиваемые данные
3. **Батчинг** - группировать операции
4. **Индексы БД** - оптимизировать запросы
5. **Асинхронность** - избегать блокирующих операций

### 2. Метрики для отслеживания

- Время обработки сообщений
- Использование памяти
- Количество БД запросов
- Размер кэша
- Количество активных соединений

### 3. Тестирование производительности

```python
# tests/performance/test_scaling.py
import asyncio
import time
import pytest

@pytest.mark.asyncio
async def test_message_processing_performance():
    """Тест производительности обработки сообщений"""
    
    # Создаем тестовые сообщения
    messages = [create_test_message(i) for i in range(100)]
    
    start_time = time.time()
    
    # Обрабатываем сообщения параллельно
    tasks = [process_message(msg) for msg in messages]
    await asyncio.gather(*tasks)
    
    end_time = time.time()
    total_time = end_time - start_time
    
    # Проверяем, что обработка заняла не более 10 секунд
    assert total_time < 10.0
    
    # Проверяем пропускную способность
    messages_per_second = len(messages) / total_time
    assert messages_per_second > 10  # Минимум 10 сообщений в секунду
```

