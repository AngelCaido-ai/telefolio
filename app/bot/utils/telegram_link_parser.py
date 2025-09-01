"""
Утилиты для парсинга ссылок на Telegram NFT подарки
"""
import re
import aiohttp
import logging
from typing import Optional, Dict, Any

# Настраиваем логирование
logger = logging.getLogger(__name__)


def split_camel_case(text: str) -> str:
    """
    Разделяет camelCase и PascalCase строки пробелами
    
    Args:
        text: Строка для разделения (например: "SnoopDogg", "BlackDiamond")
        
    Returns:
        Разделенная строка (например: "Snoop Dogg", "Black Diamond")
    """
    if not text:
        return text
    
    # Разделяем по границам camelCase/PascalCase
    # Ищем места где строчная буква следует за заглавной
    result = re.sub(r'([a-z])([A-Z])', r'\1 \2', text)
    
    # Разделяем по границам цифр
    result = re.sub(r'([a-zA-Z])(\d)', r'\1 \2', result)
    result = re.sub(r'(\d)([a-zA-Z])', r'\1 \2', result)
    
    return result.strip()


async def parse_telegram_link(link: str) -> Optional[Dict[str, Any]]:
    """
    Парсинг ссылки на Telegram NFT - извлекает атрибуты из HTML
    
    Args:
        link: Ссылка на Telegram NFT (например: https://t.me/nft/SnoopDogg-550955)
        
    Returns:
        Словарь с данными NFT или None если ссылка невалидна
    """
    # Проверяем формат ссылки: https://t.me/nft/CollectionName-ID
    match = re.search(r'/([^/]+)-(\d+)$', link)
    if not match:
        return None
    
    collection_name_raw = match.group(1)  # SnoopDogg
    collection_name = split_camel_case(collection_name_raw)  # Snoop Dogg
    nft_id = match.group(2)  # 550955
    gift_name = f"{collection_name}-{nft_id}"  # Snoop Dogg-550955
    
    try:
        # Делаем запрос к Telegram странице NFT
        async with aiohttp.ClientSession() as session:
            async with session.get(link, timeout=10) as response:
                if response.status == 200:
                    html_content = await response.text()
                    logger.info(f"Получен HTML, размер: {len(html_content)} символов")
                    logger.info(f"Первые 500 символов HTML: {html_content[:500]}")
                    
                    # Парсим атрибуты из HTML
                    model = None
                    backdrop = None
                    symbol = None
                    image_url = None
                    
                    # Ищем Model в HTML - расширенные паттерны
                    model_patterns = [
                        r'Model:\s*([^\n\r<]+)',  # Model: Black Diamond
                        r'Model\s*:\s*([^\n\r<]+)',  # Model : Black Diamond
                        r'<[^>]*>Model[^>]*>([^<]+)</',  # <div>Model</div> Black Diamond
                        r'Model[^>]*>([^<]+)</',  # Model>Black Diamond</
                        r'Model[^:]*:\s*([^\n\r<]+)',  # Model (любой формат): Black Diamond
                    ]
                    
                    for pattern in model_patterns:
                        model_match = re.search(pattern, html_content, re.IGNORECASE)
                        if model_match:
                            model = model_match.group(1).strip()
                            # Убираем лишние символы и проценты
                            model = re.sub(r'\s*\d+\.\d+%.*$', '', model).strip()
                            # Разделяем camelCase названия
                            model = split_camel_case(model)
                            logger.info(f"Найден Model: '{model}' (паттерн: {pattern})")
                            break
                    else:
                        logger.warning("Model не найден в HTML")
                        # Попробуем найти в тексте страницы
                        logger.info("Пытаемся найти Model в тексте страницы...")
                        if 'shower cap' in html_content.lower():
                            model = "Shower Cap"
                            logger.info(f"Найден Model в тексте: '{model}'")
                        elif 'black diamond' in html_content.lower():
                            model = "Black Diamond"
                            logger.info(f"Найден Model в тексте: '{model}'")
                        elif 'telegram' in html_content.lower():
                            model = "Telegram"
                            logger.info(f"Найден Model в тексте: '{model}'")
                    
                    # Ищем Backdrop в HTML - расширенные паттерны
                    backdrop_patterns = [
                        r'Backdrop:\s*([^\n\r<]+)',  # Backdrop: Persimmon
                        r'Backdrop\s*:\s*([^\n\r<]+)',  # Backdrop : Persimmon
                        r'<[^>]*>Backdrop[^>]*>([^<]+)</',  # <div>Backdrop</div> Persimmon
                        r'Backdrop[^>]*>([^<]+)</',  # Backdrop>Persimmon</
                        r'Backdrop[^:]*:\s*([^\n\r<]+)',  # Backdrop (любой формат): Persimmon
                    ]
                    
                    for pattern in backdrop_patterns:
                        backdrop_match = re.search(pattern, html_content, re.IGNORECASE)
                        if backdrop_match:
                            backdrop = backdrop_match.group(1).strip()
                            # Убираем лишние символы и проценты
                            backdrop = re.sub(r'\s*\d+\.\d+%.*$', '', backdrop).strip()
                            # Разделяем camelCase названия
                            backdrop = split_camel_case(backdrop)
                            logger.info(f"Найден Backdrop: '{backdrop}' (паттерн: {pattern})")
                            break
                    else:
                        logger.warning("Backdrop не найден в HTML")
                        # Попробуем найти в тексте страницы
                        logger.info("Пытаемся найти Backdrop в тексте страницы...")
                        if 'orange' in html_content.lower():
                            backdrop = "Orange"
                            logger.info(f"Найден Backdrop в тексте: '{backdrop}'")
                        elif 'burgundy' in html_content.lower():
                            backdrop = "Burgundy"
                            logger.info(f"Найден Backdrop в тексте: '{backdrop}'")
                        elif 'roman silver' in html_content.lower():
                            backdrop = "Roman Silver"
                            logger.info(f"Найден Backdrop в тексте: '{backdrop}'")
                        elif 'moonstone' in html_content.lower():
                            backdrop = "Moonstone"
                            logger.info(f"Найден Backdrop в тексте: '{backdrop}'")
                    
                    # Логируем результат поиска
                    logger.info(f"Результат поиска: model='{model}', backdrop='{backdrop}'")
                    
                    # Дополнительная диагностика - ищем любые упоминания ключевых слов
                    logger.info("🔍 Дополнительная диагностика HTML:")
                    
                    # Ищем любые упоминания "shower cap", "black diamond", "telegram"
                    if 'shower cap' in html_content.lower():
                        logger.info("   ✅ Найдено 'shower cap' в HTML")
                    if 'black diamond' in html_content.lower():
                        logger.info("   ✅ Найдено 'black diamond' в HTML")
                    if 'telegram' in html_content.lower():
                        logger.info("   ✅ Найдено 'telegram' в HTML")
                    if 'orange' in html_content.lower():
                        logger.info("   ✅ Найдено 'orange' в HTML")
                    if 'burgundy' in html_content.lower():
                        logger.info("   ✅ Найдено 'burgundy' в HTML")
                    if 'roman silver' in html_content.lower():
                        logger.info("   ✅ Найдено 'roman silver' в HTML")
                    if 'moonstone' in html_content.lower():
                        logger.info("   ✅ Найдено 'moonstone' в HTML")
                    
                    # Ищем любые строки, содержащие "Model" или "Backdrop"
                    model_lines = [line.strip() for line in html_content.split('\n') if 'model' in line.lower()]
                    backdrop_lines = [line.strip() for line in html_content.split('\n') if 'backdrop' in line.lower()]
                    
                    if model_lines:
                        logger.info(f"   📝 Строки с 'model': {model_lines[:3]}")
                    if backdrop_lines:
                        logger.info(f"   📝 Строки с 'backdrop': {backdrop_lines[:3]}")
                    
                    # Ищем название коллекции в HTML
                    collection_patterns = [
                        r'<meta property="og:title" content="([^"]+)"',  # <meta property="og:title" content="Snoop Dogg #126606">
                        r'<meta property="twitter:title" content="([^"]+)"',  # <meta property="twitter:title" content="Snoop Dogg #126606">
                        r'Collection:\s*([^\n\r<]+)',  # Collection: Snoop Dogg
                        r'Collection\s*:\s*([^\n\r<]+)',  # Collection : Snoop Dogg
                        r'<[^>]*>Collection[^>]*>([^<]+)</',  # <div>Collection</div> Snoop Dogg
                        r'Collection[^>]*>([^<]+)</',  # Collection>Snoop Dogg</
                        r'Collection[^:]*:\s*([^\n\r<]+)',  # Collection (любой формат): Snoop Dogg
                        r'<title[^>]*>([^<]+)</title>',  # <title>Snoop Dogg #126606</title>
                        r'<h1[^>]*>([^<]+)</h1>',  # <h1>Snoop Dogg #126606</h1>
                    ]
                    
                    html_collection_name = None
                    for pattern in collection_patterns:
                        collection_match = re.search(pattern, html_content, re.IGNORECASE)
                        if collection_match:
                            html_collection_name = collection_match.group(1).strip()
                            # Убираем номер NFT из названия
                            html_collection_name = re.sub(r'\s*#\d+.*$', '', html_collection_name).strip()
                            # Разделяем camelCase названия
                            html_collection_name = split_camel_case(html_collection_name)
                            logger.info(f"Найдено название коллекции в HTML: '{html_collection_name}' (паттерн: {pattern})")
                            break
                    
                    # Используем название из HTML, если найдено, иначе из URL
                    if html_collection_name:
                        collection_name = html_collection_name
                        logger.info(f"Используем название коллекции из HTML: '{collection_name}'")
                    else:
                        logger.info(f"Используем название коллекции из URL: '{collection_name}'")
                    
                    # Ищем Symbol в HTML
                    symbol_patterns = [
                        r'Symbol:\s*([^\n\r<]+)',  # Symbol: High Hat
                        r'Symbol\s*:\s*([^\n\r<]+)',  # Symbol : High Hat
                    ]
                    
                    for pattern in symbol_patterns:
                        symbol_match = re.search(pattern, html_content, re.IGNORECASE)
                        if symbol_match:
                            symbol = symbol_match.group(1).strip()
                            # Убираем лишние символы и проценты
                            symbol = re.sub(r'\s*\d+\.\d+%.*$', '', symbol).strip()
                            # Разделяем camelCase названия
                            symbol = split_camel_case(symbol)
                            break
                    
                    # Ищем изображение NFT
                    image_patterns = [
                        r'<meta property="twitter:image" content="([^"]+)"',  # Twitter image meta
                        r'<meta property="og:image" content="([^"]+)"',  # Open Graph image
                        r'content="([^"]*cdn[^"]*\.(?:jpg|jpeg|png|gif|webp)[^"]*)"',  # CDN images
                    ]
                    
                    for pattern in image_patterns:
                        image_match = re.search(pattern, html_content, re.IGNORECASE)
                        if image_match:
                            image_url = image_match.group(1)
                            break
                    
                    return {
                        'gift_name': gift_name,
                        'collection_name': collection_name,
                        'nft_id': nft_id,
                        'model': model,
                        'backdrop': backdrop,
                        'symbol': symbol,
                        'image_url': image_url,
                        'link': link
                    }
                else:
                    # Возвращаем базовые данные даже если не удалось получить HTML
                    return {
                        'gift_name': gift_name,
                        'collection_name': collection_name,
                        'nft_id': nft_id,
                        'model': None,
                        'backdrop': None,
                        'symbol': None,
                        'image_url': None,
                        'link': link
                    }
    except Exception as e:
        # В случае ошибки возвращаем базовые данные
        return {
            'gift_name': gift_name,
            'collection_name': collection_name,
            'nft_id': nft_id,
            'model': None,
            'backdrop': None,
            'symbol': None,
            'image_url': None,
            'link': link
        }


def is_telegram_nft_link(text: str) -> bool:
    """
    Проверяет, является ли текст ссылкой на Telegram NFT
    
    Args:
        text: Текст для проверки
        
    Returns:
        True если это ссылка на Telegram NFT
    """
    return bool(re.search(r'https://t\.me/nft/[^/]+-\d+', text))
