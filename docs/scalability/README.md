# Масштабирование Telegram бота

## Обзор

Данная документация описывает проблемы масштабирования и их решения для Telegram бота Telefolio при росте количества пользователей и нагрузки.

## Содержание

- [Проблемы масштабирования](#проблемы-масштабирования)
- [Решения по уровням](#решения-по-уровням)
- [Конфигурация пула БД](#конфигурация-пула-бд)
- [Redis для FSM storage](#redis-для-fsm-storage)
- [Мониторинг и метрики](#мониторинг-и-метрики)
- [Практические рекомендации](#практические-рекомендации)

## Проблемы масштабирования

### 1. Ограничения пула соединений БД

**Проблема**: При одновременной пересылке большого количества сообщений (60+) возникает ошибка:
```
QueuePool limit of size 5 overflow 10 reached, connection timed out, timeout 30.00
```

**Причина**: 
- Маленький пул соединений SQLAlchemy (по умолчанию 5 + 10 overflow)
- Множественные одновременные запросы к БД
- Долгие транзакции блокируют соединения

### 2. Конкуренция за ресурсы

**Проблема**: При росте пользователей один активный пользователь может "съесть" все доступные слоты обработки.

**Причина**:
- Общий семафор для всех пользователей
- Отсутствие лимитов на пользователя

### 3. Ограничения FSM storage

**Проблема**: При высокой нагрузке Redis может стать узким местом.

**Причина**:
- Одиночный Redis сервер
- Отсутствие отказоустойчивости
- Ограниченная память

## Решения по уровням

### Уровень 1: Оптимизация пула БД

#### Текущая конфигурация
```python
# config.py
self.db_pool_size = int(os.getenv("DB_POOL_SIZE", "20"))
self.db_max_overflow = int(os.getenv("DB_MAX_OVERFLOW", "40"))
self.db_pool_timeout = int(os.getenv("DB_POOL_TIMEOUT", "60"))
self.db_pool_recycle = int(os.getenv("DB_POOL_RECYCLE", "300"))
self.db_max_concurrency = int(os.getenv("DB_MAX_CONCURRENCY", "20"))
```

#### Рекомендуемые значения по ресурсам сервера

| Ресурсы сервера | DB_POOL_SIZE | DB_MAX_OVERFLOW | DB_MAX_CONCURRENCY |
|----------------|--------------|-----------------|-------------------|
| 4GB RAM, 2 CPU | 20 | 40 | 20 |
| 8GB RAM, 4 CPU | 50 | 100 | 50 |
| 16GB RAM, 8 CPU | 100 | 200 | 100 |

#### Ограничения
- **RAM**: Каждое соединение PostgreSQL ~2-10 MB
- **CPU**: DB_MAX_CONCURRENCY = 2-4x от количества ядер
- **PostgreSQL**: Не превышать max_connections

### Уровень 2: Контроль конкурентности

#### Общий семафор
```python
# app/bot/handlers/sale_handler.py
DB_SEMAPHORE = asyncio.Semaphore(settings.db_max_concurrency)

async with DB_SEMAPHORE:
    # БД операции
```

#### Пер-пользовательский лимит (опционально)
```python
# Для жёсткого контроля на пользователя
USER_SEMAPHORES: Dict[str, asyncio.Semaphore] = {}

async def get_user_semaphore(user_id: str) -> asyncio.Semaphore:
    if user_id not in USER_SEMAPHORES:
        USER_SEMAPHORES[user_id] = asyncio.Semaphore(settings.db_per_user_concurrency)
    return USER_SEMAPHORES[user_id]

async with DB_SEMAPHORE, get_user_semaphore(user_id):
    # БД операции
```

### Уровень 3: Батчинг операций

#### Пакетная обработка продаж
```python
# Одна транзакция для всего пакета
with db.begin():
    # Загружаем все данные разом
    # Обрабатываем в памяти
    # Один коммит
```

**Преимущества**:
- Снижение количества соединений
- Атомарность операций
- Лучшая производительность

### Уровень 4: Горизонтальное масштабирование

#### Несколько экземпляров бота
```yaml
# docker-compose.yml
services:
  bot-1:
    # ... конфигурация
  bot-2:
    # ... конфигурация
  bot-3:
    # ... конфигурация
```

#### Балансировщик нагрузки
```nginx
# nginx.conf
upstream bot_backend {
    server bot-1:8000;
    server bot-2:8000;
    server bot-3:8000;
}
```

## Конфигурация пула БД

### Переменные окружения

```bash
# Размеры пула
DB_POOL_SIZE=50
DB_MAX_OVERFLOW=100
DB_POOL_TIMEOUT=60
DB_POOL_RECYCLE=300

# Конкурентность
DB_MAX_CONCURRENCY=50
DB_PER_USER_CONCURRENCY=10
```

### Мониторинг пула

```python
# Проверка состояния пула
from sqlalchemy import inspect

engine = create_engine(...)
inspector = inspect(engine)

# Статистика пула
pool = engine.pool
print(f"Pool size: {pool.size()}")
print(f"Checked out: {pool.checkedout()}")
print(f"Overflow: {pool.overflow()}")
```

### Настройки PostgreSQL

```sql
-- Проверить текущие лимиты
SHOW max_connections;        -- обычно 100-1000
SHOW shared_buffers;         -- обычно 25% от RAM
SHOW work_mem;              -- память на операцию

-- Рекомендуемые настройки для высокой нагрузки
ALTER SYSTEM SET max_connections = 200;
ALTER SYSTEM SET shared_buffers = '2GB';
ALTER SYSTEM SET work_mem = '16MB';
```

## Redis для FSM storage

### Текущая конфигурация

```python
# app/bot/main.py
redis = Redis.from_url(settings.redis_url)  # redis://localhost:6379/0
storage = RedisStorage(redis=redis)
```

### Проблемы одиночного Redis

1. **Single Point of Failure** - потеря всех FSM состояний при падении
2. **Ограниченная память** - один сервер = ограниченный объём
3. **Нет масштабирования** - нельзя добавить узлы
4. **Блокировки** - узкое место при высокой нагрузке

### Решения

#### 1. Redis Sentinel (рекомендуется)
```yaml
# docker-compose.yml
services:
  redis-master:
    image: redis:7-alpine
    command: redis-server --appendonly yes
  
  redis-slave:
    image: redis:7-alpine
    command: redis-server --slaveof redis-master 6379
  
  redis-sentinel:
    image: redis:7-alpine
    command: redis-sentinel /etc/redis/sentinel.conf
```

#### 2. Redis Cluster (для больших нагрузок)
```yaml
services:
  redis-node-1:
    image: redis:7-alpine
    command: redis-server --cluster-enabled yes --cluster-config-file nodes.conf
  
  redis-node-2:
    image: redis:7-alpine
    command: redis-server --cluster-enabled yes --cluster-config-file nodes.conf
  
  redis-node-3:
    image: redis:7-alpine
    command: redis-server --cluster-enabled yes --cluster-config-file nodes.conf
```

#### 3. Альтернативы Redis
```python
# PostgreSQL FSM storage
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.storage.redis import RedisStorage

# Для простых случаев
storage = MemoryStorage()  # Данные теряются при перезапуске

# Для продакшена
storage = RedisStorage(redis=redis)
```

### Когда нужен Redis Cluster

- **>1000 одновременных пользователей** с активными FSM
- **>1GB данных** в FSM storage
- **Требования к высокой доступности** (99.9%+)
- **Несколько экземпляров бота**

## Мониторинг и метрики

### Ключевые метрики

1. **Пул соединений БД**
   - Размер пула
   - Количество активных соединений
   - Время ожидания соединения

2. **Redis**
   - Использование памяти
   - Количество подключений
   - Задержка операций

3. **Приложение**
   - Время обработки сообщений
   - Количество ошибок
   - Активные FSM состояния

### Инструменты мониторинга

```bash
# Мониторинг ресурсов
docker stats
htop
iostat -x 1

# Логи PostgreSQL
tail -f /var/log/postgresql/postgresql.log

# Мониторинг Redis
redis-cli info memory
redis-cli info clients
```

### Алерты

```python
# Простой мониторинг в коде
import logging

logger = logging.getLogger(__name__)

# Проверка пула соединений
if engine.pool.checkedout() > engine.pool.size() * 0.8:
    logger.warning("High database connection usage")

# Проверка Redis
try:
    await redis.ping()
except Exception:
    logger.error("Redis connection failed")
```

## Практические рекомендации

### Поэтапное масштабирование

1. **0-100 пользователей**: Текущая конфигурация
2. **100-500 пользователей**: Увеличить лимиты пула БД
3. **500-1000 пользователей**: Redis Sentinel + несколько экземпляров бота
4. **1000+ пользователей**: Redis Cluster + горизонтальное масштабирование

### Оптимизация кода

1. **Батчинг операций** - группировать БД операции
2. **Кэширование** - Redis для часто запрашиваемых данных
3. **Асинхронность** - выносить тяжёлые операции в Celery
4. **Индексы БД** - оптимизировать запросы

### Тестирование нагрузки

```python
# Простой нагрузочный тест
import asyncio
import aiohttp

async def test_concurrent_users(num_users: int):
    async with aiohttp.ClientSession() as session:
        tasks = []
        for i in range(num_users):
            task = simulate_user(session, f"user_{i}")
            tasks.append(task)
        await asyncio.gather(*tasks)

# Запуск теста
asyncio.run(test_concurrent_users(100))
```

### Резервное копирование

```bash
# Бэкап PostgreSQL
pg_dump -h localhost -U telefolio telefolio_db > backup.sql

# Бэкап Redis
redis-cli --rdb dump.rdb

# Восстановление
psql -h localhost -U telefolio telefolio_db < backup.sql
redis-cli --pipe < dump.rdb
```

## Заключение

Масштабирование Telegram бота требует комплексного подхода:

1. **Оптимизация пула БД** - основа для роста нагрузки
2. **Контроль конкурентности** - справедливое распределение ресурсов
3. **Батчинг операций** - снижение нагрузки на БД
4. **Горизонтальное масштабирование** - для больших нагрузок
5. **Мониторинг** - раннее выявление проблем

Начните с оптимизации пула БД и постепенно добавляйте более сложные решения по мере роста пользователей.