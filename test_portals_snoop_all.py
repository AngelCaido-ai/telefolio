#!/usr/bin/env python3
"""
Тест всех активностей Snoop Dogg
"""

import asyncio
import aiohttp
import json
from decimal import Decimal

# Токен из файла
PORTALS_TOKEN = "tma user=%7B%22id%22%3A8455023011%2C%22first_name%22%3A%22%D0%90%D1%80%D1%82%D1%83%D1%80%22%2C%22last_name%22%3A%22%22%2C%22username%22%3A%22angelcaido_ai%22%2C%22language_code%22%3A%22ru%22%2C%22photo_url%22%3A%22https%3A%5C%2F%5C%2Ft.me%5C%2Fi%5C%2Fuserpic%5C%2F320%5C%2F7jESBodbT3dFdsIPLSI4JTtC1pzku7SLl3-T4R-DiNy5Gc6eEk11bp3oARTkeGgS.svg%22%7D&chat_instance=6150744590549382119&chat_type=sender&auth_date=1756391873&signature=jot05Ux19Ys7ZkcZN1a8yqlWi-4PGqT3RQqEyzeIx20nFOLoXdTWTJpKXJBb321z962PdcNd11JbzBPy8QRsDQ&hash=ba611a5cd76d8340ce760df9a5a26e526ac309221b1a48bd387aee776e683064"

# Collection ID для Snoop Dogg (из вашего запроса)
SNOOP_COLLECTION_ID = "5b4448f0-4805-4c4c-8246-972b82f709bc"

async def test_snoop_all_activities():
    """Тест всех активностей Snoop Dogg"""
    print("🚀 Тест всех активностей Snoop Dogg...")
    print(f"🔑 Используем токен: {PORTALS_TOKEN[:50]}...")
    print(f"📦 Collection ID для Snoop Dogg: {SNOOP_COLLECTION_ID}")
    print()
    
    headers = {
        "Authorization": PORTALS_TOKEN,
        "Content-Type": "application/json"
    }
    
    url = "https://portals-market.com/api/market/actions/"
    
    # Получаем все активности для Snoop Dogg (без фильтра по типу)
    print("🔍 Получение всех активностей Snoop Dogg...")
    params = {
        "offset": 0,
        "limit": 50,
        "collection_id": SNOOP_COLLECTION_ID
    }
    
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(url, headers=headers, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    actions = data.get('actions', [])
                    
                    print(f"📊 Найдено активностей: {len(actions)}")
                    print()
                    
                    if actions:
                        # Анализируем типы активностей
                        action_types = {}
                        purchases = []
                        listings = []
                        
                        for action in actions:
                            action_type = action.get('type', 'unknown')
                            if action_type not in action_types:
                                action_types[action_type] = 0
                            action_types[action_type] += 1
                            
                            if action_type == 'purchase':
                                purchases.append(action)
                            elif action_type == 'listing':
                                listings.append(action)
                        
                        print("📊 ТИПЫ АКТИВНОСТЕЙ:")
                        print("=" * 30)
                        for action_type, count in action_types.items():
                            print(f"   {action_type}: {count}")
                        print()
                        
                        # Показываем продажи
                        if purchases:
                            print(f"🎉 НАЙДЕНЫ ПРОДАЖИ SNOOP DOGG! ({len(purchases)} шт.)")
                            print("=" * 60)
                            
                            # Показываем первые 5 продаж
                            for i, purchase in enumerate(purchases[:5], 1):
                                if 'nft' in purchase:
                                    nft = purchase['nft']
                                    
                                    # Извлекаем атрибуты
                                    model = None
                                    backdrop = None
                                    symbol = None
                                    
                                    if 'attributes' in nft:
                                        for attr in nft['attributes']:
                                            if attr.get('type') == 'model':
                                                model = attr.get('value')
                                            elif attr.get('type') == 'backdrop':
                                                backdrop = attr.get('value')
                                            elif attr.get('type') == 'symbol':
                                                symbol = attr.get('value')
                                    
                                    # Получаем цену
                                    price = None
                                    if 'amount' in purchase and purchase['amount']:
                                        try:
                                            price = float(Decimal(str(purchase['amount'])))
                                        except:
                                            pass
                                    
                                    print(f"📊 Продажа {i}:")
                                    print(f"   🎨 Модель: {model}")
                                    print(f"   🖼️ Фон: {backdrop}")
                                    print(f"   🎯 Символ: {symbol}")
                                    print(f"   💰 Цена: {price} STARS" if price else "   💰 Цена: Нет данных")
                                    print(f"   🆔 NFT ID: {nft.get('id')}")
                                    print(f"   📅 Дата: {purchase.get('created_at')}")
                                    print()
                        
                        # Показываем листинги
                        if listings:
                            print(f"🎉 НАЙДЕНЫ ЛИСТИНГИ SNOOP DOGG! ({len(listings)} шт.)")
                            print("=" * 60)
                            
                            # Показываем первые 3 листинга
                            for i, listing in enumerate(listings[:3], 1):
                                if 'nft' in listing:
                                    nft = listing['nft']
                                    
                                    # Извлекаем атрибуты
                                    model = None
                                    backdrop = None
                                    symbol = None
                                    
                                    if 'attributes' in nft:
                                        for attr in nft['attributes']:
                                            if attr.get('type') == 'model':
                                                model = attr.get('value')
                                            elif attr.get('type') == 'backdrop':
                                                backdrop = attr.get('value')
                                            elif attr.get('type') == 'symbol':
                                                symbol = attr.get('value')
                                    
                                    # Получаем цену
                                    price = None
                                    if 'amount' in listing and listing['amount']:
                                        try:
                                            price = float(Decimal(str(listing['amount'])))
                                        except:
                                            pass
                                    
                                    print(f"📊 Листинг {i}:")
                                    print(f"   🎨 Модель: {model}")
                                    print(f"   🖼️ Фон: {backdrop}")
                                    print(f"   🎯 Символ: {symbol}")
                                    print(f"   💰 Цена: {price} STARS" if price else "   💰 Цена: Нет данных")
                                    print(f"   🆔 NFT ID: {nft.get('id')}")
                                    print(f"   📅 Дата: {listing.get('created_at')}")
                                    print()
                        
                        # Статистика по моделям для продаж
                        if purchases:
                            print("📊 СТАТИСТИКА ПО МОДЕЛЯМ (ПРОДАЖИ):")
                            print("=" * 50)
                            
                            model_stats = {}
                            for purchase in purchases:
                                if 'nft' in purchase:
                                    nft = purchase['nft']
                                    model = None
                                    backdrop = None
                                    
                                    if 'attributes' in nft:
                                        for attr in nft['attributes']:
                                            if attr.get('type') == 'model':
                                                model = attr.get('value')
                                            elif attr.get('type') == 'backdrop':
                                                backdrop = attr.get('value')
                                    
                                    if model and backdrop:
                                        model_key = f"{model} ({backdrop})"
                                        if model_key not in model_stats:
                                            model_stats[model_key] = {
                                                'count': 0,
                                                'prices': []
                                            }
                                        
                                        model_stats[model_key]['count'] += 1
                                        
                                        if 'amount' in purchase and purchase['amount']:
                                            try:
                                                price = float(Decimal(str(purchase['amount'])))
                                                model_stats[model_key]['prices'].append(price)
                                            except:
                                                pass
                            
                            # Сортируем по количеству продаж
                            sorted_models = sorted(model_stats.items(), key=lambda x: x[1]['count'], reverse=True)
                            
                            for model_key, stats in sorted_models[:10]:  # Топ-10
                                count = stats['count']
                                prices = stats['prices']
                                
                                print(f"📊 {model_key}:")
                                print(f"   🛒 Количество продаж: {count}")
                                
                                if prices:
                                    min_price = min(prices)
                                    max_price = max(prices)
                                    avg_price = sum(prices) / len(prices)
                                    
                                    print(f"   💰 Минимальная цена: {min_price} STARS")
                                    print(f"   💰 Максимальная цена: {max_price} STARS")
                                    print(f"   💰 Средняя цена: {avg_price:.2f} STARS")
                                else:
                                    print(f"   💰 Цены: Нет данных")
                                print()
                    
                else:
                    error_text = await response.text()
                    print(f"❌ Ошибка: {response.status}")
                    print(f"Ответ: {error_text}")
                    
        except Exception as e:
            print(f"❌ Исключение: {e}")

if __name__ == "__main__":
    asyncio.run(test_snoop_all_activities())
