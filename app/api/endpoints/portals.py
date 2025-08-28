"""
API endpoints для работы с Portals API
"""
import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.base import get_db
from app.api.schemas import (
    PortalsSearchRequest, PortalsSearchResponse, PortalsNFT,
    PortalsCollection, PortalsStats, PortalsSyncRequest, PortalsSyncResponse,
    Asset, StatusResponse, ErrorResponse
)
from app.providers.portals_service import PortalsService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/portals", tags=["portals"])


@router.get("/search", response_model=PortalsSearchResponse)
async def search_nfts(
    search_request: PortalsSearchRequest = Depends(),
    db: Session = Depends(get_db)
):
    """
    Поиск NFT подарков в Portals API
    
    Параметры поиска:
    - filter_by_collections: Названия коллекций через запятую
    - filter_by_models: Модели подарков через запятую  
    - filter_by_backdrops: Фоны подарков через запятую
    - external_collection_number: Номер коллекции
    - min_price: Минимальная цена
    - max_price: Максимальная цена
    - limit: Количество результатов (1-100)
    - offset: Смещение
    - status: Статус (listed/unlisted)
    - sort_by: Сортировка (price desc, price asc, listed_at desc, etc.)
    """
    try:
        portals_service = PortalsService(db)
        result = await portals_service.search_nfts(search_request)
        return result
    except Exception as e:
        logger.error(f"Ошибка поиска NFT: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка поиска NFT: {str(e)}"
        )


@router.get("/nft/{nft_id}", response_model=PortalsNFT)
async def get_nft_by_id(
    nft_id: int,
    db: Session = Depends(get_db)
):
    """Получить NFT подарок по ID"""
    try:
        portals_service = PortalsService(db)
        nft = await portals_service.get_nft_by_id(nft_id)
        
        if not nft:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"NFT с ID {nft_id} не найден"
            )
        
        return nft
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка получения NFT {nft_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка получения NFT: {str(e)}"
        )


@router.get("/collections", response_model=List[PortalsCollection])
async def get_collections(db: Session = Depends(get_db)):
    """Получить список коллекций подарков"""
    try:
        portals_service = PortalsService(db)
        collections = await portals_service.get_collections()
        return collections
    except Exception as e:
        logger.error(f"Ошибка получения коллекций: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка получения коллекций: {str(e)}"
        )


@router.get("/stats", response_model=PortalsStats)
async def get_market_stats(db: Session = Depends(get_db)):
    """Получить статистику рынка подарков"""
    try:
        portals_service = PortalsService(db)
        stats = await portals_service.get_market_stats()
        return stats
    except Exception as e:
        logger.error(f"Ошибка получения статистики: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка получения статистики: {str(e)}"
        )


@router.post("/sync", response_model=PortalsSyncResponse)
async def sync_assets(
    sync_request: PortalsSyncRequest,
    db: Session = Depends(get_db)
):
    """
    Синхронизировать активы с Portals API
    
    Найдет подарки по заданным критериям и синхронизирует их с базой данных
    """
    try:
        portals_service = PortalsService(db)
        assets = await portals_service.search_and_sync_assets(
            sync_request.search_request,
            sync_request.sync_to_db
        )
        
        return PortalsSyncResponse(
            synced_assets=assets,
            total_found=len(assets),
            sync_status="completed"
        )
    except Exception as e:
        logger.error(f"Ошибка синхронизации: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка синхронизации: {str(e)}"
        )


@router.post("/sync/nft/{nft_id}", response_model=Asset)
async def sync_single_nft(
    nft_id: int,
    db: Session = Depends(get_db)
):
    """Синхронизировать конкретный NFT с базой данных"""
    try:
        portals_service = PortalsService(db)
        
        # Получаем NFT
        nft = await portals_service.get_nft_by_id(nft_id)
        if not nft:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"NFT с ID {nft_id} не найден"
            )
        
        # Синхронизируем с базой данных
        asset = await portals_service.sync_asset_to_database(nft)
        return asset
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка синхронизации NFT {nft_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка синхронизации NFT: {str(e)}"
        )


@router.get("/popular", response_model=PortalsSearchResponse)
async def get_popular_gifts(
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """Получить популярные подарки (самые дорогие из доступных)"""
    try:
        search_request = PortalsSearchRequest(
            status="listed",
            sort_by="price desc",
            limit=limit
        )
        
        portals_service = PortalsService(db)
        result = await portals_service.search_nfts(search_request)
        return result
        
    except Exception as e:
        logger.error(f"Ошибка получения популярных подарков: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка получения популярных подарков: {str(e)}"
        )


@router.get("/recent", response_model=PortalsSearchResponse)
async def get_recent_gifts(
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """Получить недавно выставленные подарки"""
    try:
        search_request = PortalsSearchRequest(
            status="listed",
            sort_by="listed_at desc",
            limit=limit
        )
        
        portals_service = PortalsService(db)
        result = await portals_service.search_nfts(search_request)
        return result
        
    except Exception as e:
        logger.error(f"Ошибка получения недавних подарков: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка получения недавних подарков: {str(e)}"
        )


@router.get("/cheap", response_model=PortalsSearchResponse)
async def get_cheap_gifts(
    max_price: float = 100.0,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """Получить дешевые подарки"""
    try:
        from decimal import Decimal
        
        search_request = PortalsSearchRequest(
            status="listed",
            max_price=Decimal(str(max_price)),
            sort_by="price asc",
            limit=limit
        )
        
        portals_service = PortalsService(db)
        result = await portals_service.search_nfts(search_request)
        return result
        
    except Exception as e:
        logger.error(f"Ошибка получения дешевых подарков: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка получения дешевых подарков: {str(e)}"
        )


@router.post("/tasks/update-prices", response_model=StatusResponse)
async def trigger_update_prices():
    """Запустить задачу обновления цен из Portals API"""
    try:
        from app.jobs.celery import celery_app
        
        # Запускаем задачу
        result = celery_app.send_task('update_portals_prices')
        
        return StatusResponse(
            status="success",
            message=f"Задача обновления цен запущена с ID: {result.id}"
        )
        
    except Exception as e:
        logger.error(f"Ошибка запуска задачи обновления цен: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка запуска задачи: {str(e)}"
        )


@router.post("/tasks/sync-assets", response_model=StatusResponse)
async def trigger_sync_assets(
    collection_name: str = None,
    limit: int = 100
):
    """Запустить задачу синхронизации активов с Portals API"""
    try:
        from app.jobs.celery import celery_app
        
        # Запускаем задачу
        result = celery_app.send_task('sync_portals_assets', args=[collection_name, limit])
        
        return StatusResponse(
            status="success",
            message=f"Задача синхронизации активов запущена с ID: {result.id}"
        )
        
    except Exception as e:
        logger.error(f"Ошибка запуска задачи синхронизации: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка запуска задачи: {str(e)}"
        )


@router.get("/tasks/status/{task_id}", response_model=StatusResponse)
async def get_task_status(task_id: str):
    """Получить статус задачи"""
    try:
        from app.jobs.celery import celery_app
        
        result = celery_app.AsyncResult(task_id)
        
        if result.ready():
            if result.successful():
                return StatusResponse(
                    status="completed",
                    message=f"Задача выполнена успешно: {result.result}"
                )
            else:
                return StatusResponse(
                    status="failed",
                    message=f"Задача завершилась с ошибкой: {result.result}"
                )
        else:
            return StatusResponse(
                status="running",
                message="Задача еще выполняется"
            )
        
    except Exception as e:
        logger.error(f"Ошибка получения статуса задачи: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка получения статуса: {str(e)}"
        )


@router.get("/monitor", response_model=dict)
async def get_portals_monitor(hours: int = 1, db: Session = Depends(get_db)):
    """Получить статистику работы Portals API"""
    try:
        from datetime import datetime, timedelta
        from app.database.models import PriceHistory, Asset, AssetType, AssetDomain
        
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        # Подсчитываем обновления цен
        price_updates = db.query(PriceHistory).filter(
            PriceHistory.source == 'portals_api',
            PriceHistory.timestamp > cutoff_time
        ).count()
        
        # Подсчитываем новые активы
        new_assets = db.query(Asset).filter(
            Asset.type == AssetType.GIFT,
            Asset.domain == AssetDomain.OFFCHAIN_STARS,
            Asset.created_at > cutoff_time
        ).count()
        
        # Получаем последние обновления
        recent_prices = db.query(PriceHistory).filter(
            PriceHistory.source == 'portals_api',
            PriceHistory.timestamp > cutoff_time
        ).order_by(PriceHistory.timestamp.desc()).limit(5).all()
        
        recent_assets = db.query(Asset).filter(
            Asset.type == AssetType.GIFT,
            Asset.domain == AssetDomain.OFFCHAIN_STARS,
            Asset.created_at > cutoff_time
        ).order_by(Asset.created_at.desc()).limit(5).all()
        
        return {
            "period_hours": hours,
            "price_updates": price_updates,
            "new_assets": new_assets,
            "healthy": price_updates > 0 or new_assets > 0,
            "recent_prices": [
                {
                    "asset_id": p.asset_id,
                    "price": float(p.price),
                    "currency": p.currency.value,
                    "timestamp": p.timestamp.isoformat()
                }
                for p in recent_prices
            ],
            "recent_assets": [
                {
                    "id": a.id,
                    "name": a.name,
                    "created_at": a.created_at.isoformat()
                }
                for a in recent_assets
            ]
        }
        
    except Exception as e:
        logger.error(f"Ошибка получения статистики: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка получения статистики: {str(e)}"
        )
