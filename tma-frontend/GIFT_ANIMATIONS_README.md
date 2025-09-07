# 🎁 Анимации подарков Telegram

Этот проект теперь поддерживает отображение оригинальных анимаций подарков Telegram с использованием Fragment API и Lottie-анимаций.

## 🚀 Возможности

- **Оригинальные анимации**: Загружаем настоящие Lottie-анимации из Fragment API
- **Фон и символы**: Отображаем оригинальные фоны и символы подарков
- **Настраиваемость**: Полный контроль над параметрами анимации
- **Производительность**: Оптимизированная загрузка и кэширование
- **Обработка ошибок**: Graceful fallback при проблемах с загрузкой

## 📦 Компоненты

### GiftAnimation

Универсальный компонент для отображения любого подарка Telegram:

```tsx
import { GiftAnimation } from '@/components/portfolio/GiftAnimation'

<GiftAnimation
  slug="cloverpin-111"
  width={280}
  height={280}
  loop={true}
  autoplay={true}
  showBackground={true}
  showSymbol={true}
/>
```

**Параметры:**
- `slug` - слаг подарка (например, "cloverpin-111")
- `width` - ширина анимации (по умолчанию 280)
- `height` - высота анимации (по умолчанию 280)
- `loop` - зацикливать анимацию (по умолчанию true)
- `autoplay` - автозапуск (по умолчанию true)
- `showBackground` - показывать фон (по умолчанию true)
- `showSymbol` - показывать символ (по умолчанию true)

### CloverPinGift

Специализированный компонент для Clover Pin:

```tsx
import { CloverPinGift } from '@/components/portfolio/GiftAnimation'

<CloverPinGift className="w-full h-auto" />
```

### CloverPinAnimation

Обновленный компонент, использующий новый GiftAnimation:

```tsx
import { CloverPinAnimation } from '@/components/portfolio/CloverPinAnimation'

<CloverPinAnimation className="w-full h-auto" />
```

## 🔗 API Endpoints

### Метаданные подарка
```
GET https://nft.fragment.com/gift/{slug}.json
```

Возвращает JSON с информацией о подарке:
```json
{
  "background": "https://...",
  "symbol": "https://...",
  "lottie_url": "https://...",
  "name": "Clover Pin",
  "description": "..."
}
```

### Lottie анимация
```
GET https://nft.fragment.com/gift/{slug}.lottie.json
```

Возвращает Lottie JSON для анимации.

## 🎯 Популярные подарки

| Слаг | Название | Описание |
|------|----------|----------|
| `cloverpin-111` | Clover Pin | Клевер с анимацией |
| `star-1` | Star | Звезда |
| `heart-1` | Heart | Сердце |
| `fire-1` | Fire | Огонь |
| `thumbs-up-1` | Thumbs Up | Большой палец вверх |
| `party-popper-1` | Party Popper | Хлопушка |
| `tada-1` | Tada | Тада! |
| `confetti-ball-1` | Confetti Ball | Конфетти |

## 🛠 Технические детали

### Зависимости
- `lottie-web` - для отображения Lottie-анимаций
- `@tanstack/react-query` - для кэширования API запросов

### Архитектура
1. **Загрузка метаданных**: Fetch API для получения информации о подарке
2. **Lottie анимация**: lottie-web для рендеринга анимации
3. **Обработка ошибок**: Graceful fallback при проблемах
4. **Производительность**: Автоматическая очистка ресурсов

### Безопасность
- CORS: Fragment API поддерживает cross-origin запросы
- Валидация: Проверка URL и метаданных
- Fallback: Отображение ошибок вместо краша

## 🎨 Стилизация

Компонент автоматически адаптируется под размеры контейнера и поддерживает:
- Responsive дизайн
- Кастомные CSS классы
- Tailwind CSS утилиты

## 🚀 Использование

1. **Базовое использование:**
```tsx
<GiftAnimation slug="cloverpin-111" />
```

2. **С настройками:**
```tsx
<GiftAnimation
  slug="star-1"
  width={200}
  height={200}
  loop={false}
  showSymbol={false}
/>
```

3. **В списке подарков:**
```tsx
{gifts.map(gift => (
  <GiftAnimation
    key={gift.slug}
    slug={gift.slug}
    width={120}
    height={120}
  />
))}
```

## 🔧 Разработка

### Добавление нового подарка
1. Найдите слаг подарка в Telegram
2. Проверьте доступность API: `https://nft.fragment.com/gift/{slug}.json`
3. Добавьте в список популярных подарков

### Отладка
- Проверьте Network tab в DevTools
- Убедитесь в доступности Fragment API
- Проверьте CORS настройки

## 📱 Демо

Посетите `/gifts` для интерактивной демонстрации всех возможностей компонента.

## 🤝 Вклад

При добавлении новых подарков или улучшении компонента:
1. Обновите список популярных подарков
2. Добавьте тесты
3. Обновите документацию

