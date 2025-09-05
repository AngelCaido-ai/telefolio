"""
Парсер сообщений о продаже NFT подарков
Улучшенная версия с четкими регулярными выражениями для каждого типа сообщения
"""

import re
from decimal import Decimal
from typing import Optional, Dict, Any


class SaleMessageParser:
    """
    Парсер сообщений о продаже NFT подарков из различных маркетов
    
    Улучшенная версия с четкими регулярными выражениями для каждого типа сообщения.
    Извлекает название подарка напрямую из текста сообщения.
    """
    
    # Регулярные выражения для определения типа сообщения
    TONNEL_PATTERNS = {
        'is_sale': re.compile(r'🎉\s*Gift\s+Sold!?\s*🎉', re.IGNORECASE),
        'gift_info': re.compile(r'Your\s+gift\s+has\s+been\s+sold\s+in\s+premarket:\s*([^#]+)#(\d+)', re.IGNORECASE),
        'price': re.compile(r'for\s+([\d.]+)\s+TON', re.IGNORECASE),
        'link': re.compile(r'https://t\.me/nft/([^\s)]+)', re.IGNORECASE)
    }
    
    PORTALS_PATTERNS = {
        'is_sale_format1': re.compile(r'🛒\s*Your\s+premarket\s+gift\s+has\s+been\s+purchased!', re.IGNORECASE),
        'is_sale_format2': re.compile(r'💰\s*([^#]+)#(\d+).*has\s+been\s+sold', re.IGNORECASE),
        'is_sale_format3': re.compile(r'✅\s*Premarket\s+transfer\s+completed\s+successfully!', re.IGNORECASE),
        'gift_info_format1': re.compile(r'🎁\s*Gift:\s*([^#]+)#(\d+)', re.IGNORECASE),
        'gift_info_format2': re.compile(r'💰\s*([^#]+)#(\d+)', re.IGNORECASE),
        'gift_info_format3': re.compile(r'🎁\s*Gift:\s*([^#]+)#(\d+)', re.IGNORECASE),
        'price_format1': re.compile(r'💰\s*Price:\s*([\d.]+)\s+TON', re.IGNORECASE),
        'price_format2': re.compile(r'You\s+received:\s*([\d.]+)\s+TON', re.IGNORECASE),
        'price_format3': re.compile(r'💰\s*You\s+received:\s*([\d.]+)\s+TON', re.IGNORECASE),
        'link': re.compile(r'https://t\.me/nft/([^\s)]+)', re.IGNORECASE)
    }
    
    MRKT_PATTERNS = {
        'is_sale': re.compile(r'💸\s*Ваш\s+([^#]+)#(\d+).*продан\s+за', re.IGNORECASE),
        'gift_info': re.compile(r'💸\s*Ваш\s+([^#]+)#(\d+)', re.IGNORECASE),
        'price': re.compile(r'продан\s+за\s+([\d.]+)\s+TON', re.IGNORECASE),
        'link': re.compile(r'https?://t\.me/nft/([^\s)]+)', re.IGNORECASE)
    }

    @staticmethod
    async def _build_sale_result(
        market: str,
        price: Decimal,
        gift_name: str,
        gift_number: str,
        message_text: str,
        link_pattern: "re.Pattern[str]"
    ) -> Dict[str, Any]:
        """
        Унифицированная сборка результата продажи:
        - Ищет ссылку по переданному паттерну (или генерирует, если не найдена)
        - Пытается получить полные данные NFT из ссылки
        - Возвращает словарь данных продажи (с фолбэком на Unknown model/backdrop)
        """
        import logging
        logger = logging.getLogger(__name__)

        link_match = link_pattern.search(message_text) if link_pattern else None
        telegram_link = link_match.group(0) if link_match else SaleMessageParser._generate_telegram_link(gift_name, gift_number)
        if link_match:
            logger.info(f"Найдена ссылка: {telegram_link}")
        else:
            logger.info(f"Сгенерирована ссылка: {telegram_link}")

        try:
            nft_data = await SaleMessageParser._extract_nft_data_from_link(telegram_link)
            logger.info(f"Получены данные NFT: {nft_data}")
            return {
                'market': market,
                'price': price,
                'currency': 'TON',
                'telegram_link': telegram_link,
                **nft_data
            }
        except Exception as e:
            logger.error(f"Не удалось получить данные из ссылки {market.upper()}: {e}")
            return {
                'market': market,
                'price': price,
                'currency': 'TON',
                'telegram_link': telegram_link,
                'gift_name': gift_name,
                'gift_model': 'Unknown',
                'gift_backdrop': 'Unknown',
                'gift_number': gift_number
            }

    @staticmethod
    def _extract_gift_and_price(
        message_text: str,
        gift_pattern: "re.Pattern[str]",
        price_pattern: "re.Pattern[str]"
    ) -> Optional[Dict[str, Any]]:
        """
        Унифицированное извлечение (gift_name, gift_number, price) по заданным паттернам.
        Возвращает None, если не удалось извлечь одно из значений.
        """
        import logging
        logger = logging.getLogger(__name__)

        gift_match = gift_pattern.search(message_text) if gift_pattern else None
        if not gift_match:
            logger.error("Не удалось извлечь информацию о подарке по переданному паттерну")
            return None
        gift_name = gift_match.group(1).strip()
        gift_number = gift_match.group(2)

        price_match = price_pattern.search(message_text) if price_pattern else None
        if not price_match:
            logger.error("Не удалось извлечь цену по переданному паттерну")
            return None

        price = Decimal(price_match.group(1))

        return {
            'gift_name': gift_name,
            'gift_number': gift_number,
            'price': price
        }
    
    @staticmethod
    async def parse_sale_message(message_text: str) -> Optional[Dict[str, Any]]:
        """
        Основной метод для парсинга сообщений о продаже
        
        Пробует различные парсеры по порядку:
        1. parse_tonnel_message
        2. parse_portals_message  
        3. parse_mrkt_message
        
        ВАЖНО: Возвращает данные ТОЛЬКО если удалось получить их из ссылки на NFT!
        """
        try:
            import logging
            logger = logging.getLogger(__name__)
            logger.info(f"Парсим сообщение о продаже: {message_text[:200]}...")
            
            # Пробуем различные парсеры
            parsers = [
                ('parse_tonnel_message', SaleMessageParser.parse_tonnel_message),
                ('parse_portals_message', SaleMessageParser.parse_portals_message),
                ('parse_mrkt_message', SaleMessageParser.parse_mrkt_message),
            ]
            
            for parser_name, parser_func in parsers:
                logger.info(f"Пробуем парсер: {parser_name}")
                try:
                    result = await parser_func(message_text)
                    if result:
                        logger.info(f"Успешно распарсено парсером {parser_name}: {result}")
                        return result
                    else:
                        logger.info(f"Парсер {parser_name} не смог распарсить сообщение")
                except Exception as e:
                    logger.error(f"Ошибка в парсере {parser_name}: {e}")
                    # Если парсер упал с ошибкой, продолжаем со следующим
                    continue
            
            logger.info("Ни один парсер не смог распарсить сообщение")
            return None
            
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Ошибка при парсинге сообщения о продаже: {e}")
            return None
    
    @staticmethod
    async def parse_tonnel_message(message_text: str) -> Optional[Dict[str, Any]]:
        """
        Парсит сообщение о продаже из TONNEL
        
        Формат: "🎉 Gift Sold! 🎉 Your gift has been sold in premarket: Input Key #2002 (https://t.me/nft/InputKey-2002) for 6 TON"
        """
        try:
            import logging
            logger = logging.getLogger(__name__)
            logger.info(f"Парсим TONNEL сообщение: {message_text[:200]}...")
            
            # Проверяем, что это сообщение TONNEL
            if not SaleMessageParser.TONNEL_PATTERNS['is_sale'].search(message_text):
                return None
            
            # Унифицированное извлечение
            extracted = SaleMessageParser._extract_gift_and_price(
                message_text,
                SaleMessageParser.TONNEL_PATTERNS['gift_info'],
                SaleMessageParser.TONNEL_PATTERNS['price']
            )
            if not extracted:
                return None
            gift_name = extracted['gift_name']
            gift_number = extracted['gift_number']
            price = extracted['price']
            logger.info(f"Извлечено: gift='{gift_name}#{gift_number}', price={price} TON")
            
            return await SaleMessageParser._build_sale_result(
                market='tonnel',
                price=price,
                gift_name=gift_name,
                gift_number=gift_number,
                message_text=message_text,
                link_pattern=SaleMessageParser.TONNEL_PATTERNS['link']
            )
                
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Ошибка при парсинге TONNEL сообщения: {e}")
            return None
    
    @staticmethod
    async def parse_portals_message(message_text: str) -> Optional[Dict[str, Any]]:
        """
        Парсит сообщение о продаже из Portals
        
        Поддерживаемые форматы:
        1. "🛒 Your premarket gift has been purchased!\n\n🎁 Gift: Input Key #3328 (https://t.me/nft/inputkey-3328)\n💰 Price: 10 TON"
        2. "💰 Snoop Dogg #126606 (https://t.me/nft/snoopdogg-126606) has been sold\nYou received: 1.444 TON"
        """
        try:
            import logging
            logger = logging.getLogger(__name__)
            logger.info(f"Парсим Portals сообщение: {message_text[:200]}...")
            
            # Проверяем первый формат
            if SaleMessageParser.PORTALS_PATTERNS['is_sale_format1'].search(message_text):
                logger.info("Найден первый формат Portals")
                
                extracted = SaleMessageParser._extract_gift_and_price(
                    message_text,
                    SaleMessageParser.PORTALS_PATTERNS['gift_info_format1'],
                    SaleMessageParser.PORTALS_PATTERNS['price_format1']
                )
                if not extracted:
                    return None
                gift_name = extracted['gift_name']
                gift_number = extracted['gift_number']
                price = extracted['price']
                logger.info(f"Извлечено: gift='{gift_name}#{gift_number}', price={price} TON")
                
                return await SaleMessageParser._build_sale_result(
                    market='portals',
                    price=price,
                    gift_name=gift_name,
                    gift_number=gift_number,
                    message_text=message_text,
                    link_pattern=SaleMessageParser.PORTALS_PATTERNS['link']
                )
            
            # Проверяем второй формат
            elif SaleMessageParser.PORTALS_PATTERNS['is_sale_format2'].search(message_text):
                logger.info("Найден второй формат Portals")
                
                extracted = SaleMessageParser._extract_gift_and_price(
                    message_text,
                    SaleMessageParser.PORTALS_PATTERNS['gift_info_format2'],
                    SaleMessageParser.PORTALS_PATTERNS['price_format2']
                )
                if not extracted:
                    return None
                gift_name = extracted['gift_name']
                gift_number = extracted['gift_number']
                price = extracted['price']
                logger.info(f"Извлечено: gift='{gift_name}#{gift_number}', price={price} TON")
                
                return await SaleMessageParser._build_sale_result(
                    market='portals',
                    price=price,
                    gift_name=gift_name,
                    gift_number=gift_number,
                    message_text=message_text,
                    link_pattern=SaleMessageParser.PORTALS_PATTERNS['link']
                )
            
            # Проверяем третий формат (Premarket transfer completed successfully)
            elif SaleMessageParser.PORTALS_PATTERNS['is_sale_format3'].search(message_text):
                logger.info("Найден третий формат Portals (transfer completed)")
                
                extracted = SaleMessageParser._extract_gift_and_price(
                    message_text,
                    SaleMessageParser.PORTALS_PATTERNS['gift_info_format3'],
                    SaleMessageParser.PORTALS_PATTERNS['price_format3']
                )
                if not extracted:
                    return None
                gift_name = extracted['gift_name']
                gift_number = extracted['gift_number']
                price = extracted['price']
                logger.info(f"Извлечено: gift='{gift_name}#{gift_number}', price={price} TON")
                
                return await SaleMessageParser._build_sale_result(
                    market='portals',
                    price=price,
                    gift_name=gift_name,
                    gift_number=gift_number,
                    message_text=message_text,
                    link_pattern=SaleMessageParser.PORTALS_PATTERNS['link']
                )
            
            # Если ни один формат не подошел
            logger.info("Не удалось распарсить Portals сообщение")
            return None
            
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Ошибка при парсинге Portals сообщения: {e}")
            return None
    
    @staticmethod
    async def parse_mrkt_message(message_text: str) -> Optional[Dict[str, Any]]:
        """
        Парсит сообщение о продаже из MRKT
        
        Формат: "💸Ваш Stellar Rocket #33307 (http://t.me/nft/StellarRocket-33307) продан за 1.6 TON"
        """
        try:
            import logging
            logger = logging.getLogger(__name__)
            logger.info(f"Парсим MRKT сообщение: {message_text[:200]}...")
            
            # Проверяем, что это сообщение MRKT
            if not SaleMessageParser.MRKT_PATTERNS['is_sale'].search(message_text):
                return None
            
            extracted = SaleMessageParser._extract_gift_and_price(
                message_text,
                SaleMessageParser.MRKT_PATTERNS['gift_info'],
                SaleMessageParser.MRKT_PATTERNS['price']
            )
            if not extracted:
                return None
            gift_name = extracted['gift_name']
            gift_number = extracted['gift_number']
            price = extracted['price']
            logger.info(f"Извлечено: gift='{gift_name}#{gift_number}', price={price} TON")
            
            return await SaleMessageParser._build_sale_result(
                market='mrkt',
                price=price,
                gift_name=gift_name,
                gift_number=gift_number,
                message_text=message_text,
                link_pattern=SaleMessageParser.MRKT_PATTERNS['link']
            )
                
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Ошибка при парсинге MRKT сообщения: {e}")
            return None
    
    @staticmethod
    async def _extract_nft_data_from_link(telegram_link: str) -> Dict[str, Any]:
        """
        Извлекает данные NFT из ссылки Telegram, делая HTTP-запрос для получения актуальных данных
        
        Примеры ссылок:
        - https://t.me/nft/InputKey-2002
        - https://t.me/nft/inputkey-3328
        - http://t.me/nft/StellarRocket-33307
        - http://t.me/nft/MoonPendant-23023
        
        ВАЖНО: Возвращает данные ТОЛЬКО если удалось получить model и backdrop из HTML страницы.
        Если данные неполные - выбрасывает исключение.
        """
        try:
            # Импортируем parse_telegram_link для получения актуальных данных
            from app.bot.utils.telegram_link_parser import parse_telegram_link
            
            # Логируем для диагностики
            import logging
            logger = logging.getLogger(__name__)
            logger.info(f"Получаем актуальные данные из ссылки: {telegram_link}")
            
            # Пытаемся получить актуальные данные из Telegram страницы
            telegram_data = await parse_telegram_link(telegram_link)
            
            logger.info(f"Данные от parse_telegram_link: {telegram_data}")
            
            # Проверяем, получили ли мы данные
            if not telegram_data or not telegram_data.get('collection_name'):
                error_msg = "Не удалось получить данные от parse_telegram_link"
                logger.error(error_msg)
                raise ValueError(error_msg)
            
            # Проверяем, что получили все необходимые данные
            collection_name = telegram_data.get('collection_name')
            model = telegram_data.get('model')
            backdrop = telegram_data.get('backdrop')
            
            if not collection_name:
                error_msg = f"Отсутствует название коллекции от Telegram страницы"
                logger.error(error_msg)
                raise ValueError(error_msg)
            
            if not model or not backdrop:
                error_msg = f"Неполные данные от Telegram страницы: model={model}, backdrop={backdrop}. Требуются оба значения."
                logger.error(error_msg)
                raise ValueError(error_msg)
            
            logger.info(f"Получены полные актуальные данные: collection={collection_name}, model={model}, backdrop={backdrop}")
            
            return {
                'gift_name': collection_name,
                'gift_model': model,
                'gift_backdrop': backdrop,
                'gift_number': telegram_data.get('nft_id', 'unknown')
            }
            
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Ошибка при получении данных из ссылки: {e}")
            raise

    @staticmethod
    def is_sale_message(message_text: str) -> bool:
        """
        Проверяет, является ли сообщение сообщением о продаже
        
        Args:
            message_text: Текст сообщения для проверки
            
        Returns:
            True если это сообщение о продаже
        """
        # Логируем для диагностики
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"Проверяем сообщение на продажу: {message_text[:100]}...")
        
        # Проверяем паттерны для каждого маркета
        patterns_to_check = [
            SaleMessageParser.TONNEL_PATTERNS['is_sale'],
            SaleMessageParser.PORTALS_PATTERNS['is_sale_format1'],
            SaleMessageParser.PORTALS_PATTERNS['is_sale_format2'],
            SaleMessageParser.PORTALS_PATTERNS['is_sale_format3'],
            SaleMessageParser.MRKT_PATTERNS['is_sale']
        ]
        
        for pattern in patterns_to_check:
            if pattern.search(message_text):
                logger.info(f"Найден паттерн продажи: {pattern.pattern}")
                return True
        
        logger.info("Паттерны продажи не найдены")
        return False

    @staticmethod
    def _generate_telegram_link(gift_name: str, gift_number: str) -> str:
        """
        Генерирует Telegram ссылку на основе названия подарка и номера
        
        Args:
            gift_name: Название подарка (например, "Snoop Dogg")
            gift_number: Номер подарка (например, "126606")
            
        Returns:
            Сформированная ссылка вида https://t.me/nft/snoopdogg-126606
        """
        import re
        
        # Удаляем эмодзи и специальные символы, оставляем только буквы, цифры и пробелы
        clean_name = re.sub(r'[^\w\s-]', '', gift_name)
        
        # Приводим к нижнему регистру и убираем пробелы и дефисы
        clean_name = clean_name.lower().replace(' ', '').replace('-', '')
        
        # Формируем ссылку
        telegram_link = f"https://t.me/nft/{clean_name}-{gift_number}"
        
        return telegram_link
