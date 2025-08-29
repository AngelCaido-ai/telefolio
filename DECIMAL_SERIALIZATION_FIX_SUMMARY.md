# Резюме исправления ошибки сериализации Decimal объектов

## 🐛 Проблема

При указании процента изменения в алертах возникала ошибка:

```
TypeError: Object of type Decimal is not JSON serializable
```

### Причина ошибки:
- В состоянии FSM (Finite State Machine) сохранялись объекты `Decimal`
- Redis storage пытался сериализовать эти объекты в JSON
- `Decimal` объекты не могут быть сериализованы в JSON напрямую

### Место возникновения:
```python
# В app/bot/handlers/alerts.py, строка 253
await state.update_data(threshold=threshold)  # threshold - это Decimal объект
```

## ✅ Решение

### 1. Сохранение строковых значений Decimal
Вместо сохранения `Decimal` объектов, сохраняем их строковые значения:

```python
# Было:
await state.update_data(threshold=threshold)  # Decimal('100.50')

# Стало:
await state.update_data(threshold=str(threshold))  # "100.50"
```

### 2. Восстановление Decimal объектов при использовании
При извлечении данных из состояния преобразуем строки обратно в `Decimal` объекты:

```python
# Получаем строковое значение из состояния
threshold_str = data.get("threshold")  # "100.50"

# Преобразуем в Decimal объект
threshold = Decimal(threshold_str)  # Decimal('100.50')
```

## 🔧 Внесенные изменения

### 1. Обработчик ввода порогового значения
```python
@router.message(StateFilter(CreateAlertStates.waiting_for_threshold))
async def process_threshold(message: Message, state: FSMContext):
    # ...
    threshold = Decimal(text)
    
    # Сохраняем строковое значение Decimal для сериализации в Redis
    await state.update_data(threshold=str(threshold))  # ✅ Исправлено
```

### 2. Обработчик подтверждения создания алерта
```python
@router.callback_query(F.data.startswith("auto_delete_"), StateFilter(CreateAlertStates.waiting_for_auto_delete))
async def process_auto_delete(callback: CallbackQuery, state: FSMContext):
    # ...
    threshold_str = data.get("threshold")
    
    # Преобразуем строки обратно в нужные типы для отображения
    try:
        rule_type = AlertRuleType(rule_type_str)
        currency = Currency(currency_str)
        threshold = Decimal(threshold_str)  # ✅ Добавлено
    except (ValueError, TypeError, InvalidOperation):  # ✅ Добавлен InvalidOperation
        await callback.answer("❌ Ошибка в данных алерта", show_alert=True)
        return
```

### 3. Обработчик создания алерта
```python
@router.callback_query(F.data == "confirm_create_alert", StateFilter(CreateAlertStates.confirmation))
async def confirm_create_alert(callback: CallbackQuery, state: FSMContext):
    # ...
    # Преобразуем строки обратно в нужные типы
    try:
        rule_type = AlertRuleType(data.get("rule_type"))
        currency = Currency(data.get("currency"))
        threshold = Decimal(data.get("threshold"))  # ✅ Добавлено
    except (ValueError, TypeError, InvalidOperation):  # ✅ Добавлен InvalidOperation
        await callback.message.edit_text(
            "❌ Ошибка в данных алерта. Попробуйте создать алерт заново."
        )
        await state.clear()
        return
    
    # Создаем алерт через API
    alert_data = AlertCreateByAsset(
        # ...
        threshold=threshold,  # ✅ Используем переменную вместо data.get()
        # ...
    )
```

### 4. Добавлен импорт InvalidOperation
```python
from decimal import Decimal, InvalidOperation  # ✅ Добавлен InvalidOperation
```

## 📊 Тестирование

### Проведенные тесты
- ✅ Прямая сериализация Decimal (ожидаемая ошибка)
- ✅ Сериализация строковых значений Decimal (успешно)
- ✅ Десериализация и восстановление Decimal объектов
- ✅ Различные значения Decimal (100, 100.50, 0.01, 999.99, 0, 1000000.123456)
- ✅ Обработка ошибок при восстановлении (invalid, "", "abc", "12.34.56")

### Результаты тестирования
```
❌ Тест 1: Прямая сериализация Decimal (ожидается ошибка)
   ✅ Ожидаемая ошибка: Object of type Decimal is not JSON serializable

✅ Тест 2: Сериализация строкового значения Decimal
   ✅ Успешно сериализовано: {"threshold": "100.50", "rule_type": "PRICE_GT", "currency": "STARS"}
   ✅ Успешно десериализовано: {'threshold': '100.50', 'rule_type': 'PRICE_GT', 'currency': 'STARS'}
   ✅ Восстановлен Decimal объект: 100.50

📊 Тест 3: Различные значения Decimal
   ✅ 100: 100 -> 100
   ✅ 100.50: 100.50 -> 100.50
   ✅ 0.01: 0.01 -> 0.01
   ✅ 999.99: 999.99 -> 999.99
   ✅ 0: 0 -> 0
   ✅ 1000000.123456: 1000000.123456 -> 1000000.123456

⚠️ Тест 4: Обработка ошибок при восстановлении
   ✅ invalid: Ожидаемая ошибка InvalidOperation
   ✅ : Ожидаемая ошибка InvalidOperation
   ✅ abc: Ожидаемая ошибка InvalidOperation
   ✅ 12.34.56: Ожидаемая ошибка InvalidOperation
```

## 🎯 Принцип решения

### Проблема сериализации Decimal объектов
- `Decimal` объекты в Python не могут быть сериализованы в JSON
- Redis storage использует JSON для хранения данных состояния FSM
- При попытке сохранить `Decimal` объект возникает `TypeError`

### Решение через строковые значения
1. **Сохранение**: `str(decimal_object)` → строка
2. **Восстановление**: `Decimal(string_value)` → Decimal объект
3. **Обработка ошибок**: try/except с `InvalidOperation` для валидации

### Преимущества решения
- ✅ Совместимость с Redis JSON storage
- ✅ Сохранение точности Decimal значений
- ✅ Обратная совместимость
- ✅ Обработка ошибок валидации

## 🚀 Результат

### До исправления:
```
TypeError: Object of type Decimal is not JSON serializable
```

### После исправления:
- ✅ Ввод пороговых значений работает без ошибок
- ✅ Все типы числовых значений поддерживаются
- ✅ Состояние FSM корректно сохраняется в Redis
- ✅ Данные корректно восстанавливаются при использовании
- ✅ Обработка ошибок валидации

## 📝 Файлы изменены

- `app/bot/handlers/alerts.py` - исправлена сериализация Decimal объектов в состоянии FSM

## 🎉 Статус

Ошибка сериализации Decimal объектов полностью исправлена! Система создания алертов с числовыми значениями работает стабильно. 🚀

## 🔗 Связанные исправления

Это исправление дополняет предыдущее исправление сериализации enum объектов:
- `ENUM_SERIALIZATION_FIX_SUMMARY.md` - исправление сериализации enum объектов
- `DECIMAL_SERIALIZATION_FIX_SUMMARY.md` - исправление сериализации Decimal объектов

Теперь все типы данных в состоянии FSM корректно сериализуются и десериализуются! ✅
