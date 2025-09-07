# Telefolio TMA Frontend

Мини-приложение Telegram для управления портфелем NFT подарков.

## Технологии

- **Next.js 14** - React фреймворк
- **TypeScript** - типизация
- **Tailwind CSS** - стилизация
- **shadcn/ui** - компоненты UI
- **TanStack Query** - управление состоянием и кэширование
- **TanStack Table** - таблицы данных
- **Recharts** - графики и диаграммы

## Установка

1. Установите зависимости:
```bash
npm install
```

2. Скопируйте файл окружения:
```bash
cp env.example .env.local
```

3. Настройте переменные окружения в `.env.local`:
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## Запуск

### Разработка
```bash
npm run dev
```

### Сборка
```bash
npm run build
npm start
```

## Структура проекта

```
src/
├── app/                 # Next.js App Router
│   ├── globals.css     # Глобальные стили
│   ├── layout.tsx      # Корневой layout
│   └── page.tsx        # Главная страница
├── components/         # React компоненты
│   ├── alerts/         # Компоненты уведомлений
│   ├── portfolio/      # Компоненты портфеля
│   ├── providers/      # Провайдеры контекста
│   └── ui/            # Базовые UI компоненты
├── hooks/             # Кастомные хуки
├── lib/               # Утилиты и API клиент
└── types/             # TypeScript типы
```

## Интеграция с Telegram

Приложение использует Telegram WebApp API для:
- Авторизации пользователя через `window.Telegram.WebApp.initData`
- Получения данных пользователя
- Адаптации под тему Telegram
- Использования нативных элементов управления

## API интеграция

Приложение работает с тем же API, что и Telegram бот:
- `/api/portfolio/stats` - статистика портфеля
- `/api/portfolio/positions` - позиции портфеля
- `/api/alerts` - уведомления

Все запросы включают заголовок `X-Telegram-Init-Data` для авторизации.

## Особенности

- **Адаптивный дизайн** - работает на всех устройствах
- **Тёмная/светлая тема** - автоматически адаптируется под тему Telegram
- **Офлайн поддержка** - кэширование данных через TanStack Query
- **Типизация** - полная типизация TypeScript
- **Производительность** - оптимизированные компоненты и запросы
