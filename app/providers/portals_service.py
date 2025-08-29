"""
Основной сервис для работы с Portals API
"""
import logging
from typing import List, Optional, Dict, Any
from decimal import Decimal

from curl_cffi import requests
from sqlalchemy.orm import Session

from .portals_models import (
    PortalsNFT, PortalsSearchRequest, PortalsSearchResponse,
    PortalsCollection, PortalsStats
)
from .portals_auth import get_portals_auth_service
from app.database.models import Asset, AssetType, AssetDomain, PriceHistory, Currency

logger = logging.getLogger(__name__)


class PortalsService:
    """Сервис для работы с Portals API"""
    
    BASE_URL = "https://portals-market.com"
    
    def __init__(self, db: Session):
        self.db = db
        self.auth_service = get_portals_auth_service()
    
    async def search_nfts(self, search_request: PortalsSearchRequest) -> PortalsSearchResponse:
        """
        Поиск NFT подарков
        
        Args:
            search_request: Параметры поиска
            
        Returns:
            Результаты поиска
        """
        logger.info(f"Поиск NFT с параметрами: {search_request.dict()}")
        
        try:
            # Получаем токен авторизации
            token = await self.auth_service.get_auth_token()
            
            # Формируем URL и параметры запроса
            url = f"{self.BASE_URL}/api/market/actions/"
            params = search_request.to_query_params()
            headers = {'Authorization': token}
            
            # Выполняем запрос
            response = requests.get(url, params=params, headers=headers, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            # Парсим результаты из actions (как в giftfolio.py)
            nfts = []
            actions = data.get('actions', [])
            
            for action in actions:
                if 'nft' in action:
                    nft_data = action['nft']
                    
                    # Извлекаем атрибуты модели и фона
                    model_name = ''
                    backdrop_name = ''
                    collection_name = ''
                    
                    if 'attributes' in nft_data:
                        for attr in nft_data['attributes']:
                            if attr.get('type') == 'model':
                                model_name = attr.get('value', '')
                            elif attr.get('type') == 'backdrop':
                                backdrop_name = attr.get('value', '')
                    
                    # Получаем название коллекции
                    collection_name = nft_data.get('name', '').split(' ')[0] if nft_data.get('name') else ''
                    
                    # Получаем цену из action
                    price = Decimal(str(action.get('amount', 0)))
                    
                    nft = PortalsNFT(
                        id=nft_data.get('id', ''),
                        external_collection_number=nft_data.get('external_collection_number', 0),
                        collection_name=collection_name,
                        model_name=model_name,
                        backdrop_name=backdrop_name,
                        price=price,
                        currency="STARS",
                        status=nft_data.get('status', 'unlisted'),
                        listed_at=None,
                        model_rarity=None,
                        image_url=nft_data.get('photo_url'),
                        metadata=nft_data
                    )
                    nfts.append(nft)
            
            # Определяем есть ли еще результаты
            total_count = data.get('total_count', len(nfts))
            has_more = len(nfts) == search_request.limit and (search_request.offset + len(nfts)) < total_count
            next_offset = search_request.offset + len(nfts) if has_more else None
            
            result = PortalsSearchResponse(
                actions=data.get('actions', []),
                total_count=total_count,
                has_more=has_more,
                next_offset=next_offset
            )
            
            logger.info(f"Найдено {len(nfts)} NFT из {total_count}")
            return result
            
        except Exception as e:
            logger.error(f"Ошибка HTTP запроса к Portals API: {e}")
            raise
        except Exception as e:
            logger.error(f"Ошибка поиска NFT: {e}")
            raise
    
    async def get_nft_by_id(self, nft_id: int) -> Optional[PortalsNFT]:
        """
        Получить NFT по ID
        
        Args:
            nft_id: ID NFT
            
        Returns:
            NFT или None если не найден
        """
        logger.info(f"Получение NFT по ID: {nft_id}")
        
        try:
            # Получаем токен авторизации
            token = await self.auth_service.get_auth_token()
            
            # Выполняем запрос
            url = f"{self.BASE_URL}/nfts/{nft_id}"
            headers = {'Authorization': token}
            
            response = requests.get(url, headers=headers, timeout=30)
            
            if response.status_code == 404:
                logger.warning(f"NFT с ID {nft_id} не найден")
                return None
            
            response.raise_for_status()
            data = response.json()
            
            nft = PortalsNFT(
                id=data.get('id'),
                external_collection_number=data.get('external_collection_number'),
                collection_name=data.get('collection_name', ''),
                model_name=data.get('model_name', ''),
                backdrop_name=data.get('backdrop_name', ''),
                price=Decimal(str(data.get('price', 0))),
                currency=data.get('currency', 'STARS'),
                status=data.get('status', ''),
                listed_at=data.get('listed_at'),
                model_rarity=data.get('model_rarity'),
                image_url=data.get('image_url'),
                metadata=data.get('metadata')
            )
            
            logger.info(f"NFT {nft_id} успешно получен")
            return nft
            
        except Exception as e:
            logger.error(f"Ошибка HTTP запроса к Portals API: {e}")
            raise
        except Exception as e:
            logger.error(f"Ошибка получения NFT {nft_id}: {e}")
            raise
    
    async def get_collections(self) -> List[PortalsCollection]:
        """
        Получить список коллекций
        
        Returns:
            Список коллекций
        """
        logger.info("Получение списка коллекций")
        
        try:
            # Получаем токен авторизации
            token = await self.auth_service.get_auth_token()
            
            # Выполняем запрос
            url = f"{self.BASE_URL}/collections"
            headers = {'Authorization': token}
            
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            collections = []
            for item in data.get('collections', []):
                collection = PortalsCollection(
                    name=item.get('name', ''),
                    models=item.get('models', []),
                    backdrops=item.get('backdrops', []),
                    total_nfts=item.get('total_nfts', 0)
                )
                collections.append(collection)
            
            logger.info(f"Получено {len(collections)} коллекций")
            return collections
            
        except Exception as e:
            logger.error(f"Ошибка HTTP запроса к Portals API: {e}")
            raise
        except Exception as e:
            logger.error(f"Ошибка получения коллекций: {e}")
            raise
    
    async def get_market_stats(self) -> PortalsStats:
        """
        Получить статистику рынка
        
        Returns:
            Статистика рынка
        """
        logger.info("Получение статистики рынка")
        
        try:
            # Получаем токен авторизации
            token = await self.auth_service.get_auth_token()
            
            # Выполняем запрос
            url = f"{self.BASE_URL}/stats"
            headers = {'Authorization': token}
            
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            stats = PortalsStats(
                total_listed=data.get('total_listed', 0),
                total_unlisted=data.get('total_unlisted', 0),
                average_price=Decimal(str(data.get('average_price', 0))),
                min_price=Decimal(str(data.get('min_price', 0))),
                max_price=Decimal(str(data.get('max_price', 0))),
                price_currency=data.get('price_currency', 'STARS')
            )
            
            logger.info("Статистика рынка успешно получена")
            return stats
            
        except Exception as e:
            logger.error(f"Ошибка HTTP запроса к Portals API: {e}")
            raise
        except Exception as e:
            logger.error(f"Ошибка получения статистики: {e}")
            raise
    
    async def sync_asset_to_database(self, nft: PortalsNFT) -> Asset:
        """
        Синхронизировать NFT с базой данных
        
        Args:
            nft: NFT из Portals API
            
        Returns:
            Актив из базы данных
        """
        logger.info(f"Синхронизация NFT {nft.id} с базой данных")
        
        # Ищем существующий актив
        asset = self.db.query(Asset).filter(
            Asset.type == AssetType.GIFT,
            Asset.domain == AssetDomain.OFFCHAIN_STARS,
            Asset.gift_name == nft.collection_name,
            Asset.gift_model == nft.model_name,
            Asset.gift_background == nft.backdrop_name
        ).first()
        
        if not asset:
            # Создаем новый актив
            asset = Asset(
                type=AssetType.GIFT,
                domain=AssetDomain.OFFCHAIN_STARS,
                gift_name=nft.collection_name,
                gift_model=nft.model_name,
                gift_background=nft.backdrop_name,
                rarity=nft.model_rarity,
                is_active=True
            )
            self.db.add(asset)
            self.db.flush()  # Получаем ID
        
        # Обновляем цену в истории
        if nft.status == 'purchase' and nft.price > 0:
            currency = Currency.STARS if nft.currency == 'STARS' else Currency.USD
            
            price_record = PriceHistory(
                asset_id=asset.id,
                price=nft.price,
                currency=currency,
                source='portals_api',
                timestamp=nft.listed_at
            )
            self.db.add(price_record)
        
        self.db.commit()
        logger.info(f"Актив {asset.id} успешно синхронизирован")
        
        return asset
    
    async def search_and_sync_assets(
        self, 
        search_request: PortalsSearchRequest,
        sync_to_db: bool = True
    ) -> List[Asset]:
        """
        Поиск NFT и синхронизация с базой данных
        
        Args:
            search_request: Параметры поиска
            sync_to_db: Синхронизировать найденные NFT с базой данных
            
        Returns:
            Список активов из базы данных
        """
        logger.info("Поиск и синхронизация активов")
        
        # Ищем NFT
        search_response = await self.search_nfts(search_request)
        
        assets = []
        for nft in search_response.results:
            if sync_to_db:
                asset = await self.sync_asset_to_database(nft)
                assets.append(asset)
            else:
                # Создаем временный объект актива
                asset = Asset(
                    type=AssetType.GIFT,
                    domain=AssetDomain.OFFCHAIN_STARS,
                    gift_name=nft.collection_name,
                    gift_model=nft.model_name,
                    gift_background=nft.backdrop_name,
                    rarity=nft.model_rarity
                )
                assets.append(asset)
        
        logger.info(f"Найдено и синхронизировано {len(assets)} активов")
        return assets
