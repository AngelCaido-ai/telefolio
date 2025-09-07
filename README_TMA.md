# Telefolio - Telegram Mini App

Полнофункциональное приложение для управления портфелем Telegram NFT подарков с веб-интерфейсом и Telegram ботом.

## 🚀 Быстрый старт

### 1. Запуск через Docker

```bash
# Клонируйте репозиторий
git clone <repository-url>
cd telefolio

# Запустите все сервисы
docker-compose up -d

# Настройте бота
python setup_tma_bot.py
```

### 2. Локальная разработка

```bash
# Backend
pip install -r requirements.txt
python -m uvicorn app.main:app --reload

# Frontend
cd tma-frontend
npm install
npm run dev
```

## 📱 Что включено

### Telegram Bot
- Команды для управления портфелем
- Уведомления о ценах
- Интеграция с веб-приложением

### TMA Frontend (Next.js)
- Современный React интерфейс
- Графики и диаграммы
- Управление уведомлениями
- Адаптивный дизайн

### Backend API
- FastAPI сервер
- PostgreSQL база данных
- Redis кэширование
- Celery фоновые задачи

## 🏗️ Архитектура

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Telegram Bot  │    │   TMA Frontend  │    │   FastAPI Backend │
│                 │    │   (Next.js)     │    │                 │
│  - Команды      │    │  - React UI     │    │  - API Endpoints │
│  - Уведомления  │    │  - TanStack Q   │    │  - Auth          │
│  - WebApp       │    │  - Charts       │    │  - Database      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 🛠️ Технологии

### Frontend
- **Next.js 14** - React фреймворк
- **TypeScript** - типизация
- **Tailwind CSS** - стилизация
- **shadcn/ui** - компоненты UI
- **TanStack Query** - управление состоянием
- **Recharts** - графики
- **Telegram WebApp API** - интеграция с Telegram

### Backend
- **FastAPI** - API сервер
- **PostgreSQL** - база данных
- **Redis** - кэширование
- **Celery** - фоновые задачи
- **SQLAlchemy** - ORM
- **Alembic** - миграции

## 📊 Функции

### Портфель
- Просмотр всех позиций
- Расчет прибыли/убытка
- Графики динамики
- Экспорт данных

### Уведомления
- Уведомления о ценах
- Уведомления о прибыли
- Настраиваемые правила
- Автоматические уведомления

### Аналитика
- Статистика портфеля
- Графики доходности
- История сделок
- Отчеты

## 🔧 Настройка

### 1. Переменные окружения

Создайте файл `.env`:

```env
# Database
DATABASE_URL=postgresql://telefolio:password@localhost:5432/telefolio_db

# Redis
REDIS_URL=redis://localhost:6379/0

# Telegram
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_WEBHOOK_URL=https://your-domain.com/webhook

# API
API_HOST=0.0.0.0
API_PORT=8000

# Environment
ENVIRONMENT=development
DEBUG=true
```

### 2. Настройка бота

```bash
# Настройте бота для TMA
python setup_tma_bot.py
```

### 3. Инициализация базы данных

```bash
# Создайте миграции
alembic upgrade head

# Инициализируйте базу данных
python init_db.py
```

## 🚀 Деплой

### 1. Подготовка

```bash
# Соберите фронтенд
cd tma-frontend
npm run build

# Соберите Docker образы
docker-compose build
```

### 2. Продакшн

```bash
# Запустите в продакшне
docker-compose -f docker-compose.prod.yml up -d
```

### 3. Настройка домена

- Настройте SSL сертификат
- Обновите WebApp URL в боте
- Настройте CORS для вашего домена

## 📱 Использование

### 1. Telegram Bot

- Откройте бота в Telegram
- Используйте команды для управления
- Нажмите кнопку меню для веб-приложения

### 2. TMA Frontend

- Откройте веб-приложение через бота
- Просматривайте портфель
- Настраивайте уведомления
- Анализируйте данные

## 🔍 API Документация

После запуска сервера:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🧪 Тестирование

```bash
# Backend тесты
pytest

# Frontend тесты
cd tma-frontend
npm test
```

## 📈 Мониторинг

- Логи FastAPI
- Метрики TanStack Query
- Ошибки JavaScript
- Производительность

## 🔒 Безопасность

- Проверка подписи Telegram
- Валидация входных данных
- CORS политики
- Rate limiting
- HTTPS в продакшне

## 🤝 Вклад в проект

1. Форкните репозиторий
2. Создайте ветку для функции
3. Внесите изменения
4. Создайте Pull Request

## 📄 Лицензия

MIT License

## 🆘 Поддержка

- Документация: [TMA_SETUP.md](TMA_SETUP.md)
- Быстрый старт: [tma-frontend/QUICK_START.md](tma-frontend/QUICK_START.md)
- Issues: GitHub Issues

## 🎯 Roadmap

- [ ] Мобильное приложение
- [ ] Расширенная аналитика
- [ ] Интеграция с биржами
- [ ] Социальные функции
- [ ] API для сторонних разработчиков
