# API Документация - Unique Gifts Service

Полная документация API для сервиса уникальных подарков пользователей Telegram.

## Обзор архитектуры

Сервис состоит из двух микросервисов:
1. **Unique Gifts API** (порт 8000) - публичный API с бизнес-логикой
2. **Gifts Data Service** (порт 8001) - приватный сервис с Telegram userbot

## Public API (Unique Gifts API)

### Base URL
```
http://localhost:8000
```

### Аутентификация
В текущей версии аутентификация не требуется. В продакшене будет добавлена JWT аутентификация.

---

## Эндпойнты

### 1. Health Check

**GET** `/health`

Проверка состояния сервиса.

**Ответ:**
```json
{
  "service_name": "unique_gifts_api",
  "status": "healthy",
  "uptime": 3600.5,
  "error_rate": 0.01,
  "avg_response_time": 0.15,
  "details": {
    "requests_total": 1000,
    "errors_total": 10,
    "cache_hits": 800,
    "cache_hit_rate": 0.8,
    "data_service_healthy": true
  }
}
```

**Статусы:**
- `200 OK` - сервис здоров
- `206 Partial Content` - сервис работает с ограничениями  
- `503 Service Unavailable` - сервис недоступен

---

### 2. Получение подарков пользователя

**GET** `/users/{user}/gifts`

Получить уникальные подарки пользователя с возможностью фильтрации.

**Параметры пути:**
- `user` (string) - ID или username пользователя Telegram

**Query параметры:**
- `collection` (string, optional) - Фильтр по коллекции (название или slug)
- `limit` (integer, optional) - Количество результатов (1-100, по умолчанию 20)
- `offset` (integer, optional) - Смещение для пагинации (по умолчанию 0)
- `viewer` (string, optional) - ID пользователя, который просматривает (для кэширования)

**Примеры запросов:**
```bash
# Базовый запрос
GET /users/username/gifts

# С фильтром по коллекции
GET /users/123456789/gifts?collection=Snoop%20Dogg&limit=10

# С пагинацией
GET /users/username/gifts?limit=20&offset=40
```

**Успешный ответ (200 OK):**
```json
{
  "gifts": [
    {
      "unique_key": "model:12345",
      "title": "Snoop Dogg Backdrop Gold",
      "is_upgraded": true,
      "model_id": "12345",
      "collection": {
        "name": "Snoop Dogg",
        "slug": "snoop-dogg"
      },
      "media": {
        "image_url": "https://example.com/image.jpg",
        "video_url": "https://example.com/video.mp4"
      },
      "received_at": "2024-01-15T10:30:00Z",
      "pinned": true,
      "price": 1500,
      "currency": "STARS"
    }
  ],
  "total_count": 1,
  "has_more": false,
  "next_offset": null,
  "partial": false,
  "cache_hit": true
}
```

**Частичный ответ (206 Partial Content):**
```json
{
  "gifts": [...],
  "total_count": 5,
  "has_more": true,
  "next_offset": 20,
  "partial": true,
  "cache_hit": false
}
```

**Коды ошибок:**
- `400 Bad Request` - неверные параметры
- `503 Service Unavailable` - Data Service недоступен
- `500 Internal Server Error` - внутренняя ошибка

---

### 3. Административные эндпойнты

#### Очистка кэша

**POST** `/cache/clear`

Очистить весь кэш сервиса.

**Ответ:**
```json
{
  "message": "Cache cleared successfully"
}
```

#### Статистика кэша

**GET** `/cache/stats`

Получить статистику использования кэша.

**Ответ:**
```json
{
  "total_keys": 1500,
  "response_keys": 1000,
  "metadata_keys": 400,
  "negative_keys": 100,
  "memory_usage": 52428800
}
```

#### Статистика сервиса

**GET** `/stats`

Получить детальную статистику работы сервиса.

**Ответ:**
```json
{
  "health": {
    "service_name": "unique_gifts_api",
    "status": "healthy",
    "uptime": 3600.5,
    "error_rate": 0.01
  },
  "data_client_stats": {
    "circuit_open": false,
    "failure_count": 0,
    "base_url": "http://gifts-data-service:8001"
  },
  "processor_stats": {
    "collection_cache_size": 50
  }
}
```

---

## Модели данных

### UniqueGift
```typescript
interface UniqueGift {
  unique_key: string;        // Уникальный ключ подарка
  title: string;             // Полное название
  is_upgraded: boolean;      // Апгрейженный подарок
  model_id: string;          // ID модели
  collection?: {             // Информация о коллекции
    name: string;
    slug: string;
  };
  media?: {                  // Медиа файлы
    image_url?: string;
    video_url?: string;
  };
  received_at?: string;      // Время получения (ISO 8601)
  pinned: boolean;           // Закреплен ли подарок
  price?: number;            // Цена в STARS
  currency?: string;         // Валюта
}
```

### GiftsResponse
```typescript
interface GiftsResponse {
  gifts: UniqueGift[];       // Массив подарков
  total_count: number;       // Общее количество
  has_more: boolean;         // Есть ли еще результаты
  next_offset?: number;      // Следующее смещение
  partial: boolean;          // Частичные данные
  cache_hit: boolean;        // Данные из кэша
}
```

---

## Internal API (Data Service)

**Внимание:** Этот API предназначен только для внутреннего использования!

### Base URL
```
http://gifts-data-service:8001
```

### Эндпойнты

#### Получение сырых данных подарков

**GET** `/raw/chat-gifts`

**Параметры:**
- `user` (required) - ID или username пользователя
- `visibility` (optional) - Видимость подарков (shown/hidden)
- `exclude_upgraded` (optional) - Исключить апгрейженные
- `only_upgraded` (optional) - Только апгрейженные
- `limit` (optional) - Количество результатов (1-1000)
- `offset` (optional) - Смещение

#### Детализация апгрейженного подарка

**GET** `/raw/upgraded-gift`

**Параметры:**
- `slug` (required) - Slug подарка

#### Количество подарков

**GET** `/raw/chat-gifts-count`

**Параметры:**
- `user` (required) - ID или username пользователя
- `visibility` (optional) - Видимость подарков

---

## Обработка ошибок

### Стандартные коды ошибок

- `400 Bad Request` - Неверные параметры запроса
- `401 Unauthorized` - Требуется аутентификация
- `403 Forbidden` - Доступ запрещен  
- `404 Not Found` - Пользователь не найден
- `429 Too Many Requests` - Превышен лимит запросов
- `503 Service Unavailable` - Сервис временно недоступен
- `500 Internal Server Error` - Внутренняя ошибка сервера

### Формат ошибок

```json
{
  "error": "Service Unavailable",
  "detail": "Data service is temporarily unavailable due to rate limiting"
}
```

### Специфичные ошибки

#### FloodWait (429)
```json
{
  "error": "Too Many Requests",
  "detail": "FloodWait: 60 seconds",
  "retry_after": 60
}
```

#### Частичные данные (206)
Возвращается нормальный ответ с `partial: true`.

---

## Кэширование

### Стратегия кэширования
- **Response Cache**: 30-60 секунд для ответов API
- **Metadata Cache**: 1 час для метаданных подарков
- **Negative Cache**: 10-30 секунд для отсутствующих данных

### Ключи кэша
Формат: `viewer:{viewer_id}:user:{user_id}:collection:{collection_filter}`

### Stale-While-Revalidate
При недоступности Data Service возвращаются устаревшие данные из кэша с флагом `partial: true`.

---

## Rate Limiting

### Лимиты
- **API запросы**: 10 запросов/секунду per IP
- **Health check**: 1 запрос/секунду per IP
- **Data Service**: 10 запросов/минуту (глобально)

### Headers
```
X-RateLimit-Limit: 10
X-RateLimit-Remaining: 8
X-RateLimit-Reset: 1640995200
```

---

## Примеры использования

### JavaScript/TypeScript
```typescript
// Получение подарков пользователя
async function getUserGifts(username: string, collection?: string) {
  const params = new URLSearchParams();
  if (collection) params.set('collection', collection);
  
  const response = await fetch(
    `http://localhost:8000/users/${username}/gifts?${params}`
  );
  
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}: ${response.statusText}`);
  }
  
  const data = await response.json();
  
  if (data.partial) {
    console.warn('Partial data returned due to service limitations');
  }
  
  return data;
}

// Пример использования
try {
  const gifts = await getUserGifts('username', 'Snoop Dogg');
  console.log(`Found ${gifts.gifts.length} unique gifts`);
} catch (error) {
  console.error('Failed to fetch gifts:', error);
}
```

### Python
```python
import httpx
from typing import Optional, Dict, Any

class UniqueGiftsClient:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.client = httpx.AsyncClient()
    
    async def get_user_gifts(
        self, 
        user: str, 
        collection: Optional[str] = None,
        limit: int = 20,
        offset: int = 0
    ) -> Dict[str, Any]:
        params = {"limit": limit, "offset": offset}
        if collection:
            params["collection"] = collection
        
        response = await self.client.get(
            f"{self.base_url}/users/{user}/gifts",
            params=params
        )
        response.raise_for_status()
        return response.json()

# Использование
async def main():
    client = UniqueGiftsClient()
    try:
        gifts = await client.get_user_gifts("username", "Snoop Dogg")
        print(f"Found {len(gifts['gifts'])} unique gifts")
    except httpx.HTTPError as e:
        print(f"HTTP Error: {e}")
```

### cURL
```bash
# Базовый запрос
curl -X GET "http://localhost:8000/users/username/gifts" \
  -H "Accept: application/json"

# С параметрами
curl -X GET "http://localhost:8000/users/username/gifts?collection=Snoop%20Dogg&limit=10" \
  -H "Accept: application/json"

# Health check
curl -X GET "http://localhost:8000/health"

# Очистка кэша
curl -X POST "http://localhost:8000/cache/clear"
```

---

## Мониторинг и отладка

### Health Check
Регулярно проверяйте `/health` эндпойнт для мониторинга состояния сервиса.

### Логирование
Все запросы логируются с уровнем INFO, ошибки - с уровнем ERROR.

### Метрики
- Время ответа
- Количество запросов
- Коэффициент попаданий в кэш
- Количество ошибок

### Алерты
Настройте алерты на:
- Error rate > 5%
- Response time > 2s
- Data Service недоступен > 1 минуты
- Cache hit rate < 50%
