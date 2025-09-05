# Мониторинг и метрики

## Обзор

Мониторинг критически важен для масштабируемых систем. Он позволяет:
- Выявлять узкие места
- Предотвращать сбои
- Оптимизировать производительность
- Планировать масштабирование

## Ключевые метрики

### 1. Метрики приложения

#### Обработка сообщений
```python
# app/bot/metrics.py
from prometheus_client import Counter, Histogram, Gauge
import time

# Счетчики
messages_processed = Counter('bot_messages_processed_total', 'Total processed messages')
messages_failed = Counter('bot_messages_failed_total', 'Total failed messages')
users_active = Gauge('bot_users_active', 'Active users count')

# Гистограммы
message_processing_time = Histogram('bot_message_processing_seconds', 'Message processing time')
db_query_time = Histogram('bot_db_query_seconds', 'Database query time')

# В обработчиках
@router.message()
async def handle_message(message: Message):
    start_time = time.time()
    
    try:
        await process_message(message)
        messages_processed.inc()
    except Exception as e:
        messages_failed.inc()
        logger.error(f"Message processing failed: {e}")
    finally:
        message_processing_time.observe(time.time() - start_time)
```

#### FSM состояния
```python
# Метрики FSM
fsm_states_active = Gauge('bot_fsm_states_active', 'Active FSM states', ['state'])
fsm_transitions = Counter('bot_fsm_transitions_total', 'FSM transitions', ['from_state', 'to_state'])

# В middleware
class FSMMetricsMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        state = data.get("state")
        if state:
            current_state = await state.get_state()
            if current_state:
                fsm_states_active.labels(state=current_state).inc()
        
        return await handler(event, data)
```

### 2. Метрики базы данных

#### Пул соединений
```python
# app/database/metrics.py
from sqlalchemy import event
from prometheus_client import Gauge

# Метрики пула
db_pool_size = Gauge('db_pool_size', 'Database pool size')
db_pool_checked_out = Gauge('db_pool_checked_out', 'Database connections checked out')
db_pool_overflow = Gauge('db_pool_overflow', 'Database pool overflow')

# События SQLAlchemy
@event.listens_for(engine, "connect")
def receive_connect(dbapi_connection, connection_record):
    db_pool_size.set(engine.pool.size())

@event.listens_for(engine, "checkout")
def receive_checkout(dbapi_connection, connection_record, connection_proxy):
    db_pool_checked_out.set(engine.pool.checkedout())

@event.listens_for(engine, "checkin")
def receive_checkin(dbapi_connection, connection_record):
    db_pool_checked_out.set(engine.pool.checkedout())
```

#### Запросы к БД
```python
# Метрики запросов
db_queries_total = Counter('db_queries_total', 'Total database queries', ['operation'])
db_query_duration = Histogram('db_query_duration_seconds', 'Database query duration', ['operation'])

# Декоратор для метрик
def db_metrics(operation):
    def decorator(func):
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                db_queries_total.labels(operation=operation).inc()
                return result
            finally:
                db_query_duration.labels(operation=operation).observe(time.time() - start_time)
        return wrapper
    return decorator

# Использование
@db_metrics("get_user")
async def get_user(user_id: int):
    # Запрос к БД
    pass
```

### 3. Метрики Redis

```python
# app/cache/metrics.py
import redis
from prometheus_client import Gauge, Counter

# Метрики Redis
redis_memory_usage = Gauge('redis_memory_usage_bytes', 'Redis memory usage')
redis_connected_clients = Gauge('redis_connected_clients', 'Redis connected clients')
redis_commands_processed = Counter('redis_commands_processed_total', 'Redis commands processed', ['command'])

# Периодическое обновление метрик
async def update_redis_metrics():
    while True:
        try:
            info = await redis.info()
            redis_memory_usage.set(int(info['used_memory']))
            redis_connected_clients.set(int(info['connected_clients']))
        except Exception as e:
            logger.error(f"Failed to update Redis metrics: {e}")
        
        await asyncio.sleep(30)  # Обновляем каждые 30 секунд

# Запуск в фоне
asyncio.create_task(update_redis_metrics())
```

## Инструменты мониторинга

### 1. Prometheus + Grafana

#### Docker Compose конфигурация

```yaml
# docker-compose.monitoring.yml
services:
  prometheus:
    image: prom/prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--web.console.libraries=/etc/prometheus/console_libraries'
      - '--web.console.templates=/etc/prometheus/consoles'

  grafana:
    image: grafana/grafana
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
    volumes:
      - grafana_data:/var/lib/grafana
      - ./grafana/dashboards:/etc/grafana/provisioning/dashboards
      - ./grafana/datasources:/etc/grafana/provisioning/datasources

  node-exporter:
    image: prom/node-exporter
    ports:
      - "9100:9100"
    volumes:
      - /proc:/host/proc:ro
      - /sys:/host/sys:ro
      - /:/rootfs:ro
    command:
      - '--path.procfs=/host/proc'
      - '--path.rootfs=/rootfs'
      - '--path.sysfs=/host/sys'
      - '--collector.filesystem.mount-points-exclude=^/(sys|proc|dev|host|etc)($$|/)'

volumes:
  prometheus_data:
  grafana_data:
```

#### Конфигурация Prometheus

```yaml
# prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'telefolio-bot'
    static_configs:
      - targets: ['bot:8000']
    metrics_path: '/metrics'
    scrape_interval: 5s

  - job_name: 'postgres'
    static_configs:
      - targets: ['postgres-exporter:9187']

  - job_name: 'redis'
    static_configs:
      - targets: ['redis-exporter:9121']

  - job_name: 'node'
    static_configs:
      - targets: ['node-exporter:9100']
```

### 2. Дашборды Grafana

#### Основной дашборд

```json
{
  "dashboard": {
    "title": "Telefolio Bot Monitoring",
    "panels": [
      {
        "title": "Messages per Second",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(bot_messages_processed_total[5m])",
            "legendFormat": "Messages/sec"
          }
        ]
      },
      {
        "title": "Message Processing Time",
        "type": "graph",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(bot_message_processing_seconds_bucket[5m]))",
            "legendFormat": "95th percentile"
          },
          {
            "expr": "histogram_quantile(0.50, rate(bot_message_processing_seconds_bucket[5m]))",
            "legendFormat": "50th percentile"
          }
        ]
      },
      {
        "title": "Database Pool Usage",
        "type": "graph",
        "targets": [
          {
            "expr": "db_pool_checked_out / db_pool_size * 100",
            "legendFormat": "Pool usage %"
          }
        ]
      },
      {
        "title": "Active FSM States",
        "type": "graph",
        "targets": [
          {
            "expr": "bot_fsm_states_active",
            "legendFormat": "{{state}}"
          }
        ]
      }
    ]
  }
}
```

### 3. Алерты

#### Конфигурация алертов

```yaml
# alerts.yml
groups:
  - name: telefolio-bot
    rules:
      - alert: HighMessageProcessingTime
        expr: histogram_quantile(0.95, rate(bot_message_processing_seconds_bucket[5m])) > 5
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "High message processing time"
          description: "95th percentile of message processing time is {{ $value }}s"

      - alert: DatabasePoolExhausted
        expr: db_pool_checked_out / db_pool_size > 0.9
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Database pool nearly exhausted"
          description: "Database pool usage is {{ $value }}%"

      - alert: RedisMemoryHigh
        expr: redis_memory_usage_bytes / 1024 / 1024 / 1024 > 1
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Redis memory usage is high"
          description: "Redis is using {{ $value }}GB of memory"

      - alert: BotInstanceDown
        expr: up{job="telefolio-bot"} == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Bot instance is down"
          description: "Bot instance {{ $labels.instance }} is down"
```

## Логирование

### 1. Структурированное логирование

```python
# app/bot/logging.py
import logging
import json
from datetime import datetime

class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }
        
        if hasattr(record, 'user_id'):
            log_entry['user_id'] = record.user_id
        
        if hasattr(record, 'message_id'):
            log_entry['message_id'] = record.message_id
        
        if record.exc_info:
            log_entry['exception'] = self.formatException(record.exc_info)
        
        return json.dumps(log_entry)

# Настройка логирования
def setup_logging():
    logger = logging.getLogger()
    handler = logging.StreamHandler()
    handler.setFormatter(JSONFormatter())
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
```

### 2. Контекстное логирование

```python
# app/bot/middleware.py
class LoggingMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        # Добавляем контекст в логи
        extra = {
            'user_id': event.from_user.id if hasattr(event, 'from_user') else None,
            'message_id': event.message_id if hasattr(event, 'message_id') else None,
            'chat_id': event.chat.id if hasattr(event, 'chat') else None
        }
        
        logger.info(f"Processing message", extra=extra)
        
        try:
            result = await handler(event, data)
            logger.info(f"Message processed successfully", extra=extra)
            return result
        except Exception as e:
            logger.error(f"Message processing failed: {e}", extra=extra, exc_info=True)
            raise
```

## Health Checks

### 1. Endpoint для проверки здоровья

```python
# app/bot/health.py
from fastapi import FastAPI, HTTPException
from sqlalchemy import text
import redis

health_app = FastAPI()

@health_app.get("/health")
async def health_check():
    checks = {}
    
    # Проверка базы данных
    try:
        db = next(get_db())
        db.execute(text("SELECT 1"))
        checks["database"] = "healthy"
    except Exception as e:
        checks["database"] = f"unhealthy: {e}"
    
    # Проверка Redis
    try:
        await redis.ping()
        checks["redis"] = "healthy"
    except Exception as e:
        checks["redis"] = f"unhealthy: {e}"
    
    # Проверка метрик
    try:
        # Проверяем, что метрики обновляются
        checks["metrics"] = "healthy"
    except Exception as e:
        checks["metrics"] = f"unhealthy: {e}"
    
    # Общий статус
    all_healthy = all(status == "healthy" for status in checks.values())
    
    if all_healthy:
        return {"status": "healthy", "checks": checks}
    else:
        raise HTTPException(status_code=503, detail={"status": "unhealthy", "checks": checks})
```

### 2. Kubernetes health checks

```yaml
# k8s-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: telefolio-bot
spec:
  template:
    spec:
      containers:
      - name: bot
        image: telefolio-bot:latest
        ports:
        - containerPort: 8000
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
          timeoutSeconds: 5
          failureThreshold: 3
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
          timeoutSeconds: 3
          failureThreshold: 3
```

## Troubleshooting

### 1. Анализ логов

```bash
# Поиск ошибок
grep "ERROR" /var/log/telefolio-bot.log | tail -100

# Анализ производительности
grep "processing time" /var/log/telefolio-bot.log | awk '{print $NF}' | sort -n

# Статистика по пользователям
grep "user_id" /var/log/telefolio-bot.log | jq '.user_id' | sort | uniq -c | sort -nr
```

### 2. Анализ метрик

```bash
# Prometheus запросы
# Топ пользователей по сообщениям
rate(bot_messages_processed_total[1h])

# Время обработки по перцентилям
histogram_quantile(0.95, rate(bot_message_processing_seconds_bucket[5m]))

# Использование пула БД
db_pool_checked_out / db_pool_size * 100
```

### 3. Профилирование

```python
# app/bot/profiling.py
import cProfile
import pstats
from functools import wraps

def profile(func):
    @wraps(func)
    async def wrapper(*args, **kwargs):
        profiler = cProfile.Profile()
        profiler.enable()
        
        try:
            result = await func(*args, **kwargs)
            return result
        finally:
            profiler.disable()
            
            # Сохраняем профиль
            stats = pstats.Stats(profiler)
            stats.sort_stats('cumulative')
            stats.print_stats(20)  # Топ 20 функций
    
    return wrapper

# Использование
@profile
async def handle_message(message: Message):
    # Обработка сообщения
    pass
```

