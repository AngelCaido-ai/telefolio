# Быстрый старт TMA Frontend

## Установка

```bash
# 1. Установите зависимости
npm install

# 2. Настройте переменные окружения
cp env.example .env.local

# 3. Отредактируйте .env.local
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## Запуск

```bash
# Режим разработки
npm run dev

# Сборка
npm run build
npm start
```

## Структура

```
src/
├── app/                 # Next.js App Router
│   ├── globals.css     # Стили
│   ├── layout.tsx      # Layout
│   └── page.tsx        # Главная страница
├── components/         # React компоненты
│   ├── portfolio/      # Портфель
│   ├── alerts/         # Уведомления
│   └── ui/            # UI компоненты
├── hooks/             # Кастомные хуки
├── lib/               # Утилиты и API
└── types/             # TypeScript типы
```

## Основные компоненты

- **PortfolioOverview** - статистика портфеля
- **PortfolioChart** - график портфеля
- **PortfolioTable** - таблица позиций
- **AlertsPanel** - панель уведомлений
- **CreateAlertModal** - создание уведомлений

## API интеграция

Приложение работает с теми же данными, что и Telegram бот:

- `/api/portfolio/stats` - статистика
- `/api/portfolio/positions` - позиции
- `/api/alerts` - уведомления

## Telegram WebApp

- Авторизация через `window.Telegram.WebApp.initData`
- Адаптация под тему Telegram
- Нативные элементы управления

## Разработка

```bash
# Запуск в режиме разработки
npm run dev

# Проверка типов
npm run type-check

# Линтинг
npm run lint
```

## Docker

```bash
# Сборка образа
docker build -t telefolio-tma .

# Запуск контейнера
docker run -p 3000:3000 telefolio-tma
```

## Продакшн

```bash
# Сборка
npm run build

# Запуск
npm start
```

## Troubleshooting

### Ошибка авторизации
- Проверьте, что приложение запускается в Telegram
- Убедитесь, что `window.Telegram.WebApp` доступен

### Ошибки API
- Проверьте `NEXT_PUBLIC_API_URL`
- Убедитесь, что бэкенд запущен
- Проверьте CORS настройки

### Проблемы со стилями
- Убедитесь, что Tailwind CSS настроен
- Проверьте импорты в `globals.css`
