# Telefolio - Система учёта портфеля Telegram-подарков

Система для отслеживания и управления портфелем офчейн Telegram-подарков с поддержкой алертов, аналитики и экспорта отчётов.

## Особенности

- 📊 **Учёт портфеля**: Добавление и отслеживание офчейн-подарков Telegram
- 💰 **Расчёт PnL**: Автоматический расчёт прибыли/убытков в реальном времени
- 🔔 **Алерты**: Уведомления о ценовых изменениях и достижении целевых значений
- 💱 **Конвертация валют**: Поддержка Stars, TON, EUR, USD
- 📈 **Экспорт отчётов**: CSV файлы и PNG графики
- 🤖 **Telegram бот**: Удобный интерфейс через мессенджер

## Стек технологий

- **Backend**: Python 3.11, FastAPI, SQLAlchemy, PostgreSQL
- **Bot**: aiogram v3
- **Очереди**: Celery + Redis
- **Аналитика**: pandas, matplotlib
- **Контейнеризация**: Docker, docker-compose

## Быстрый старт

### 1. Клонирование и настройка

```bash
git clone <repository-url>
cd telefolio
```

### 2. Настройка переменных окружения

Создайте файл с переменными окружения:

```bash
python setup_env.py
```

Или вручную скопируйте файл:

```bash
cp env.example .env
```

Отредактируйте `.env` файл, указав реальные значения:

```env
# Telegram Bot Configuration
BOT_TOKEN=your_telegram_bot_token_here

# Database Configuration
DATABASE_URL=postgresql://telefolio:password@localhost:5432/telefolio_db
ALEMBIC_DATABASE_URL=postgresql://telefolio:password@localhost:5432/telefolio_db

# Redis Configuration
REDIS_URL=redis://localhost:6379/0

# API Configuration
API_SECRET_KEY=your_secret_key_here_change_in_production

# Currency API Configuration (опционально)
CURRENCY_API_KEY=your_currency_api_key_here

# Development Configuration
DEBUG=true
ENVIRONMENT=development
```

**Важные настройки:**

- `BOT_TOKEN` - токен вашего Telegram бота (получите у @BotFather)
- `API_SECRET_KEY` - секретный ключ для API (сгенерируйте случайную строку)
- `DATABASE_URL` - URL подключения к PostgreSQL
- `REDIS_URL` - URL подключения к Redis

### 3. Запуск через Docker Compose

```bash
docker-compose up --build
```

Это запустит:

- PostgreSQL базу данных (порт 5432)
- Redis для кеширования и очередей (порт 6379)
- FastAPI веб-сервер (порт 8000)
- Telegram бот
- Celery worker для фоновых задач
- Celery beat для планировщика
- pgAdmin веб-интерфейс для БД (порт 8080)

### 4. Первоначальная настройка

Выполните миграции базы данных (если установлен alembic):

```bash
alembic upgrade head
```

Или таблицы создадутся автоматически при первом запуске.

### 5. Веб-интерфейс базы данных (pgAdmin)

pgAdmin автоматически запускается вместе с проектом и доступен по адресу `http://localhost:8080`

**Доступ к pgAdmin:**
- URL: `http://localhost:8080`
- Email: `admin@admin.com`
- Пароль: `admin`

**Настройка подключения к базе данных:**
1. В pgAdmin нажмите правой кнопкой на "Servers" → "Create" → "Server"
2. **General tab:**
   - Name: `Telefolio DB`
3. **Connection tab:**
   - Host name/address: `postgres`
   - Port: `5432`
   - Database: `telefolio_db`
   - Username: `telefolio`
   - Password: `password`
4. Сохраните подключение

## Использование

### Telegram бот

1. Найдите вашего бота в Telegram по токену
2. Отправьте `/start` для начала работы
3. Используйте команды:
   - `/portfolio` - просмотр портфеля
   - `/add` - добавить позицию
   - `/alerts` - управление алертами
   - `/export` - экспорт отчётов
   - `/settings` - настройки

### API

API доступен по адресу `http://localhost:8000`

Основные эндпоинты:

- `GET /api/v1/portfolio/summary/{user_id}` - сводка портфеля
- `GET /api/v1/portfolio/details/{user_id}` - детали портфеля
- `POST /api/v1/portfolio/positions` - создание позиции
- `PUT /api/v1/portfolio/positions/{position_id}` - обновление позиции

Документация API: `http://localhost:8000/docs`

## Архитектура

```
telefolio/
├── app/
│   ├── api/                 # FastAPI эндпоинты
│   ├── bot/                 # Telegram бот
│   ├── core/                # Бизнес-логика
│   ├── database/            # Модели SQLAlchemy
│   ├── jobs/                # Celery задачи
│   └── providers/           # Провайдеры данных
├── alembic/                 # Миграции БД
├── docker-compose.yml       # Docker композиция
├── requirements.txt         # Python зависимости
└── config.py               # Конфигурация
```

## Модель данных

### Основные сущности

- **User**: Пользователи бота с настройками
- **Asset**: Каталог активов (подарки, стикеры)
- **Position**: Позиции в портфеле пользователя
- **PriceHistory**: История цен активов
- **FxRates**: Курсы валют
- **Alert**: Пользовательские алерты

### Поддерживаемые валюты

- **STARS**: Telegram Stars
- **TON**: TON Coin
- **EUR**: Евро
- **USD**: Доллар США

## Фоновые задачи

### Автоматические задачи

- **Обновление цен**: каждые 15 минут
- **Проверка алертов**: каждые 5 минут
- **Обновление курсов**: каждый час
- **Очистка старых файлов**: ежедневно в 02:00

### Ручные задачи

- Генерация CSV отчётов
- Создание PNG графиков
- Проверка алертов конкретного пользователя

## Разработка

### Установка зависимостей

```bash
pip install -r requirements.txt
```

### Запуск компонентов отдельно

**Бот:**

```bash
python -m app.bot.main
```

**API сервер:**

```bash
uvicorn app.main:app --reload
```

**Celery worker:**

```bash
celery -A app.jobs.celery worker --loglevel=info
```

**Celery beat:**

```bash
celery -A app.jobs.celery beat --loglevel=info
```

### Тестирование

```bash
pytest
```

## Конфигурация

Основные настройки в `config.py`:

- `default_base_currency`: Базовая валюта по умолчанию
- `default_fee_rate`: Комиссия по умолчанию
- `price_cache_ttl`: TTL кеша цен
- `alert_cooldown`: Период молчания алертов

## Мониторинг

### Логи

Логи компонентов можно посмотреть через Docker:

```bash
docker-compose logs bot
docker-compose logs web
docker-compose logs worker
```

### Веб-интерфейс базы данных

Для просмотра данных и выполнения SQL запросов используйте pgAdmin:

- **URL**: `http://localhost:8080`
- **Данные для входа**: `admin@admin.com` / `admin`
- **Подключение к БД**: `postgres:5432` / `telefolio` / `password`

### Метрики

- Время ответа API
- Количество активных алертов
- Статистика обновления цен
- Ошибки в фоновых задачах

## Безопасность

- Секреты передаются через переменные окружения
- Минимальные персональные данные (только Telegram ID)
- Валидация входных данных
- Обработка ошибок и исключений

## Roadmap

### v1.1 (Улучшения UX)

- Инлайн-поиск активов
- Быстрые шаблоны комиссий
- Мультипортфели

### v2.0 (Ончейн интеграция)

- Импорт TON NFT стикеров
- Флор-алерты для ончейн активов
- История ончейн сделок


## Лицензия

MIT License
