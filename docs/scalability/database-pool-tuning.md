# Настройка пула соединений БД

## Проблема

При одновременной пересылке большого количества сообщений возникает ошибка:
```
QueuePool limit of size 5 overflow 10 reached, connection timed out, timeout 30.00
```

## Решение

### 1. Увеличение размера пула

Добавлены настройки в `config.py`:

```python
# --- DB Pool & Concurrency tuning ---
self.db_pool_size = int(os.getenv("DB_POOL_SIZE", "20"))
self.db_max_overflow = int(os.getenv("DB_MAX_OVERFLOW", "40"))
self.db_pool_timeout = int(os.getenv("DB_POOL_TIMEOUT", "60"))
self.db_pool_recycle = int(os.getenv("DB_POOL_RECYCLE", "300"))
self.db_max_concurrency = int(os.getenv("DB_MAX_CONCURRENCY", "20"))
```

### 2. Обновление create_engine

В `app/database/base.py`:

```python
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_recycle=settings.db_pool_recycle,
    pool_size=settings.db_pool_size,
    max_overflow=settings.db_max_overflow,
    pool_timeout=settings.db_pool_timeout,
    echo=settings.debug,
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
    bind=engine,
)
```

### 3. Контроль конкурентности

В `app/bot/handlers/sale_handler.py`:

```python
from config import settings

# Ограничение одновременных БД-операций из обработчиков
DB_SEMAPHORE = asyncio.Semaphore(settings.db_max_concurrency)

# Использование в обработчиках
async with DB_SEMAPHORE:
    db: Session = next(get_db())
    try:
        # БД операции
    finally:
        db.close()
```

## Рекомендуемые значения

### По ресурсам сервера

| Ресурсы | DB_POOL_SIZE | DB_MAX_OVERFLOW | DB_MAX_CONCURRENCY |
|---------|--------------|-----------------|-------------------|
| 4GB RAM, 2 CPU | 20 | 40 | 20 |
| 8GB RAM, 4 CPU | 50 | 100 | 50 |
| 16GB RAM, 8 CPU | 100 | 200 | 100 |

### Переменные окружения

```bash
# Для сервера 8GB RAM, 4 CPU
DB_POOL_SIZE=50
DB_MAX_OVERFLOW=100
DB_POOL_TIMEOUT=60
DB_POOL_RECYCLE=300
DB_MAX_CONCURRENCY=50
```

## Ограничения

### RAM
- Каждое соединение PostgreSQL: ~2-10 MB
- 50 соединений = ~250-500 MB RAM

### CPU
- DB_MAX_CONCURRENCY = 2-4x от количества ядер
- Слишком высокий = конкуренция за CPU

### PostgreSQL
- Не превышать `max_connections`
- Проверить: `SHOW max_connections;`

## Мониторинг

### Проверка пула в коде

```python
from sqlalchemy import inspect

# Статистика пула
pool = engine.pool
print(f"Pool size: {pool.size()}")
print(f"Checked out: {pool.checkedout()}")
print(f"Overflow: {pool.overflow()}")
```

### Логи PostgreSQL

```bash
# Проверить активные соединения
SELECT count(*) FROM pg_stat_activity;

# Проверить лимиты
SHOW max_connections;
SHOW shared_buffers;
```

## Тестирование

### Нагрузочный тест

```python
import asyncio
import time

async def test_db_pool():
    start_time = time.time()
    
    # Создаем много одновременных задач
    tasks = []
    for i in range(100):
        task = asyncio.create_task(process_message(f"user_{i}"))
        tasks.append(task)
    
    await asyncio.gather(*tasks)
    
    end_time = time.time()
    print(f"Обработано 100 сообщений за {end_time - start_time:.2f} секунд")

asyncio.run(test_db_pool())
```

## Troubleshooting

### Ошибка "too many connections"

1. Увеличить `max_connections` в PostgreSQL
2. Уменьшить `DB_POOL_SIZE` и `DB_MAX_OVERFLOW`
3. Проверить утечки соединений в коде

### Высокая нагрузка CPU

1. Уменьшить `DB_MAX_CONCURRENCY`
2. Оптимизировать SQL запросы
3. Добавить индексы в БД

### Медленные запросы

1. Проверить `EXPLAIN ANALYZE` для медленных запросов
2. Добавить индексы
3. Оптимизировать логику приложения

