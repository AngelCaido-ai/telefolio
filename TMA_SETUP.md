# Настройка Telegram Mini App (TMA) для Telefolio

## Обзор

Telegram Mini App (TMA) - это веб-приложение, которое запускается внутри Telegram и предоставляет пользователям удобный интерфейс для управления портфелем NFT подарков.

## Архитектура

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Telegram Bot  │    │   TMA Frontend  │    │   FastAPI Backend │
│                 │    │   (Next.js)     │    │                 │
│  - Команды      │    │  - React UI     │    │  - API Endpoints │
│  - Уведомления  │    │  - TanStack Q   │    │  - Auth          │
│  - WebApp       │    │  - Charts       │    │  - Database      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## Технологии

### Frontend (TMA)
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

## Установка и запуск

### 1. Настройка бэкенда

```bash
# Клонируйте репозиторий
git clone <repository-url>
cd telefolio

# Установите зависимости
pip install -r requirements.txt

# Настройте переменные окружения
cp env.example .env
# Отредактируйте .env файл

# Запустите через Docker
docker-compose up -d
```

### 2. Настройка TMA Frontend

```bash
# Перейдите в папку TMA
cd tma-frontend

# Установите зависимости
npm install

# Настройте переменные окружения
cp env.example .env.local
# Отредактируйте .env.local

# Запустите в режиме разработки
npm run dev
```

### 3. Настройка Telegram бота

1. Создайте бота через [@BotFather](https://t.me/BotFather)
2. Получите токен бота
3. Настройте WebApp:

```
/setmenubutton
@your_bot_username
Portfolio
https://your-domain.com/tma
```

4. Настройте команды:

```
/setcommands
@your_bot_username
start - Запустить бота
portfolio - Портфель
alerts - Уведомления
settings - Настройки
help - Помощь
```

## API Endpoints

### TMA API (без префикса)

- `GET /api/portfolio/stats` - статистика портфеля
- `GET /api/portfolio/positions` - позиции портфеля
- `GET /api/portfolio/positions/{id}/history` - история цены
- `GET /api/alerts` - уведомления
- `POST /api/alerts` - создать уведомление
- `PUT /api/alerts/{id}` - обновить уведомление
- `DELETE /api/alerts/{id}` - удалить уведомление

### Авторизация

Все TMA endpoints требуют заголовок `X-Telegram-Init-Data` с данными авторизации Telegram WebApp.

## Структура проекта

```
telefolio/
├── app/                    # Backend (FastAPI)
│   ├── api/endpoints/     # API endpoints
│   │   └── tma.py        # TMA endpoints
│   ├── bot/              # Telegram bot
│   ├── database/         # Database models
│   └── services/         # Business logic
├── tma-frontend/         # TMA Frontend (Next.js)
│   ├── src/
│   │   ├── app/         # Next.js App Router
│   │   ├── components/  # React components
│   │   ├── hooks/       # Custom hooks
│   │   ├── lib/         # Utilities
│   │   └── types/       # TypeScript types
│   └── public/          # Static files
└── docker-compose.yml   # Docker configuration
```

## Особенности TMA

### 1. Авторизация
- Использует `window.Telegram.WebApp.initData`
- Проверка подписи через HMAC
- Автоматическое создание пользователей

### 2. UI/UX
- Адаптивный дизайн
- Тёмная/светлая тема (автоматически)
- Нативные элементы Telegram
- Haptic feedback

### 3. Производительность
- Кэширование через TanStack Query
- Оптимизированные запросы
- Lazy loading компонентов

### 4. Безопасность
- Проверка подписи Telegram
- CORS настройки
- Валидация данных

## Разработка

### Локальная разработка

```bash
# Backend
docker-compose up -d postgres redis
python -m uvicorn app.main:app --reload

# Frontend
cd tma-frontend
npm run dev
```

### Тестирование TMA

1. Откройте [@BotFather](https://t.me/BotFather)
2. Создайте тестового бота
3. Настройте WebApp URL: `http://localhost:3000`
4. Откройте бота в Telegram
5. Нажмите кнопку меню

### Продакшн деплой

1. Настройте домен для TMA
2. Обновите WebApp URL в боте
3. Настройте SSL сертификат
4. Запустите через Docker

## Мониторинг

- Логи FastAPI
- Метрики TanStack Query
- Ошибки JavaScript
- Производительность

## Безопасность

- Проверка подписи Telegram
- Валидация входных данных
- CORS политики
- Rate limiting
- HTTPS в продакшне

## Поддержка

- Документация API
- Логирование ошибок
- Мониторинг производительности
- Резервное копирование
