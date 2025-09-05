# Горизонтальное масштабирование

## Обзор

Горизонтальное масштабирование позволяет увеличить пропускную способность системы за счет добавления дополнительных экземпляров бота и балансировки нагрузки между ними.

## Архитектура

### Текущая архитектура (один экземпляр)

```
[Telegram API] → [Bot Instance] → [PostgreSQL] → [Redis]
```

### Масштабированная архитектура

```
[Telegram API] → [Load Balancer] → [Bot Instance 1] → [PostgreSQL] → [Redis Cluster]
                              → [Bot Instance 2] → [PostgreSQL] → [Redis Cluster]
                              → [Bot Instance 3] → [PostgreSQL] → [Redis Cluster]
```

## Реализация

### 1. Несколько экземпляров бота

#### Docker Compose конфигурация

```yaml
# docker-compose.yml
services:
  # Основные сервисы
  postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: telefolio_db
      POSTGRES_USER: telefolio
      POSTGRES_PASSWORD: password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

  # Несколько экземпляров бота
  bot-1:
    build: .
    env_file:
      - .env
    environment:
      - DATABASE_URL=postgresql://telefolio:password@postgres:5432/telefolio_db
      - REDIS_URL=redis://redis:6379/0
      - BOT_INSTANCE_ID=1
    depends_on:
      - postgres
      - redis
    volumes:
      - .:/app
    command: python -m app.bot.main

  bot-2:
    build: .
    env_file:
      - .env
    environment:
      - DATABASE_URL=postgresql://telefolio:password@postgres:5432/telefolio_db
      - REDIS_URL=redis://redis:6379/0
      - BOT_INSTANCE_ID=2
    depends_on:
      - postgres
      - redis
    volumes:
      - .:/app
    command: python -m app.bot.main

  bot-3:
    build: .
    env_file:
      - .env
    environment:
      - DATABASE_URL=postgresql://telefolio:password@postgres:5432/telefolio_db
      - REDIS_URL=redis://redis:6379/0
      - BOT_INSTANCE_ID=3
    depends_on:
      - postgres
      - redis
    volumes:
      - .:/app
    command: python -m app.bot.main

volumes:
  postgres_data:
  redis_data:
```

### 2. Балансировщик нагрузки

#### Nginx конфигурация

```nginx
# nginx.conf
upstream bot_backend {
    # Используем IP hash для привязки пользователей к экземплярам
    ip_hash;
    
    server bot-1:8000 weight=1 max_fails=3 fail_timeout=30s;
    server bot-2:8000 weight=1 max_fails=3 fail_timeout=30s;
    server bot-3:8000 weight=1 max_fails=3 fail_timeout=30s;
}

server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://bot_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Таймауты
        proxy_connect_timeout 30s;
        proxy_send_timeout 30s;
        proxy_read_timeout 30s;
    }
}
```

#### HAProxy конфигурация

```haproxy
# haproxy.cfg
global
    daemon
    maxconn 4096

defaults
    mode http
    timeout connect 5000ms
    timeout client 50000ms
    timeout server 50000ms

frontend bot_frontend
    bind *:80
    default_backend bot_backend

backend bot_backend
    balance roundrobin
    option httpchk GET /health
    
    server bot-1 bot-1:8000 check
    server bot-2 bot-2:8000 check
    server bot-3 bot-3:8000 check
```

### 3. Обновление кода

#### Добавление health check

```python
# app/bot/main.py
from fastapi import FastAPI
from fastapi.responses import JSONResponse

# Создаем FastAPI приложение для health check
health_app = FastAPI()

@health_app.get("/health")
async def health_check():
    return JSONResponse(
        status_code=200,
        content={
            "status": "healthy",
            "instance_id": os.getenv("BOT_INSTANCE_ID", "unknown"),
            "timestamp": datetime.utcnow().isoformat()
        }
    )

# Запускаем health check сервер в отдельном процессе
import multiprocessing

def run_health_server():
    import uvicorn
    uvicorn.run(health_app, host="0.0.0.0", port=8000)

# В main функции
if __name__ == "__main__":
    # Запускаем health check сервер
    health_process = multiprocessing.Process(target=run_health_server)
    health_process.start()
    
    # Запускаем бота
    asyncio.run(main())
```

#### Логирование с instance_id

```python
# app/bot/main.py
import os
import logging

# Настройка логирования с instance_id
instance_id = os.getenv("BOT_INSTANCE_ID", "unknown")
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format=f'%(asctime)s - {instance_id} - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

logger.info(f"Bot instance {instance_id} starting...")
```

## Конфигурация для масштабирования

### 1. Настройки пула БД

```bash
# Для каждого экземпляра бота
DB_POOL_SIZE=30
DB_MAX_OVERFLOW=60
DB_MAX_CONCURRENCY=30
```

### 2. Redis конфигурация

```bash
# Общий Redis для всех экземпляров
REDIS_URL=redis://redis:6379/0

# Или Redis Cluster
REDIS_CLUSTER_NODES=redis-node-1:6379,redis-node-2:6379,redis-node-3:6379
```

### 3. Мониторинг

```yaml
# docker-compose.yml
services:
  # ... существующие сервисы

  prometheus:
    image: prom/prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml

  grafana:
    image: grafana/grafana
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
    volumes:
      - grafana_data:/var/lib/grafana
```

## Автоматическое масштабирование

### 1. Docker Swarm

```yaml
# docker-stack.yml
version: '3.8'

services:
  bot:
    image: your-registry/telefolio-bot:latest
    deploy:
      replicas: 3
      update_config:
        parallelism: 1
        delay: 10s
      restart_policy:
        condition: on-failure
        delay: 5s
        max_attempts: 3
    environment:
      - DATABASE_URL=postgresql://telefolio:password@postgres:5432/telefolio_db
      - REDIS_URL=redis://redis:6379/0
    networks:
      - bot-network

networks:
  bot-network:
    driver: overlay
```

### 2. Kubernetes

```yaml
# k8s-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: telefolio-bot
spec:
  replicas: 3
  selector:
    matchLabels:
      app: telefolio-bot
  template:
    metadata:
      labels:
        app: telefolio-bot
    spec:
      containers:
      - name: bot
        image: your-registry/telefolio-bot:latest
        env:
        - name: DATABASE_URL
          value: "postgresql://telefolio:password@postgres:5432/telefolio_db"
        - name: REDIS_URL
          value: "redis://redis:6379/0"
        ports:
        - containerPort: 8000
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: telefolio-bot-service
spec:
  selector:
    app: telefolio-bot
  ports:
  - port: 80
    targetPort: 8000
  type: LoadBalancer
```

## Мониторинг масштабированной системы

### 1. Метрики экземпляров

```python
# app/bot/metrics.py
import time
from prometheus_client import Counter, Histogram, Gauge

# Метрики
messages_processed = Counter('bot_messages_processed_total', 'Total processed messages', ['instance_id'])
processing_time = Histogram('bot_message_processing_seconds', 'Message processing time', ['instance_id'])
active_users = Gauge('bot_active_users', 'Active users count', ['instance_id'])

# В обработчиках
@router.message()
async def handle_message(message: Message):
    start_time = time.time()
    instance_id = os.getenv("BOT_INSTANCE_ID", "unknown")
    
    try:
        # Обработка сообщения
        await process_message(message)
        messages_processed.labels(instance_id=instance_id).inc()
    finally:
        processing_time.labels(instance_id=instance_id).observe(time.time() - start_time)
```

### 2. Дашборд Grafana

```json
{
  "dashboard": {
    "title": "Telefolio Bot Scaling",
    "panels": [
      {
        "title": "Messages per Instance",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(bot_messages_processed_total[5m])",
            "legendFormat": "Instance {{instance_id}}"
          }
        ]
      },
      {
        "title": "Processing Time",
        "type": "graph",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(bot_message_processing_seconds_bucket[5m]))",
            "legendFormat": "95th percentile"
          }
        ]
      }
    ]
  }
}
```

## Тестирование масштабирования

### 1. Нагрузочный тест

```python
# test_scaling.py
import asyncio
import aiohttp
import time

async def test_scaled_system():
    # Тестируем несколько экземпляров
    instances = ["bot-1:8000", "bot-2:8000", "bot-3:8000"]
    
    async with aiohttp.ClientSession() as session:
        tasks = []
        
        # Создаем нагрузку на каждый экземпляр
        for instance in instances:
            for i in range(100):
                task = simulate_user(session, f"http://{instance}", f"user_{i}")
                tasks.append(task)
        
        start_time = time.time()
        await asyncio.gather(*tasks)
        end_time = time.time()
        
        print(f"Обработано {len(tasks)} запросов за {end_time - start_time:.2f} секунд")

async def simulate_user(session, base_url, user_id):
    # Симуляция пользователя
    async with session.get(f"{base_url}/health") as response:
        return await response.json()

asyncio.run(test_scaled_system())
```

### 2. Тест отказоустойчивости

```python
# test_failover.py
import asyncio
import aiohttp

async def test_failover():
    # Тестируем переключение при падении экземпляра
    instances = ["bot-1:8000", "bot-2:8000", "bot-3:8000"]
    
    async with aiohttp.ClientSession() as session:
        # Проверяем доступность всех экземпляров
        for instance in instances:
            try:
                async with session.get(f"http://{instance}/health") as response:
                    if response.status == 200:
                        print(f"Instance {instance} is healthy")
                    else:
                        print(f"Instance {instance} is unhealthy")
            except Exception as e:
                print(f"Instance {instance} is down: {e}")

asyncio.run(test_failover())
```

## Рекомендации

### 1. Поэтапное масштабирование

1. **2-3 экземпляра** - для начала
2. **Мониторинг** - отслеживание метрик
3. **Автоматическое масштабирование** - при росте нагрузки
4. **Оптимизация** - на основе метрик

### 2. Лучшие практики

- **Статeless приложение** - не хранить состояние в памяти
- **Общий FSM storage** - Redis для всех экземпляров
- **Health checks** - для мониторинга состояния
- **Graceful shutdown** - корректное завершение работы
- **Логирование** - с instance_id для отладки

### 3. Ограничения

- **Telegram API лимиты** - 30 сообщений/сек на бота
- **PostgreSQL connections** - лимит соединений
- **Redis memory** - ограничения памяти
- **Network latency** - задержки между сервисами

