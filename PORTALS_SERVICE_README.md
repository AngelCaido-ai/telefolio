# Portals API Service

Сервис для работы с Portals API - маркетплейсом NFT подарков Telegram.

## Описание

Этот сервис предоставляет полную интеграцию с Portals API для:
- Поиска NFT подарков
- Получения информации о коллекциях
- Синхронизации данных с базой данных
- Обновления цен активов
- Получения статистики рынка

## Установка зависимостей

Добавьте в `requirements.txt`:
```
pyrogram==2.0.106
curl-cffi==0.5.10
```

Установите зависимости:
```bash
pip install -r requirements.txt
```

## Настройка

### 1. Переменные окружения

Добавьте в `.env` файл:
```env
# Telegram API (получить на https://my.telegram.org/auth)
TELEGRAM_API_ID=your_api_id
TELEGRAM_API_HASH=your_api_hash
```

### 2. Получение Telegram API ключей

1. Перейдите на https://my.telegram.org/auth
2. Войдите в свой аккаунт Telegram
3. Перейдите в "API development tools"
4. Создайте новое приложение
5. Скопируйте `api_id` и `api_hash`

## Использование

### 1. Базовое использование

```python
from app.database.base import get_db
from app.providers.portals_service import PortalsService
from app.providers.portals_models import PortalsSearchRequest

# Получаем сессию базы данных
db = next(get_db())

# Создаем сервис
portals_service = PortalsService(db)

# Ищем подарки
search_request = PortalsSearchRequest(
    filter_by_collections="Stellar Rocket",
    status="listed",
    limit=20
)

result = await portals_service.search_nfts(search_request)
print(f"Найдено {len(result.results)} подарков")
```

### 2. Поиск по различным критериям

```python
# Самые дорогие подарки на черном фоне
search_request = PortalsSearchRequest(
    filter_by_backdrops="Black",
    status="listed",
    sort_by="price desc",
    limit=10
)

# Дешевые подарки определенной модели
search_request = PortalsSearchRequest(
    filter_by_models="Rocket",
    max_price=Decimal("100.0"),
    status="listed",
    sort_by="price asc"
)

# Недавно выставленные подарки
search_request = PortalsSearchRequest(
    status="listed",
    sort_by="listed_at desc",
    limit=20
)
```

### 3. Синхронизация с базой данных

```python
# Синхронизировать найденные подарки с базой данных
assets = await portals_service.search_and_sync_assets(
    search_request, 
    sync_to_db=True
)

print(f"Синхронизировано {len(assets)} активов")
```

### 4. Получение информации о коллекциях

```python
# Получить список всех коллекций
collections = await portals_service.get_collections()

for collection in collections:
    print(f"{collection.name}: {collection.total_nfts} NFT")
    print(f"Модели: {collection.models}")
    print(f"Фоны: {collection.backdrops}")
```

### 5. Статистика рынка

```python
# Получить статистику рынка
stats = await portals_service.get_market_stats()

print(f"Всего на продаже: {stats.total_listed}")
print(f"Средняя цена: {stats.average_price} {stats.price_currency}")
print(f"Диапазон цен: {stats.min_price} - {stats.max_price}")
```

## API Endpoints

Сервис предоставляет следующие REST API endpoints:

### Поиск подарков
```
GET /api/v1/portals/search
```

Параметры:
- `filter_by_collections` - Названия коллекций через запятую
- `filter_by_models` - Модели подарков через запятую
- `filter_by_backdrops` - Фоны подарков через запятую
- `external_collection_number` - Номер коллекции
- `min_price` - Минимальная цена
- `max_price` - Максимальная цена
- `limit` - Количество результатов (1-100)
- `offset` - Смещение
- `status` - Статус (listed/unlisted)
- `sort_by` - Сортировка (price desc, price asc, listed_at desc, etc.)

### Получение NFT по ID
```
GET /api/v1/portals/nft/{nft_id}
```

### Список коллекций
```
GET /api/v1/portals/collections
```

### Статистика рынка
```
GET /api/v1/portals/stats
```

### Синхронизация активов
```
POST /api/v1/portals/sync
```

### Готовые запросы
```
GET /api/v1/portals/popular    # Популярные подарки
GET /api/v1/portals/recent     # Недавние подарки
GET /api/v1/portals/cheap      # Дешевые подарки
```

## Автоматические задачи

### Обновление цен

Создана задача для автоматического обновления цен из Portals API:

```python
from app.jobs.tasks.portals_price_updater import update_portals_prices

# Запуск задачи обновления цен
update_portals_prices.delay()
```

### Синхронизация активов

```python
from app.jobs.tasks.portals_price_updater import sync_portals_assets

# Синхронизация активов определенной коллекции
sync_portals_assets.delay(collection_name="Stellar Rocket", limit=100)
```

## Примеры использования

Смотрите файл `example_portals_usage.py` для полных примеров использования всех функций сервиса.

## Обработка ошибок

Сервис включает полную обработку ошибок:
- Автоматическое обновление токенов авторизации
- Повторные попытки при временных сбоях
- Логирование всех операций
- Graceful degradation при недоступности API

## Лимиты и ограничения

- Максимум 100 результатов за один запрос
- Токен авторизации действует более 24 часов
- Рекомендуется не более 1 запроса в секунду
- Автоматическое кэширование токенов

## Мониторинг

Все операции логируются с уровнем INFO. Для отладки установите уровень DEBUG:

```python
import logging
logging.getLogger('app.providers.portals').setLevel(logging.DEBUG)
```

## Безопасность

- Токены авторизации кэшируются в памяти
- Никакие учетные данные не сохраняются в базе данных
- Все HTTP запросы используют HTTPS
- Автоматическая очистка ресурсов при завершении работы
