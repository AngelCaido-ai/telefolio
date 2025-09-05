# Redis для FSM Storage

## Текущая конфигурация

В проекте используется одиночный Redis для FSM storage:

```python
# app/bot/main.py
redis = Redis.from_url(settings.redis_url)  # redis://localhost:6379/0
storage = RedisStorage(redis=redis)
```

## Проблемы одиночного Redis

### 1. Single Point of Failure
- Если Redis упал, все FSM состояния теряются
- Пользователи теряют контекст диалогов
- Нужно перезапускать бота

### 2. Ограниченная память
- Один сервер = ограниченный объём данных
- При росте пользователей может не хватить RAM
- Нет возможности горизонтального масштабирования

### 3. Блокировки
- При высокой нагрузке Redis может стать узким местом
- Все операции идут через один сервер
- Нет распределения нагрузки

## Решения

### 1. Redis Sentinel (рекомендуется)

Redis Sentinel обеспечивает отказоустойчивость с минимальными изменениями.

#### Docker Compose конфигурация

```yaml
# docker-compose.yml
services:
  redis-master:
    image: redis:7-alpine
    command: redis-server --appendonly yes
    ports:
      - "6379:6379"
    volumes:
      - redis_master_data:/data

  redis-slave:
    image: redis:7-alpine
    command: redis-server --slaveof redis-master 6379 --appendonly yes
    ports:
      - "6380:6379"
    volumes:
      - redis_slave_data:/data
    depends_on:
      - redis-master

  redis-sentinel:
    image: redis:7-alpine
    command: redis-sentinel /etc/redis/sentinel.conf
    ports:
      - "26379:26379"
    volumes:
      - ./redis-sentinel.conf:/etc/redis/sentinel.conf
    depends_on:
      - redis-master
      - redis-slave

volumes:
  redis_master_data:
  redis_slave_data:
```

#### Конфигурация Sentinel

```conf
# redis-sentinel.conf
port 26379
sentinel monitor mymaster redis-master 6379 2
sentinel down-after-milliseconds mymaster 5000
sentinel failover-timeout mymaster 10000
sentinel parallel-syncs mymaster 1
```

#### Обновление кода

```python
# app/bot/main.py
from redis.sentinel import Sentinel

# Подключение через Sentinel
sentinel = Sentinel([('redis-sentinel', 26379)])
redis = sentinel.master_for('mymaster', socket_timeout=0.1)
storage = RedisStorage(redis=redis)
```

### 2. Redis Cluster (для больших нагрузок)

Redis Cluster обеспечивает горизонтальное масштабирование и автоматическое шардирование.

#### Docker Compose конфигурация

```yaml
# docker-compose.yml
services:
  redis-node-1:
    image: redis:7-alpine
    command: redis-server --cluster-enabled yes --cluster-config-file nodes.conf --cluster-node-timeout 5000 --appendonly yes
    ports:
      - "7001:6379"
    volumes:
      - redis_node1_data:/data

  redis-node-2:
    image: redis:7-alpine
    command: redis-server --cluster-enabled yes --cluster-config-file nodes.conf --cluster-node-timeout 5000 --appendonly yes
    ports:
      - "7002:6379"
    volumes:
      - redis_node2_data:/data

  redis-node-3:
    image: redis:7-alpine
    command: redis-server --cluster-enabled yes --cluster-config-file nodes.conf --cluster-node-timeout 5000 --appendonly yes
    ports:
      - "7003:6379"
    volumes:
      - redis_node3_data:/data

  redis-cluster-init:
    image: redis:7-alpine
    command: redis-cli --cluster create redis-node-1:6379 redis-node-2:6379 redis-node-3:6379 --cluster-replicas 0 --cluster-yes
    depends_on:
      - redis-node-1
      - redis-node-2
      - redis-node-3

volumes:
  redis_node1_data:
  redis_node2_data:
  redis_node3_data:
```

#### Обновление кода

```python
# app/bot/main.py
from rediscluster import RedisCluster

# Подключение к кластеру
startup_nodes = [
    {"host": "redis-node-1", "port": "6379"},
    {"host": "redis-node-2", "port": "6379"},
    {"host": "redis-node-3", "port": "6379"}
]
redis = RedisCluster(startup_nodes=startup_nodes, decode_responses=True)
storage = RedisStorage(redis=redis)
```

### 3. Альтернативы Redis

#### Memory Storage (для разработки)

```python
from aiogram.fsm.storage.memory import MemoryStorage

# Данные теряются при перезапуске
storage = MemoryStorage()
```

#### PostgreSQL Storage (экспериментально)

```python
# Можно реализовать кастомный storage на PostgreSQL
from aiogram.fsm.storage.base import BaseStorage

class PostgreSQLStorage(BaseStorage):
    # Реализация FSM storage на PostgreSQL
    pass
```

## Когда использовать каждое решение

### Одиночный Redis
- **<100 одновременных пользователей**
- **<100MB данных в FSM**
- **Простота развертывания**

### Redis Sentinel
- **100-1000 пользователей**
- **Требования к отказоустойчивости**
- **Простота миграции**

### Redis Cluster
- **>1000 пользователей**
- **>1GB данных в FSM**
- **Несколько экземпляров бота**
- **Требования к высокой доступности**

## Мониторинг Redis

### Ключевые метрики

```bash
# Использование памяти
redis-cli info memory

# Количество подключений
redis-cli info clients

# Статистика команд
redis-cli info stats

# Для кластера
redis-cli --cluster info redis-node-1:6379
```

### Алерты

```python
import logging

logger = logging.getLogger(__name__)

# Проверка Redis
try:
    await redis.ping()
except Exception as e:
    logger.error(f"Redis connection failed: {e}")

# Проверка памяти
memory_info = await redis.info('memory')
used_memory = int(memory_info['used_memory'])
max_memory = int(memory_info.get('maxmemory', 0))

if max_memory > 0 and used_memory > max_memory * 0.8:
    logger.warning("Redis memory usage > 80%")
```

## Миграция

### С одиночного Redis на Sentinel

1. Развернуть Redis Sentinel
2. Обновить код подключения
3. Перезапустить бота
4. FSM состояния сохранятся

### С Sentinel на Cluster

1. Развернуть Redis Cluster
2. Мигрировать данные
3. Обновить код подключения
4. Перезапустить бота

## Резервное копирование

### RDB снимки

```bash
# Создание снимка
redis-cli BGSAVE

# Копирование файла
cp /var/lib/redis/dump.rdb /backup/redis-$(date +%Y%m%d).rdb
```

### AOF (Append Only File)

```bash
# Включить AOF в конфигурации
appendonly yes
appendfsync everysec

# Восстановление из AOF
redis-server --appendonly yes
```

## Troubleshooting

### Redis не отвечает

1. Проверить статус: `redis-cli ping`
2. Проверить логи: `docker logs redis-container`
3. Проверить память: `redis-cli info memory`

### Потеря FSM состояний

1. Проверить настройки persistence
2. Проверить права доступа к файлам
3. Восстановить из бэкапа

### Высокая задержка

1. Проверить нагрузку: `redis-cli info stats`
2. Оптимизировать команды
3. Увеличить ресурсы сервера

