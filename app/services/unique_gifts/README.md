# Unique User Gifts Service

Микросервисная архитектура для получения уникальных подарков пользователей из Telegram.

## Архитектура

### 1. Unique Gifts API (основной сервис)
- **Назначение**: HTTP-эндпойнт для бота/веба с бизнес-логикой
- **Функции**:
  - Получение подарков у Data-сервиса
  - Нормализация и дедупликация данных
  - Фильтрация по коллекциям
  - Сортировка результатов
  - Кэширование ответов

### 2. Gifts Data Service (userbot)
- **Назначение**: Отдельный процесс с Telegram userbot-сессией
- **Функции**:
  - Управление Telegram userbot-сессией (Telethon/Pyrogram)
  - Обращения к Telegram API (get_chat_gifts, get_upgraded_gift)
  - Узкий HTTP/gRPC API для чтения подарков
  - Обработка FloodWait и rate limiting

## API Контракты

### Public API (для бота/веба)
```
GET /users/{user}/gifts?collection={name|slug}&limit=&offset=
```

**Ответ**: массив уникальных видимых подарков с полями:
- unique_key
- title
- is_upgraded
- model_id
- collection { name, slug }
- media
- received_at
- pinned

### Internal API (Unique Gifts API → Data Service)
```
GET /raw/chat-gifts?user={id|username}&visibility=shown&exclude_upgraded=
GET /raw/chat-gifts?user=...&visibility=shown&only_upgraded=
GET /raw/upgraded-gift?slug=...
GET /raw/chat-gifts-count?user=...
```

## Поток запроса

1. Бот обращается в Unique Gifts API
2. Проверка короткого кэша (30-60 сек) по ключу (viewer, user, collection_filter)
3. При отсутствии кэша - запрос к Data-сервису:
   - Получение обычных видимых подарков
   - Получение апгрейженных/коллекционных подарков
   - Дозапрос метаданных при необходимости
4. Обработка в Unique Gifts API:
   - Объединение списков
   - Построение ключа уникальности по model_id
   - Фильтрация видимых подарков
   - Применение фильтра по коллекции
   - Дедупликация с приоритетом (pinned → upgraded → свежее received_at)
   - Сортировка результатов
5. Возврат ответа и сохранение в кэш

## Кэширование

- **Response cache**: 30-60 сек per (viewer, user, collection_filter)
- **Metadata cache**: долгоживущий кэш по model_id/slug (часы/сутки)  
- **Negative cache**: отсутствие подарков/коллекции (10-30 сек)

## Обработка ошибок

- Нет доступа к профилю → 200 с пустым списком + partial=false или 403
- FloodWait/таймаут → последний кэш (stale-while-revalidate) + partial=true
- collection_name не найден → 200 пустой список
- Детализация недоступна → уникальные по известным полям без enrich

## Безопасность

- Data-сервис скрыт в приватном сегменте
- Межсервисная аутентификация (mTLS/JWT)
- Rate limiting на внешнем API
- Логи без чувствительных полей
- Userbot-сессия изолирована от основного бота

## Мониторинг

- Трейсинг вызовов (request_id)
- Счётчики FloodWait и latency к Telegram API
- Метрики ошибок авторизации
- Алерты на рост ошибок/FloodWait

## Быстрый старт

### 1. Настройка окружения
```bash
cd app/services/unique_gifts
cp env.example .env
# Отредактируйте .env файл с вашими Telegram API credentials
```

### 2. Инициализация Telegram сессии
```bash
python scripts/init_session.py
```

### 3. Запуск сервисов
```bash
docker-compose up --build -d
```

### 4. Проверка работы
```bash
curl http://localhost:8000/health
curl "http://localhost:8000/users/username/gifts?limit=5"
```

## Файловая структура

```
app/services/unique_gifts/
├── README.md                    # Основная документация
├── DEPLOYMENT.md               # Руководство по развертыванию
├── API_DOCUMENTATION.md        # Документация API
├── docker-compose.yml          # Конфигурация Docker Compose
├── nginx.conf                  # Конфигурация Nginx
├── env.example                 # Пример переменных окружения
├── requirements.txt            # Python зависимости
├── models.py                   # Модели данных Pydantic
├── exceptions.py               # Исключения сервиса
├── api/                        # Unique Gifts API сервис
│   ├── __init__.py
│   ├── main.py                 # Основная логика API
│   ├── cache.py                # Система кэширования
│   ├── processor.py            # Обработка подарков
│   ├── data_client.py          # HTTP клиент к Data Service
│   ├── server.py               # FastAPI сервер
│   └── Dockerfile              # Docker образ для API
├── data_service/               # Gifts Data Service (userbot)
│   ├── __init__.py
│   ├── main.py                 # Основная логика Data Service
│   ├── telegram_client.py      # Telegram userbot клиент
│   ├── session_manager.py      # Управление сессиями
│   ├── flood_handler.py        # Обработка FloodWait
│   ├── server.py               # FastAPI сервер
│   └── Dockerfile              # Docker образ для Data Service
└── scripts/
    └── init_session.py         # Скрипт инициализации сессии
```

## Статус реализации

✅ **Completed:**
- Архитектура микросервисов
- Unique Gifts API с бизнес-логикой
- Gifts Data Service с userbot
- API контракты между сервисами
- Система кэширования (Redis + in-memory)
- Обработка ошибок и деградация
- Docker конфигурация
- Nginx load balancer
- Документация API и развертывания

🔄 **In Progress:**
- Настройка безопасности и изоляции
- Финализация документации

⏳ **TODO:**
- Интеграция с основным ботом
- Продакшн мониторинг (Prometheus/Grafana)
- Автоматические тесты
- CI/CD пайплайн

## Ссылки

- [Документация API](./API_DOCUMENTATION.md)
- [Руководство по развертыванию](./DEPLOYMENT.md)
- [Swagger UI](http://localhost:8000/docs) (после запуска)
- [Unique Gifts API Health](http://localhost:8000/health)
- [Data Service Health](http://localhost:8001/health)
