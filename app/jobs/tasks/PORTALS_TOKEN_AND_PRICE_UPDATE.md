## Обновление токена Portals и запуск задачи обновления цен

Ниже — краткая инструкция, как обновить токен для Portals API и вручную запустить задачу обновления цен внутри Docker.

### 1) Подготовка окружения
- Убедитесь, что в `.env` указаны ключи Telegram API:
  - `TELEGRAM_API_ID`
  - `TELEGRAM_API_HASH`
- Контейнеры `postgres`, `redis`, `worker` должны быть запущены:
```bash
docker compose up -d postgres redis worker
```

### 2) Обновление (получение) токена Portals
Вариант A. Через локальный скрипт (рекомендуется при ошибке 401 AUTH_KEY_UNREGISTERED):
1. Удалите файл с сессией, если есть ошибка авторизации:
```bash
del telefolio_auth.session
```
2. Запустите скрипт авторизации Telegram локально (не в Docker):
```bash
python setup_telegram_auth.py
```
3. Следуйте инструкциям в консоли (введите телефон и код). В конце скрипт выведет токен в формате `tma ...`.
4. Сохраните токен:
   - В файл `portals_token.txt` (используется сервисом Portals):
```bash
echo YOUR_TMA_TOKEN> portals_token.txt
```
   - И/или в `.env`:
```bash
setx PORTALS_AUTH_TOKEN "YOUR_TMA_TOKEN"
```

Вариант B. Если у вас уже есть валидный токен (из бота/файла):
- Обновите `portals_token.txt` содержимым действующего `tma ...` токена:
```bash
echo YOUR_TMA_TOKEN> portals_token.txt
```

После обновления токена перезапустите воркер (чтобы он подхватил изменения):
```bash
docker compose restart worker
```

### 3) Ручной запуск задачи обновления цен Portals
- Запустите задачу Celery `update_portals_prices`:
```bash
docker compose exec worker \
  celery -A app.jobs.celery call update_portals_prices --args='[]' --kwargs='{}'
```
- Посмотреть логи выполнения:
```bash
docker compose logs -f worker
```
- Проверить результат по `task-id`:
```bash
docker compose exec worker \
  celery -A app.jobs.celery result <TASK_ID> --traceback
```

### 4) Частые проблемы и их решение
- 401 AUTH_KEY_UNREGISTERED (Pyrogram/Telegram):
  - Удалите `telefolio_auth.session`.
  - Убедитесь, что `TELEGRAM_API_ID` и `TELEGRAM_API_HASH` заданы в `.env`.
  - Повторно выполните `python setup_telegram_auth.py` и сохраните новый токен в `portals_token.txt`.
  - Перезапустите воркер: `docker compose restart worker`.

- Токен устарел/истёк:
  - Получите новый токен по шагам из раздела 2 и обновите `portals_token.txt`.
  - Перезапустите воркер.

- Задача не стартует: сообщение «Task already running (Redis lock)»:
  - Сбросьте блокировку в Redis и запустите снова:
```bash
docker compose exec redis redis-cli DEL portals_price_update_lock
docker compose exec worker celery -A app.jobs.celery call update_portals_prices --args='[]' --kwargs='{}'
```

- Нет результатов по поиску NFT в логах (0 найдено):
  - Проверьте корректность токена (часто проблема в невалидном `tma` токене).
  - Убедитесь, что коллекция/модель/фон существуют в Portals и заданы без опечаток.

### 5) Автозапуск
- Планировщик (`scheduler`) может планировать задачи сам, но для форс-обновления используйте ручной запуск по шагу 3.

Готово. Если потребуется — добавим автоматическое продление токена и уведомления в Telegram.


