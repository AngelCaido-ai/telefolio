"""
Процессор для обработки и нормализации данных подарков
"""
import re
import logging
from typing import List, Dict, Set, Optional
from datetime import datetime

from models import RawGift, UniqueGift, GiftCollection

logger = logging.getLogger(__name__)


class GiftProcessor:
    """
    Процессор для обработки подарков:
    - Дедупликация по model_id
    - Нормализация названий
    - Фильтрация по коллекциям
    - Сортировка по приоритету
    """
    
    def __init__(self):
        # Кэш нормализованных названий коллекций
        self._collection_cache: Dict[str, str] = {}
        
    def deduplicate_gifts(self, gifts: List[RawGift]) -> List[RawGift]:
        """
        Дедупликация подарков по ключу уникальности
        
        Args:
            gifts: Список сырых подарков
            
        Returns:
            Список уникальных подарков
        """
        unique_map: Dict[str, RawGift] = {}
        
        for gift in gifts:
            key = self._build_uniqueness_key(gift)
            
            if key in unique_map:
                # Выбираем лучший экземпляр
                if self._is_better_gift(gift, unique_map[key]):
                    unique_map[key] = gift
            else:
                unique_map[key] = gift
        
        return list(unique_map.values())
    
    def filter_by_collection(self, gifts: List[RawGift], collection_filter: Optional[str]) -> List[RawGift]:
        """
        Фильтрация подарков по коллекции
        
        Args:
            gifts: Список подарков
            collection_filter: Фильтр по коллекции (name или slug)
            
        Returns:
            Отфильтрованный список подарков
        """
        if not collection_filter:
            return gifts
        
        normalized_filter = self._normalize_collection_name(collection_filter)
        filtered = []
        
        for gift in gifts:
            if self._matches_collection(gift, normalized_filter):
                filtered.append(gift)
        
        return filtered
    
    def sort_gifts(self, gifts: List[RawGift]) -> List[RawGift]:
        """
        Сортировка подарков по приоритету:
        1. Закрепленные (pinned)
        2. Апгрейженные (upgraded)
        3. По названию (алфавитный порядок)
        
        Args:
            gifts: Список подарков для сортировки
            
        Returns:
            Отсортированный список подарков
        """
        return sorted(gifts, key=lambda g: (
            not g.pinned,  # pinned в начале (False < True)
            not g.is_upgraded,  # upgraded после pinned
            self._get_sort_name(g).lower()  # алфавитный порядок
        ))
    
    def normalize_gift_data(self, gift: RawGift) -> RawGift:
        """
        Нормализация данных подарка
        
        Args:
            gift: Сырой подарок
            
        Returns:
            Нормализованный подарок
        """
        # Создаем копию для изменений
        normalized = gift.model_copy()
        
        # Нормализуем названия
        if normalized.gift_name:
            normalized.gift_name = self._normalize_gift_name(normalized.gift_name)
        
        if normalized.model:
            normalized.model = self._normalize_text(normalized.model)
        
        if normalized.backdrop:
            normalized.backdrop = self._normalize_text(normalized.backdrop)
        
        # Нормализуем коллекцию
        if normalized.collection_name:
            normalized.collection_name = self._normalize_collection_name(normalized.collection_name)
        
        if normalized.collection_slug and not normalized.collection_name:
            # Генерируем имя коллекции из slug
            normalized.collection_name = self._slug_to_name(normalized.collection_slug)
        
        if normalized.collection_name and not normalized.collection_slug:
            # Генерируем slug из имени коллекции
            normalized.collection_slug = self._name_to_slug(normalized.collection_name)
        
        return normalized
    
    def _build_uniqueness_key(self, gift: RawGift) -> str:
        """Построение ключа уникальности для подарка"""
        if gift.is_upgraded and gift.model_id:
            return f"model:{gift.model_id}"
        
        # Для обычных подарков используем комбинацию полей
        parts = []
        
        if gift.gift_name:
            parts.append(self._normalize_text(gift.gift_name))
        
        if gift.model:
            parts.append(self._normalize_text(gift.model))
        
        if gift.backdrop:
            parts.append(self._normalize_text(gift.backdrop))
        
        if not parts:
            # Fallback на ID если нет других данных
            return f"id:{gift.id}"
        
        return f"base:{'_'.join(parts)}"
    
    def _is_better_gift(self, new_gift: RawGift, existing_gift: RawGift) -> bool:
        """
        Определение лучшего подарка при дедупликации
        Приоритет: pinned → upgraded → свежее received_at → больше метаданных
        """
        # Приоритет закрепленным
        if new_gift.pinned != existing_gift.pinned:
            return new_gift.pinned
        
        # Приоритет апгрейженным
        if new_gift.is_upgraded != existing_gift.is_upgraded:
            return new_gift.is_upgraded
        
        # Приоритет более свежим
        if new_gift.received_at and existing_gift.received_at:
            return new_gift.received_at > existing_gift.received_at
        elif new_gift.received_at:
            return True
        elif existing_gift.received_at:
            return False
        
        # Приоритет подаркам с большим количеством метаданных
        new_metadata_score = self._calculate_metadata_score(new_gift)
        existing_metadata_score = self._calculate_metadata_score(existing_gift)
        
        return new_metadata_score > existing_metadata_score
    
    def _calculate_metadata_score(self, gift: RawGift) -> int:
        """Подсчет количества заполненных полей метаданных"""
        score = 0
        
        if gift.model_id:
            score += 2
        if gift.collection_name:
            score += 2
        if gift.collection_slug:
            score += 1
        if gift.price:
            score += 1
        if gift.currency:
            score += 1
        if gift.metadata:
            score += len(gift.metadata)
        
        return score
    
    def _matches_collection(self, gift: RawGift, normalized_filter: str) -> bool:
        """Проверка соответствия подарка фильтру коллекции"""
        # Проверяем по имени коллекции
        if gift.collection_name:
            normalized_name = self._normalize_collection_name(gift.collection_name)
            if self._text_contains(normalized_name, normalized_filter):
                return True
        
        # Проверяем по slug коллекции
        if gift.collection_slug:
            normalized_slug = self._normalize_text(gift.collection_slug)
            if self._text_contains(normalized_slug, normalized_filter):
                return True
        
        # Проверяем по названию подарка (fallback)
        if gift.gift_name:
            normalized_gift_name = self._normalize_text(gift.gift_name)
            if self._text_contains(normalized_gift_name, normalized_filter):
                return True
        
        return False
    
    def _normalize_collection_name(self, name: str) -> str:
        """Нормализация названия коллекции с кэшированием"""
        if name in self._collection_cache:
            return self._collection_cache[name]
        
        normalized = self._normalize_text(name)
        self._collection_cache[name] = normalized
        return normalized
    
    def _normalize_gift_name(self, name: str) -> str:
        """Специальная нормализация для названий подарков"""
        # Основная нормализация
        normalized = self._normalize_text(name)
        
        # Удаляем общие префиксы/суффиксы
        normalized = re.sub(r'^(gift|present|item)[\s_-]*', '', normalized, flags=re.IGNORECASE)
        normalized = re.sub(r'[\s_-]*(gift|present|item)$', '', normalized, flags=re.IGNORECASE)
        
        return normalized.strip()
    
    def _normalize_text(self, text: str) -> str:
        """Базовая нормализация текста"""
        if not text:
            return ""
        
        # Приводим к нижнему регистру
        normalized = text.lower()
        
        # Убираем лишние пробелы
        normalized = re.sub(r'\s+', ' ', normalized).strip()
        
        # Убираем специальные символы (оставляем буквы, цифры, пробелы и дефисы)
        normalized = re.sub(r'[^\w\s-]', '', normalized)
        
        # Схлопываем множественные дефисы и пробелы
        normalized = re.sub(r'[-\s]+', ' ', normalized)
        
        return normalized.strip()
    
    def _text_contains(self, text: str, search: str) -> bool:
        """Проверка вхождения с нормализацией"""
        return search in text or any(
            word in text for word in search.split() if len(word) > 2
        )
    
    def _get_sort_name(self, gift: RawGift) -> str:
        """Получение названия для сортировки"""
        if gift.gift_name:
            return gift.gift_name
        elif gift.collection_name:
            return gift.collection_name
        else:
            return gift.id or ""
    
    def _slug_to_name(self, slug: str) -> str:
        """Преобразование slug в читаемое название"""
        # Заменяем разделители на пробелы и делаем заглавными первые буквы
        name = re.sub(r'[-_]', ' ', slug)
        return ' '.join(word.capitalize() for word in name.split())
    
    def _name_to_slug(self, name: str) -> str:
        """Преобразование названия в slug"""
        slug = self._normalize_text(name)
        slug = re.sub(r'\s+', '-', slug)
        return slug.lower()
    
    def get_stats(self) -> Dict[str, int]:
        """Получение статистики процессора"""
        return {
            "collection_cache_size": len(self._collection_cache)
        }
    
    def clear_cache(self):
        """Очистка кэшей процессора"""
        self._collection_cache.clear()
