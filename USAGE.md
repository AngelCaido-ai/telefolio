# Инструкция по использованию скриптов генерации коллекций

## Быстрый старт

### 1. Генерация всех коллекций
```bash
python generate_all_gift_collections.py
```

### 2. Генерация только Snoop Dogg
```bash
python generate_snoop_dogg_from_api.py
```

### 3. Проверка прогресса
```bash
python check_progress.py
```

## Описание скриптов

### `generate_all_gift_collections.py`
- **Назначение**: Генерирует полные наборы ассетов для всех 91 коллекции подарков
- **Функции**:
  - Автоматически определяет коллекции с фонами и без
  - Создает CSV файлы с комбинациями модель+фон или только модели
  - Сохраняет сырые данные в JSON формате
  - Показывает прогресс и статистику
  - Возможность продолжить с места остановки

### `generate_snoop_dogg_from_api.py`
- **Назначение**: Специализированный скрипт для коллекции Snoop Dogg
- **Особенности**: Использует API вместо локальных файлов

### `check_progress.py`
- **Назначение**: Анализирует уже созданные файлы и показывает статистику
- **Показывает**: Количество коллекций, моделей, фонов, комбинаций

## Структура выходных файлов

### Для каждой коллекции создаются:
- `{Collection_Name}_models.json` - модели с редкостью
- `{Collection_Name}_backdrops.json` - фоны с редкостью (если есть)
- `{Collection_Name}_full_assets.csv` - комбинации модель+фон
- `{Collection_Name}_models_only.csv` - только модели (если нет фонов)

## Формат CSV файлов

### Полные ассеты (модель+фон):
```csv
type,domain,gift_name,gift_model,gift_background,rarity,price,currency,source
GIFT,OFFCHAIN_STARS,Snoop Dogg,Doggfather,Desert Sand,Rare,225,STARS,api
```

### Только модели:
```csv
type,domain,gift_name,gift_model,rarity,price,currency,source
GIFT,OFFCHAIN_STARS,Santa Hat,Jingle Volts,Epic,200,STARS,api
```

## Система цен

- **Базовая цена**: 150 STARS
- **Epic модели** (≤5‰): +50 STARS
- **Rare модели** (≤15‰): +25 STARS
- **Epic фоны** (≤5‰): +50 STARS
- **Rare фоны** (≤15‰): +25 STARS

## Примечания

- Скрипты включают задержки между API запросами
- При ошибках API коллекция пропускается
- Все файлы сохраняются в папке `data/`
- Поддерживается возобновление с места остановки
- Автоматическое определение коллекций с фонами и без

## Требования

- Python 3.6+
- Библиотека `requests`
- Доступ к интернету для API запросов
