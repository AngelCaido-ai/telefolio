# Развертывание Unique Gifts Service

Руководство по развертыванию микросервисной архитектуры для работы с уникальными подарками пользователей Telegram.

## Архитектура

```mermaid
graph TB
    subgraph "External"
        Bot[Telegram Bot]
        Web[Web Frontend]
    end
    
    subgraph "Load Balancer"
        Nginx[Nginx]
    end
    
    subgraph "Unique Gifts API"
        API[FastAPI App]
        Cache[Redis Cache]
    end
    
    subgraph "Data Service (Private)"
        DataAPI[Data Service API]
        Userbot[Telegram Userbot]
        Sessions[Encrypted Sessions]
    end
    
    Bot --> Nginx
    Web --> Nginx
    Nginx --> API
    API --> DataAPI
    DataAPI --> Userbot
    API --> Cache
    DataAPI --> Sessions
```

## Предварительные требования

### Системные требования
- Docker и Docker Compose
- Минимум 2GB RAM
- 10GB свободного места на диске
- Ubuntu 20.04+ или аналогичная система

### Telegram API
1. Получите API credentials на https://my.telegram.org
2. Зарегистрируйте userbot аккаунт
3. Получите session файл

## Пошаговое развертывание

### 1. Подготовка окружения

```bash
# Клонирование репозитория
git clone <repository_url>
cd telefolio/app/services/unique_gifts

# Создание файла окружения
cp env.example .env
```

### 2. Настройка переменных окружения

Отредактируйте `.env` файл:

```bash
# Telegram API (обязательно)
TELEGRAM_API_ID=12345678
TELEGRAM_API_HASH=abcdef1234567890abcdef1234567890
TELEGRAM_PHONE=+1234567890

# Генерация ключа шифрования
SESSION_ENCRYPTION_KEY=$(python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")

# JWT секрет
JWT_SECRET=$(openssl rand -hex 32)
```

### 3. Инициализация Telegram сессии

**ВАЖНО**: Этот шаг выполняется только один раз в безопасном окружении!

```bash
# Создание директории для сессий
mkdir -p sessions
chmod 700 sessions

# Инициализация userbot сессии
python scripts/init_session.py
```

Скрипт инициализации (`scripts/init_session.py`):
```python
import asyncio
import os
from telethon import TelegramClient
from dotenv import load_dotenv

load_dotenv()

async def init_session():
    api_id = int(os.getenv('TELEGRAM_API_ID'))
    api_hash = os.getenv('TELEGRAM_API_HASH')
    phone = os.getenv('TELEGRAM_PHONE')
    
    client = TelegramClient('sessions/gifts_userbot', api_id, api_hash)
    
    await client.start(phone=phone)
    
    me = await client.get_me()
    print(f"Logged in as {me.first_name} (@{me.username})")
    
    await client.disconnect()
    print("Session created successfully!")

if __name__ == "__main__":
    asyncio.run(init_session())
```

### 4. Развертывание с Docker Compose

```bash
# Сборка и запуск всех сервисов
docker-compose up --build -d

# Проверка статуса
docker-compose ps

# Просмотр логов
docker-compose logs -f unique-gifts-api
docker-compose logs -f gifts-data-service
```

### 5. Проверка развертывания

```bash
# Health check Unique Gifts API
curl http://localhost:8000/health

# Health check Data Service (внутренний)
curl http://localhost:8001/health

# Тестовый запрос
curl "http://localhost:8000/users/username/gifts?limit=5"
```

## Мониторинг и логи

### Просмотр логов
```bash
# Все сервисы
docker-compose logs -f

# Конкретный сервис
docker-compose logs -f unique-gifts-api

# С фильтрацией
docker-compose logs -f | grep ERROR
```

### Метрики здоровья
```bash
# API сервис
curl http://localhost:8000/health

# Data Service
curl http://localhost:8001/health

# Статистика кэша
curl http://localhost:8000/cache/stats

# Статистика сервиса
curl http://localhost:8000/stats
```

### Мониторинг ресурсов
```bash
# Использование ресурсов контейнерами
docker stats

# Размер логов
du -sh logs/

# Использование Redis
docker-compose exec redis redis-cli INFO memory
```

## Обслуживание

### Обновление сервисов
```bash
# Перезапуск с новой версией
docker-compose pull
docker-compose up --build -d

# Перезапуск конкретного сервиса
docker-compose restart unique-gifts-api
```

### Очистка кэша
```bash
# Очистка cache через API
curl -X POST http://localhost:8000/cache/clear

# Очистка Redis напрямую
docker-compose exec redis redis-cli FLUSHDB
```

### Резервное копирование сессий
```bash
# Создание бэкапа сессий
tar -czf backup_sessions_$(date +%Y%m%d).tar.gz sessions/

# Восстановление
tar -xzf backup_sessions_YYYYMMDD.tar.gz
```

### Ротация логов
```bash
# Настройка logrotate
sudo tee /etc/logrotate.d/unique-gifts << EOF
/path/to/unique_gifts/logs/*.log {
    daily
    missingok
    rotate 14
    compress
    delaycompress
    copytruncate
    notifempty
}
EOF
```

## Безопасность

### Сетевая изоляция
- Data Service работает в приватной сети
- Только API сервис имеет внешний доступ
- Telegram сессии зашифрованы

### Мониторинг безопасности
```bash
# Проверка открытых портов
netstat -tulpn | grep :800

# Проверка контейнеров
docker ps --format "table {{.Names}}\t{{.Ports}}\t{{.Status}}"

# Аудит доступа к сессиям
ls -la sessions/
```

## Производственные настройки

### SSL/TLS
1. Получите SSL сертификаты (Let's Encrypt)
2. Обновите nginx.conf с путями к сертификатам
3. Настройте автообновление сертификатов

### Масштабирование
```yaml
# docker-compose.override.yml для продакшена
version: '3.8'
services:
  unique-gifts-api:
    deploy:
      replicas: 3
      resources:
        limits:
          memory: 512M
        reservations:
          memory: 256M
```

### Мониторинг продакшена
- Настройте Prometheus/Grafana
- Подключите Sentry для отслеживания ошибок
- Настройте алерты на критические метрики

## Устранение неполадок

### Общие проблемы

**Ошибка подключения к Data Service**
```bash
# Проверьте сетевое подключение
docker-compose exec unique-gifts-api ping gifts-data-service

# Проверьте логи
docker-compose logs gifts-data-service
```

**FloodWait ошибки**
```bash
# Проверьте статистику flood handler
curl http://localhost:8001/admin/stats

# Временно остановите запросы
docker-compose stop unique-gifts-api
```

**Проблемы с сессией**
```bash
# Проверьте файл сессии
ls -la sessions/

# Переинициализируйте сессию
docker-compose stop gifts-data-service
python scripts/init_session.py
docker-compose start gifts-data-service
```

### Полная переустановка
```bash
# Остановка и удаление всех данных
docker-compose down -v
docker system prune -a

# Очистка данных
rm -rf sessions/* logs/*

# Повторная инициализация
python scripts/init_session.py
docker-compose up --build -d
```

## Контакты и поддержка

- Документация API: http://localhost:8000/docs
- Логи: `logs/` директория
- Мониторинг: `/health`, `/stats` эндпойнты
