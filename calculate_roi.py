#!/usr/bin/env python3
"""
Скрипт для расчета ROI коллекций
Анализирует флор цены моделей и рассчитывает ожидаемую доходность
"""

import sys
import os
import json
import httpx
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy.orm import Session
from app.database.base import get_db
from app.database.models import Asset, PriceHistory
from collections import defaultdict
import logging

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_ton_price_from_coingecko() -> float:
    """
    Получает текущий курс TON к USD с CoinGecko
    
    Returns:
        float: Курс TON к USD
    """
    try:
        # CoinGecko API для получения цены TON
        url = "https://api.coingecko.com/api/v3/simple/price?ids=the-open-network&vs_currencies=usd"
        
        with httpx.Client(timeout=10.0) as client:
            response = client.get(url)
            response.raise_for_status()
            
            data = response.json()
            ton_price = data["the-open-network"]["usd"]
            
            logger.info(f"Курс TON к USD с CoinGecko: {ton_price}")
            return ton_price
        
    except Exception as e:
        logger.error(f"Ошибка получения курса TON с CoinGecko: {e}")
        # Fallback к примерному курсу
        fallback_price = 3.0
        logger.info(f"Используем fallback курс TON: {fallback_price}")
        return fallback_price

def load_rarity_data(collection_name: str = "Snoop Dogg") -> dict:
    """
    Загружает данные о редкости моделей из JSON файла
    
    Args:
        collection_name: Название коллекции
        
    Returns:
        dict: {model_name: probability} где probability от 0 до 1
    """
    try:
        # Определяем путь к файлу редкости
        if collection_name == "Snoop Dogg":
            rarity_file = "Snoop Dogg Rarity.json"
        else:
            rarity_file = f"{collection_name} Rarity.json"
        
        if not os.path.exists(rarity_file):
            logger.warning(f"Файл редкости {rarity_file} не найден, используем равные шансы")
            return {}
        
        with open(rarity_file, 'r', encoding='utf-8') as f:
            rarity_data = json.load(f)
        
        # Конвертируем rarityPermille в вероятности (0-1)
        total_permille = sum(item['rarityPermille'] for item in rarity_data)
        probabilities = {}
        
        for item in rarity_data:
            model_name = item['name']
            permille = item['rarityPermille']
            probability = permille / 1000.0  # Конвертируем из промилле в доли
            probabilities[model_name] = probability
            logger.info(f"Модель {model_name}: {permille}‰ = {probability:.3f} ({probability*100:.1f}%)")
        
        logger.info(f"Общая сумма вероятностей: {sum(probabilities.values()):.3f}")
        return probabilities
        
    except Exception as e:
        logger.error(f"Ошибка загрузки данных редкости: {e}")
        return {}

def get_floor_prices_by_model(collection_name: str = "Snoop Dogg") -> dict:
    """
    Получает флор цены для каждой модели в коллекции
    Группирует по моделям и находит минимальную цену среди всех фонов для каждой модели
    
    Args:
        collection_name: Название коллекции
        
    Returns:
        dict: {model_name: floor_price}
    """
    db = next(get_db())
    
    try:
        # Получаем все активы коллекции с ценами
        assets_with_prices = db.query(Asset, PriceHistory).join(
            PriceHistory, Asset.id == PriceHistory.asset_id
        ).filter(
            Asset.gift_name.like(f"{collection_name}%"),
            Asset.is_active == True,
            PriceHistory.price.isnot(None)
        ).all()
        
        logger.info(f"Найдено {len(assets_with_prices)} активов с ценами в коллекции {collection_name}")
        
        # Группируем по моделям и собираем все цены для каждой модели
        model_prices = defaultdict(list)
        
        for asset, price_record in assets_with_prices:
            model = asset.gift_model
            if not model:
                continue
                
            price = float(price_record.price)
            model_prices[model].append(price)
            logger.info(f"Модель {model}: фон {asset.gift_background} - цена {price}")
        
        # Вычисляем флор цену для каждой модели (минимальная цена среди всех фонов)
        floor_prices = {}
        for model, prices in model_prices.items():
            if prices:
                floor_price = min(prices)
                floor_prices[model] = floor_price
                logger.info(f"Флор цена модели '{model}': {floor_price} TON (из {len(prices)} вариантов)")
        
        return floor_prices
        
    finally:
        db.close()

def calculate_roi(collection_name: str = "Snoop Dogg", 
                 opening_cost_stars: int = 225,
                 star_to_usd_rate: float = 0.015) -> dict:
    """
    Рассчитывает ROI для коллекции
    
    Args:
        collection_name: Название коллекции
        opening_cost_stars: Стоимость открытия в звездах
        star_to_usd_rate: Курс звезд к USD (100 звезд = 1.5 USD = 0.015 за звезду)
        
    Returns:
        dict: Результаты расчета ROI
    """
    
    # Получаем флор цены
    floor_prices = get_floor_prices_by_model(collection_name)
    
    if not floor_prices:
        logger.error(f"Не найдены цены для коллекции {collection_name}")
        return {}
    
    # Получаем реальный курс TON к USD с CoinGecko
    ton_to_usd_rate = get_ton_price_from_coingecko()
    
    # Конвертируем стоимость открытия в USD, затем в TON
    opening_cost_usd = opening_cost_stars * star_to_usd_rate
    opening_cost_ton = opening_cost_usd / ton_to_usd_rate
    
    # Загружаем данные о редкости моделей
    rarity_probabilities = load_rarity_data(collection_name)
    
    # Если нет данных о редкости, используем равные шансы
    if not rarity_probabilities:
        models_count = len(floor_prices)
        equal_probability = 1.0 / models_count
        logger.info(f"Используем равные шансы: {equal_probability:.4f} для каждой модели")
    else:
        logger.info("Используем реальные шансы выпадения из файла редкости")
    
    # Рассчитываем ожидаемую стоимость
    expected_value = 0
    total_floor_value = 0
    
    logger.info(f"\n=== Расчет ROI для коллекции {collection_name} ===")
    logger.info(f"Стоимость открытия: {opening_cost_stars} звезд = {opening_cost_usd:.2f} USD = {opening_cost_ton:.4f} TON")
    logger.info(f"Курс TON к USD: {ton_to_usd_rate}")
    logger.info(f"Количество моделей с ценами: {len(floor_prices)}")
    
    logger.info(f"\nФлор цены по моделям:")
    for model, price in sorted(floor_prices.items(), key=lambda x: x[1]):
        # Получаем вероятность выпадения для этой модели
        if rarity_probabilities and model in rarity_probabilities:
            probability = rarity_probabilities[model]
        else:
            # Если нет данных о редкости, используем равные шансы
            probability = 1.0 / len(floor_prices)
        
        contribution = price * probability
        expected_value += contribution
        total_floor_value += price
        logger.info(f"  {model}: {price} TON (шанс: {probability*100:.1f}%, вклад: {contribution:.4f})")
    
    # Рассчитываем ROI
    profit = expected_value - opening_cost_ton
    roi_percentage = (profit / opening_cost_ton) * 100 if opening_cost_ton > 0 else 0
    
    # Дополнительная статистика
    models_count = len(floor_prices)
    avg_floor_price = total_floor_value / models_count if models_count > 0 else 0
    min_floor_price = min(floor_prices.values()) if floor_prices else 0
    max_floor_price = max(floor_prices.values()) if floor_prices else 0
    
    result = {
        "collection_name": collection_name,
        "opening_cost_stars": opening_cost_stars,
        "opening_cost_usd": opening_cost_usd,
        "opening_cost_ton": opening_cost_ton,
        "ton_to_usd_rate": ton_to_usd_rate,
        "models_count": models_count,
        "expected_value_ton": expected_value,
        "profit_ton": profit,
        "roi_percentage": roi_percentage,
        "avg_floor_price": avg_floor_price,
        "min_floor_price": min_floor_price,
        "max_floor_price": max_floor_price,
        "floor_prices": floor_prices
    }
    
    logger.info(f"\n=== Результаты ===")
    logger.info(f"Ожидаемая стоимость: {expected_value:.4f} TON")
    logger.info(f"Прибыль: {profit:.4f} TON")
    logger.info(f"ROI: {roi_percentage:.2f}%")
    logger.info(f"Средняя флор цена: {avg_floor_price:.4f} TON")
    logger.info(f"Минимальная флор цена: {min_floor_price:.4f} TON")
    logger.info(f"Максимальная флор цена: {max_floor_price:.4f} TON")
    
    return result

def main():
    """Основная функция"""
    try:
        # Рассчитываем ROI для Snoop Dogg
        # Курс: 100 звезд = 1.5 USD = 0.015 за звезду
        result = calculate_roi("Snoop Dogg", opening_cost_stars=225, star_to_usd_rate=0.015)
        
        if result:
            print(f"\n🎯 ROI коллекции {result['collection_name']}: {result['roi_percentage']:.2f}%")
            if result['roi_percentage'] > 0:
                print(f"✅ Коллекция прибыльная! Ожидаемая прибыль: {result['profit_ton']:.4f} TON")
            else:
                print(f"❌ Коллекция убыточная. Ожидаемый убыток: {abs(result['profit_ton']):.4f} TON")
        else:
            print("❌ Не удалось рассчитать ROI")
            
    except Exception as e:
        logger.error(f"Ошибка при расчете ROI: {str(e)}", exc_info=True)

if __name__ == "__main__":
    main()
