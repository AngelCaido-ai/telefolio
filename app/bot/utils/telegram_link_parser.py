"""
Утилиты для парсинга ссылок на Telegram NFT подарки
"""
import re
import aiohttp
from typing import Optional, Dict, Any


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
                    
                    # Парсим атрибуты из HTML
                    model = None
                    backdrop = None
                    symbol = None
                    image_url = None
                    
                    # Ищем Model в HTML - правильный формат с двоеточием
                    model_patterns = [
                        r'Model:\s*([^\n\r<]+)',  # Model: Black Diamond
                        r'Model\s*:\s*([^\n\r<]+)',  # Model : Black Diamond
                    ]
                    
                    for pattern in model_patterns:
                        model_match = re.search(pattern, html_content, re.IGNORECASE)
                        if model_match:
                            model = model_match.group(1).strip()
                            # Убираем лишние символы и проценты
                            model = re.sub(r'\s*\d+\.\d+%.*$', '', model).strip()
                            # Разделяем camelCase названия
                            model = split_camel_case(model)
                            break
                    
                    # Ищем Backdrop в HTML - правильный формат с двоеточием
                    backdrop_patterns = [
                        r'Backdrop:\s*([^\n\r<]+)',  # Backdrop: Persimmon
                        r'Backdrop\s*:\s*([^\n\r<]+)',  # Backdrop : Persimmon
                    ]
                    
                    for pattern in backdrop_patterns:
                        backdrop_match = re.search(pattern, html_content, re.IGNORECASE)
                        if backdrop_match:
                            backdrop = backdrop_match.group(1).strip()
                            # Убираем лишние символы и проценты
                            backdrop = re.sub(r'\s*\d+\.\d+%.*$', '', backdrop).strip()
                            # Разделяем camelCase названия
                            backdrop = split_camel_case(backdrop)
                            break
                    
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
