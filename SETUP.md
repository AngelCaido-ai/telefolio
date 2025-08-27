# 🚀 Быстрая настройка Telefolio

## Шаг 1: Настройка переменных окружения

Отредактируйте файл `.env` и укажите реальные значения:

```env
# Обязательные настройки
BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz  # Получите у @BotFather
API_SECRET_KEY=your-super-secret-key-here         # Сгенерируйте случайную строку

# Остальные настройки можно оставить по умолчанию
```

## Шаг 2: Запуск системы

```bash
# Запуск всех сервисов
docker-compose up --build

# Или запуск в фоновом режиме
docker-compose up -d --build
```

## Шаг 3: Проверка работы

1. **Telegram бот**: Найдите вашего бота и отправьте `/start`
2. **API**: Откройте http://localhost:8000/docs
3. **База данных**: Подключитесь к PostgreSQL на localhost:5432

## Полезные команды

```bash
# Проверка системы
python check_system.py

# Просмотр логов
docker-compose logs -f

# Остановка системы
docker-compose down

# Пересборка и запуск
docker-compose up --build --force-recreate
```

## Структура проекта

```
telefolio/
├── app/                    # Основной код приложения
│   ├── bot/               # Telegram бот
│   ├── api/               # FastAPI эндпоинты
│   ├── database/          # Модели базы данных
│   ├── core/              # Бизнес-логика
│   └── jobs/              # Фоновые задачи
├── alembic/               # Миграции базы данных
├── docker-compose.yml     # Конфигурация Docker
├── .env                   # Переменные окружения
└── README.md              # Подробная документация
```

## Поддержка

При возникновении проблем:

1. Проверьте логи: `docker-compose logs`
2. Убедитесь, что все порты свободны
3. Проверьте настройки в файле `.env`
