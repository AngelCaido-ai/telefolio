"""
Модели данных для Portals API
"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime
from decimal import Decimal


class PortalsNFT(BaseModel):
    """Модель NFT подарка из Portals API"""
    model_config = {"protected_namespaces": ()}
    
    id: str  # ID может быть как integer, так и UUID строкой
    external_collection_number: int
    collection_name: str
    model_name: str
    backdrop_name: str
    price: Decimal
    currency: str = "STARS"
    status: str  # "listed" или "unlisted"
    listed_at: Optional[datetime] = None
    model_rarity: Optional[str] = None
    image_url: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

    @property
    def name(self) -> str:
        """Полное название подарка"""
        return f"{self.collection_name} {self.model_name} {self.backdrop_name}".strip()

    @property
    def slug(self) -> str:
        """Slug для использования в системе"""
        return f"{self.collection_name}_{self.model_name}_{self.backdrop_name}".lower().replace(" ", "_")


class PortalsSearchRequest(BaseModel):
    """Запрос поиска подарков в Portals API"""
    filter_by_collections: Optional[str] = None
    filter_by_models: Optional[str] = None
    filter_by_backdrops: Optional[str] = None
    external_collection_number: Optional[int] = None
    min_price: Optional[Decimal] = None
    max_price: Optional[Decimal] = None
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)
    status: Optional[str] = None  # "listed", "unlisted" или None для всех
    sort_by: Optional[str] = None  # "price desc", "price asc", "listed_at desc", etc.
    action_types: str = "buy"  # Тип действия (buy, sell, etc.)

    def to_query_params(self) -> Dict[str, str]:
        """Преобразовать в параметры запроса"""
        params = {}
        
        if self.filter_by_collections:
            params["filter_by_collections"] = self.filter_by_collections
        if self.filter_by_models:
            params["filter_by_models"] = self.filter_by_models
        if self.filter_by_backdrops:
            params["filter_by_backdrops"] = self.filter_by_backdrops
        if self.external_collection_number is not None:
            params["external_collection_number"] = str(self.external_collection_number)
        if self.min_price is not None:
            params["min_price"] = str(self.min_price)
        if self.max_price is not None:
            params["max_price"] = str(self.max_price)
        if self.limit != 20:
            params["limit"] = str(self.limit)
        if self.offset != 0:
            params["offset"] = str(self.offset)
        if self.status:
            params["status"] = self.status
        if self.sort_by:
            params["sort_by"] = self.sort_by
        if self.action_types:
            params["action_types"] = self.action_types
            
        return params


class PortalsSearchResponse(BaseModel):
    """Ответ поиска подарков из Portals API"""
    actions: Optional[List[Dict[str, Any]]] = None  # Список действий с NFT
    results: Optional[List[Dict[str, Any]]] = None  # Альтернативная структура
    total: Optional[int] = None
    limit: Optional[int] = None
    offset: Optional[int] = None
    total_count: Optional[int] = None
    has_more: Optional[bool] = None
    next_offset: Optional[int] = None
    
    @property
    def nfts(self) -> List[PortalsNFT]:
        """Извлекаем NFT из действий или результатов"""
        nfts = []
        
        # Обрабатываем actions (основная структура)
        if self.actions:
            for action in self.actions:
                if 'nft' in action:
                    nft_data = action['nft']
                    
                    # Извлекаем атрибуты модели и фона
                    model_name = self._extract_attribute(nft_data, 'model')
                    backdrop_name = self._extract_attribute(nft_data, 'backdrop')
                    
                    # Получаем название коллекции из имени NFT
                    collection_name = nft_data.get('name', '').split(' ')[0] if nft_data.get('name') else ''
                    
                    # Преобразуем данные NFT в нашу модель
                    nft = PortalsNFT(
                        id=nft_data.get('id', ''),
                        external_collection_number=nft_data.get('external_collection_number', 0),
                        collection_name=collection_name,
                        model_name=model_name,
                        backdrop_name=backdrop_name,
                        price=Decimal(str(action.get('amount', '0'))),
                        currency="STARS",
                        status=nft_data.get('status', 'unlisted'),
                        listed_at=None,  # Можно извлечь из created_at если нужно
                        model_rarity=self._extract_rarity(nft_data, 'model'),
                        image_url=nft_data.get('photo_url'),
                        metadata=nft_data
                    )
                    nfts.append(nft)
        
        # Обрабатываем results (fallback структура)
        elif self.results:
            for result in self.results:
                # Предполагаем, что result уже содержит данные NFT
                nft = PortalsNFT(
                    id=result.get('id', ''),
                    external_collection_number=result.get('external_collection_number', 0),
                    collection_name=result.get('collection_name', ''),
                    model_name=result.get('model_name', ''),
                    backdrop_name=result.get('backdrop_name', ''),
                    price=Decimal(str(result.get('price', '0'))),
                    currency=result.get('currency', 'STARS'),
                    status=result.get('status', 'unlisted'),
                    listed_at=result.get('listed_at'),
                    model_rarity=result.get('model_rarity'),
                    image_url=result.get('image_url'),
                    metadata=result
                )
                nfts.append(nft)
        
        return nfts
    
    def _extract_attribute(self, nft_data: Dict[str, Any], attr_type: str) -> str:
        """Извлекаем атрибут по типу"""
        attributes = nft_data.get('attributes', [])
        for attr in attributes:
            if attr.get('type') == attr_type:
                return attr.get('value', '')
        return ''
    
    def _extract_rarity(self, nft_data: Dict[str, Any], attr_type: str) -> Optional[str]:
        """Извлекаем редкость атрибута"""
        attributes = nft_data.get('attributes', [])
        for attr in attributes:
            if attr.get('type') == attr_type:
                rarity = attr.get('rarity_per_mille')
                if rarity is not None:
                    return f"{rarity}‰"
        return None


class PortalsAuthToken(BaseModel):
    """Токен авторизации для Portals API"""
    token: str
    expires_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.now)

    @property
    def is_expired(self) -> bool:
        """Проверить, истек ли токен"""
        if not self.expires_at:
            return False
        return datetime.now() >= self.expires_at


class PortalsCollection(BaseModel):
    """Коллекция подарков"""
    name: str
    models: List[str]
    backdrops: List[str]
    total_nfts: int


class PortalsStats(BaseModel):
    """Статистика по подаркам"""
    total_listed: int
    total_unlisted: int
    average_price: Decimal
    min_price: Decimal
    max_price: Decimal
    price_currency: str = "STARS"
