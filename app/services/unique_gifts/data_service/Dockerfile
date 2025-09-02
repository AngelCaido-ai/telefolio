# Dockerfile для Gifts Data Service (userbot)
FROM python:3.11-slim

# Установка системных зависимостей
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libffi-dev \
    libssl-dev \
    && rm -rf /var/lib/apt/lists/*

# Создание пользователя для безопасности
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Установка рабочей директории
WORKDIR /app

# Копирование requirements
COPY requirements.txt .

# Установка Python зависимостей
RUN pip install --no-cache-dir -r requirements.txt

# Дополнительные зависимости для Telegram
RUN pip install --no-cache-dir telethon cryptography

# Копирование кода приложения
COPY . .

# Создание директорий
RUN mkdir -p /app/sessions /app/logs && chown -R appuser:appuser /app

# Переключение на пользователя
USER appuser

# Переменные окружения
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

# Healthcheck
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8001/health || exit 1

# Expose порт
EXPOSE 8001

# Команда запуска
CMD ["python", "-m", "uvicorn", "data_service.server:app", "--host", "0.0.0.0", "--port", "8001"]
