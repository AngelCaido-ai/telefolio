"""
Парсер сообщений о продаже NFT подарков
Исправленная версия БЕЗ fallback механизмов - только реальные данные из ссылок!
"""

import re
from decimal import Decimal
from typing import Optional, Dict, Any


class SaleMessageParser:
    """
    Парсер сообщений о продаже NFT подарков из различных маркетов
    
    ВАЖНО: Обрабатывает ТОЛЬКО сообщения со ссылками на NFT!
    Fallback механизмы отключены - если нет ссылки, возвращает None.
    """
    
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
        
        Формат: "💸Ваш Input Key #3328 (https://t.me/nft/inputkey-3328) продан за 10 TON"
        
        Если ссылка отсутствует, генерирует её автоматически на основе названия и номера подарка.
        """
        try:
            # Инициализируем logger
            import logging
            logger = logging.getLogger(__name__)
            
            # Ищем цену
            price_match = re.search(r'продан за\s+([\d.]+)\s+TON', message_text)
            if not price_match:
                return None
            
            price = Decimal(price_match.group(1))
            
            # Ищем ссылку на NFT и извлекаем данные
            link_match = re.search(r'https://t\.me/nft/([^\s)]+)', message_text)
            
            if link_match:
                # Если ссылка есть, извлекаем данные из неё
                telegram_link = link_match.group(0)
                try:
                    nft_data = await SaleMessageParser._extract_nft_data_from_link(telegram_link)
                    return {
                        'market': 'tonnel',
                        'price': price,
                        'currency': 'TON',
                        'telegram_link': telegram_link,
                        **nft_data
                    }
                except Exception as e:
                    # Если не удалось получить данные из ссылки, возвращаем None
                    import logging
                    logger = logging.getLogger(__name__)
                    logger.error(f"Не удалось получить данные из ссылки TONNEL: {e}")
                    return None
            else:
                # Если ссылки нет - генерируем её автоматически!
                logger.info("Ссылка не найдена, генерируем автоматически")
                
                # Извлекаем название подарка и номер
                gift_match = re.search(r'([^#]+)#(\d+)', message_text)
                if gift_match:
                    gift_name = gift_match.group(1).strip()
                    gift_number = gift_match.group(2)
                    
                    # Генерируем ссылку
                    telegram_link = SaleMessageParser._generate_telegram_link(gift_name, gift_number)
                    logger.info(f"Сгенерирована ссылка: {telegram_link}")
                    
                    # Пытаемся получить данные из сгенерированной ссылки
                    try:
                        nft_data = await SaleMessageParser._extract_nft_data_from_link(telegram_link)
                        return {
                            'market': 'tonnel',
                            'price': price,
                            'currency': 'TON',
                            'telegram_link': telegram_link,
                            **nft_data
                        }
                    except Exception as e:
                        logger.error(f"Не удалось получить данные из сгенерированной ссылки: {e}")
                        return None
                else:
                    logger.error("Не удалось извлечь название подарка и номер для генерации ссылки")
                    return None
                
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
        
        Если ссылка отсутствует, генерирует её автоматически на основе названия и номера подарка.
        """
        try:
            # Логируем для диагностики
            import logging
            logger = logging.getLogger(__name__)
            logger.info(f"Парсим Portals сообщение: {message_text[:200]}...")
            
            # Пробуем первый формат (с "Price:")
            price_match = re.search(r'Price:\s+([\d.]+)\s+TON', message_text)
            if price_match:
                price = Decimal(price_match.group(1))
                logger.info(f"Найден первый формат Portals, цена: {price}")
                
                # Ищем ссылку на NFT и извлекаем данные
                link_match = re.search(r'https://t\.me/nft/([^\s)]+)', message_text)
                
                if link_match:
                    # Если ссылка есть, извлекаем данные из неё
                    telegram_link = link_match.group(0)
                    try:
                        nft_data = await SaleMessageParser._extract_nft_data_from_link(telegram_link)
                        logger.info(f"Данные из ссылки: {nft_data}")
                        
                        return {
                            'market': 'portals',
                            'price': price,
                            'currency': 'TON',
                            'telegram_link': telegram_link,
                            **nft_data
                        }
                    except Exception as e:
                        logger.error(f"Не удалось получить данные из ссылки: {e}")
                        # Возвращаем None вместо fallback данных
                        return None
                else:
                    # Если ссылки нет - генерируем её автоматически!
                    logger.info("Ссылка не найдена, генерируем автоматически")
                    
                    # Извлекаем название подарка и номер
                    gift_match = re.search(r'Gift:\s+([^#]+)#(\d+)', message_text)
                    if gift_match:
                        gift_name = gift_match.group(1).strip()
                        gift_number = gift_match.group(2)
                        
                        # Генерируем ссылку
                        telegram_link = SaleMessageParser._generate_telegram_link(gift_name, gift_number)
                        logger.info(f"Сгенерирована ссылка: {telegram_link}")
                        
                        # Пытаемся получить данные из сгенерированной ссылки
                        try:
                            nft_data = await SaleMessageParser._extract_nft_data_from_link(telegram_link)
                            logger.info(f"Данные из сгенерированной ссылки: {nft_data}")
                            
                            return {
                                'market': 'portals',
                                'price': price,
                                'currency': 'TON',
                                'telegram_link': telegram_link,
                                **nft_data
                            }
                        except Exception as e:
                            logger.error(f"Не удалось получить данные из сгенерированной ссылки: {e}")
                            return None
                    else:
                        logger.error("Не удалось извлечь название подарка и номер для генерации ссылки")
                        return None
            
            # Пробуем второй формат (с "You received:")
            price_match = re.search(r'You received:\s+([\d.]+)\s+TON', message_text)
            if price_match:
                price = Decimal(price_match.group(1))
                logger.info(f"Найден второй формат Portals, цена: {price}")
                
                # Ищем ссылку на NFT и извлекаем данные
                link_match = re.search(r'https://t\.me/nft/([^\s)]+)', message_text)
                
                if link_match:
                    # Если ссылка есть, извлекаем данные из неё
                    telegram_link = link_match.group(0)
                    try:
                        nft_data = await SaleMessageParser._extract_nft_data_from_link(telegram_link)
                        logger.info(f"Данные из ссылки: {nft_data}")
                        
                        return {
                            'market': 'portals',
                            'price': price,
                            'currency': 'TON',
                            'telegram_link': telegram_link,
                            **nft_data
                        }
                    except Exception as e:
                        logger.error(f"Не удалось получить данные из ссылки: {e}")
                        # Возвращаем None вместо fallback данных
                        return None
                else:
                    # Если ссылки нет - генерируем её автоматически!
                    logger.info("Ссылка не найдена, генерируем автоматически")
                    
                    # Извлекаем название подарка и номер
                    gift_match = re.search(r'([^#]+)#(\d+)', message_text)
                    if gift_match:
                        gift_name = gift_match.group(1).strip()
                        gift_number = gift_match.group(2)
                        
                        # Генерируем ссылку
                        telegram_link = SaleMessageParser._generate_telegram_link(gift_name, gift_number)
                        logger.info(f"Сгенерирована ссылка: {telegram_link}")
                        
                        # Пытаемся получить данные из сгенерированной ссылки
                        try:
                            nft_data = await SaleMessageParser._extract_nft_data_from_link(telegram_link)
                            logger.info(f"Данные из сгенерированной ссылки: {nft_data}")
                            
                            return {
                                'market': 'portals',
                                'price': price,
                                'currency': 'TON',
                                'telegram_link': telegram_link,
                                **nft_data
                            }
                        except Exception as e:
                            logger.error(f"Не удалось получить данные из сгенерированной ссылки: {e}")
                            return None
                    else:
                        logger.error("Не удалось извлечь название подарка и номер для генерации ссылки")
                        return None
            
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
        
        Если ссылка отсутствует, генерирует её автоматически на основе названия и номера подарка.
        """
        try:
            # Инициализируем logger
            import logging
            logger = logging.getLogger(__name__)
            
            # Ищем цену
            price_match = re.search(r'продан за\s+([\d.]+)\s+TON', message_text)
            if not price_match:
                return None
            
            price = Decimal(price_match.group(1))
            
            # Ищем ссылку на NFT и извлекаем данные
            # Поддерживаем как http://t.me/nft/ так и https://t.me/nft/
            link_match = re.search(r'https?://t\.me/nft/([^\s)]+)', message_text)
            
            if link_match:
                # Если ссылка есть, извлекаем данные из неё
                telegram_link = link_match.group(0)
                try:
                    nft_data = await SaleMessageParser._extract_nft_data_from_link(telegram_link)
                    return {
                        'market': 'mrkt',
                        'price': price,
                        'currency': 'TON',
                        'telegram_link': telegram_link,
                        **nft_data
                    }
                except Exception as e:
                    # Если не удалось получить данные из ссылки, возвращаем None
                    import logging
                    logger = logging.getLogger(__name__)
                    logger.error(f"Не удалось получить данные из ссылки MRKT: {e}")
                    return None
            else:
                # Если ссылки нет - генерируем её автоматически!
                logger.info("Ссылка не найдена, генерируем автоматически")
                
                # Извлекаем название подарка и номер
                gift_match = re.search(r'([^#]+)#(\d+)', message_text)
                if gift_match:
                    gift_name = gift_match.group(1).strip()
                    gift_number = gift_match.group(2)
                    
                    # Генерируем ссылку
                    telegram_link = SaleMessageParser._generate_telegram_link(gift_name, gift_number)
                    logger.info(f"Сгенерирована ссылка: {telegram_link}")
                    
                    # Пытаемся получить данные из сгенерированной ссылки
                    try:
                        nft_data = await SaleMessageParser._extract_nft_data_from_link(telegram_link)
                        return {
                            'market': 'mrkt',
                            'price': price,
                            'currency': 'TON',
                            'telegram_link': telegram_link,
                            **nft_data
                        }
                    except Exception as e:
                        logger.error(f"Не удалось получить данные из сгенерированной ссылки: {e}")
                        return None
                else:
                    logger.error("Не удалось извлечь название подарка и номер для генерации ссылки")
                    return None
                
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
            # Перебрасываем исключение дальше - никаких fallback'ов!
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
        sale_indicators = [
            'Gift Sold',
            'gift has been sold',
            'gift has been purchased',
            'продан за',
            'has been sold',
            'You received:'
        ]
        
        # Логируем для диагностики
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"Проверяем сообщение на продажу: {message_text[:100]}...")
        
        for indicator in sale_indicators:
            if indicator.lower() in message_text.lower():
                logger.info(f"Найден индикатор продажи: '{indicator}'")
                return True
        
        logger.info("Индикаторы продажи не найдены")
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
