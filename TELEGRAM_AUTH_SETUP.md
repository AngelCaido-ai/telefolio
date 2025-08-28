# Настройка авторизации Telegram для Portals API

## 🔐 Шаг 1: Получение API ключей

1. Перейдите на https://my.telegram.org/auth
2. Войдите в свой аккаунт Telegram
3. Перейдите в раздел "API development tools"
4. Создайте новое приложение:
   - **App title**: Telefolio
   - **Short name**: telefolio
   - **Platform**: Desktop
5. Сохраните полученные `api_id` и `api_hash`

## 📝 Шаг 2: Настройка .env файла

Добавьте в ваш `.env` файл:

```env
# Telegram API Configuration (для Portals API)
TELEGRAM_API_ID=your_api_id_here
TELEGRAM_API_HASH=your_api_hash_here
```

## 🚀 Шаг 3: Получение токена авторизации

### Важно: Запускайте этот скрипт ЛОКАЛЬНО (не в Docker)!

```bash
# Установите зависимости локально
pip install pyrogram TgCrypto

# Запустите скрипт авторизации
python setup_telegram_auth.py
```

### Что произойдет:

1. Скрипт запросит номер телефона
2. Введите ваш номер телефона в международном формате (например: +1234567890)
3. Telegram отправит код подтверждения
4. Введите полученный код
5. Скрипт получит токен для Portals API

### Пример вывода:

```
🔐 Начинаем авторизацию в Telegram...
📱 Вам потребуется ввести номер телефона и код подтверждения
Enter phone number: +1234567890
Enter the code you received: 12345
✅ Успешно авторизованы в Telegram!
🔍 Получаем информацию о боте Portals...
🌐 Запрашиваем веб-вью от бота Portals...
🎉 Токен успешно получен!
🔑 Токен: tma query_id=AAHdF6IQAAAAAN0XohDhrOrc&user=%7B%22id%22%3A123456789%2C%22first_name%22%3A%22Your%20Name%22%2C%22last_name%22%3A%22%22%2C%22username%22%3A%22your_username%22%2C%22language_code%22%3A%22en%22%7D&auth_date=1234567890&hash=abc123def456...

📝 Сохраните этот токен в .env файл:
PORTALS_AUTH_TOKEN=tma query_id=AAHdF6IQAAAAAN0XohDhrOrc&user=%7B%22id%22%3A123456789%2C%22first_name%22%3A%22Your%20Name%22%2C%22last_name%22%3A%22%22%2C%22username%22%3A%22your_username%22%2C%22language_code%22%3A%22en%22%7D&auth_date=1234567890&hash=abc123def456...
```

## 📋 Шаг 4: Обновление .env файла

Добавьте полученный токен в ваш `.env` файл:

```env
# Portals API Token (получается через setup_telegram_auth.py)
PORTALS_AUTH_TOKEN=tma query_id=AAHdF6IQAAAAAN0XohDhrOrc&user=...
```

## 🔄 Шаг 5: Перезапуск Docker контейнеров

```bash
docker-compose restart worker scheduler
```

## ✅ Шаг 6: Проверка работы

```bash
# Проверьте, что задачи зарегистрированы
docker-compose exec worker celery -A app.jobs.celery inspect registered

# Запустите задачу вручную
docker-compose exec worker celery -A app.jobs.celery call update_portals_prices

# Проверьте логи
docker-compose logs --tail=20 worker
```

## 🔧 Устранение проблем

### Ошибка "EOF when reading a line"
- Убедитесь, что токен получен правильно
- Проверьте, что `PORTALS_AUTH_TOKEN` добавлен в `.env` файл
- Перезапустите контейнеры после добавления токена

### Ошибка "unable to open database file"
- Это нормально, скрипт создаст файл сессии автоматически
- Файл сессии будет сохранен в текущей директории

### Ошибка авторизации
- Проверьте правильность `TELEGRAM_API_ID` и `TELEGRAM_API_HASH`
- Убедитесь, что номер телефона введен в международном формате
- Проверьте, что код подтверждения введен правильно

## 📚 Дополнительная информация

- Токен действует длительное время (обычно несколько месяцев)
- При необходимости можно получить новый токен, запустив скрипт повторно
- Файл сессии `telefolio_auth.session` можно удалить после получения токена
