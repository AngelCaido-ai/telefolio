"""
FastAPI сервер для Unique Gifts API
"""
import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException, Depends, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from models import GiftsRequest, GiftsResponse, ServiceHealth
from .main import UniqueGiftsAPI
from .cache import CacheManager, InMemoryCache
from exceptions import ServiceUnavailableError, ValidationError

logger = logging.getLogger(__name__)

# Глобальный экземпляр сервиса
api_service: Optional[UniqueGiftsAPI] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Управление жизненным циклом приложения"""
    global api_service
    
    # Startup
    logger.info("Starting Unique Gifts API...")
    
    try:
        # Настройка кэша
        cache_manager = InMemoryCache()  # Можно заменить на Redis CacheManager
        
        # Инициализация сервиса
        data_service_url = "http://localhost:8001"  # URL Data Service
        api_service = UniqueGiftsAPI(
            data_service_url=data_service_url,
            cache_manager=cache_manager,
            response_cache_ttl=60,
            metadata_cache_ttl=3600
        )
        
        logger.info("Unique Gifts API started successfully")
        yield
        
    except Exception as e:
        logger.error(f"Failed to start Unique Gifts API: {e}")
        raise
    
    finally:
        # Shutdown
        logger.info("Stopping Unique Gifts API...")
        if api_service:
            await api_service.close()
        logger.info("Unique Gifts API stopped")


# Создание FastAPI приложения
app = FastAPI(
    title="Unique Gifts API",
    description="Микросервис для получения уникальных подарков пользователей Telegram",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # В продакшене ограничить
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_api_service() -> UniqueGiftsAPI:
    """Получить экземпляр API сервиса"""
    if api_service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not initialized"
        )
    return api_service


@app.get("/", tags=["Health"])
async def root():
    """Корневой эндпойнт"""
    return {
        "service": "Unique Gifts API",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health", response_model=ServiceHealth, tags=["Health"])
async def health_check(service: UniqueGiftsAPI = Depends(get_api_service)):
    """Проверка здоровья сервиса"""
    try:
        health = await service.get_health()
        
        # Определяем HTTP статус на основе здоровья сервиса
        if health.status == "unhealthy":
            status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        elif health.status == "degraded":
            status_code = status.HTTP_206_PARTIAL_CONTENT
        else:
            status_code = status.HTTP_200_OK
        
        return JSONResponse(
            status_code=status_code,
            content=health.model_dump()
        )
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"error": "Health check failed", "detail": str(e)}
        )


@app.get("/users/{user}/gifts", response_model=GiftsResponse, tags=["Gifts"])
async def get_user_gifts(
    user: str,
    collection: Optional[str] = Query(None, description="Фильтр по коллекции (name или slug)"),
    limit: int = Query(20, ge=1, le=100, description="Количество результатов"),
    offset: int = Query(0, ge=0, description="Смещение для пагинации"),
    viewer: Optional[str] = Query(None, description="ID пользователя, который просматривает"),
    service: UniqueGiftsAPI = Depends(get_api_service)
):
    """
    Получить уникальные подарки пользователя
    
    Возвращает дедуплицированный список подарков с возможностью фильтрации по коллекции.
    
    Параметры:
    - **user**: ID или username пользователя Telegram
    - **collection**: Фильтр по названию или slug коллекции (опционально)
    - **limit**: Максимальное количество результатов (1-100)
    - **offset**: Смещение для пагинации
    - **viewer**: ID пользователя, который просматривает (для кэширования)
    
    Ответ содержит:
    - Список уникальных подарков
    - Информацию о пагинации
    - Флаг partial=true при частичной недоступности данных
    """
    try:
        request = GiftsRequest(
            user=user,
            collection=collection,
            limit=limit,
            offset=offset,
            viewer=viewer
        )
        
        response = await service.get_user_gifts(request)
        
        # Определяем HTTP статус
        if response.partial:
            status_code = status.HTTP_206_PARTIAL_CONTENT
        else:
            status_code = status.HTTP_200_OK
        
        return JSONResponse(
            status_code=status_code,
            content=response.model_dump()
        )
        
    except ValidationError as e:
        logger.warning(f"Validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    
    except ServiceUnavailableError as e:
        logger.warning(f"Service unavailable: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e)
        )
    
    except Exception as e:
        logger.error(f"Unexpected error getting user gifts: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@app.post("/cache/clear", tags=["Admin"])
async def clear_cache(service: UniqueGiftsAPI = Depends(get_api_service)):
    """Очистить кэш сервиса"""
    try:
        await service.clear_cache()
        return {"message": "Cache cleared successfully"}
    except Exception as e:
        logger.error(f"Failed to clear cache: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to clear cache"
        )


@app.get("/cache/stats", tags=["Admin"])
async def get_cache_stats(service: UniqueGiftsAPI = Depends(get_api_service)):
    """Получить статистику кэша"""
    try:
        if hasattr(service.cache_manager, 'get_cache_stats'):
            stats = await service.cache_manager.get_cache_stats()
            return stats
        else:
            return {"message": "Cache stats not available"}
    except Exception as e:
        logger.error(f"Failed to get cache stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get cache stats"
        )


@app.get("/stats", tags=["Admin"])
async def get_service_stats(service: UniqueGiftsAPI = Depends(get_api_service)):
    """Получить статистику сервиса"""
    try:
        health = await service.get_health()
        
        # Дополнительная статистика
        stats = {
            "health": health.model_dump(),
            "data_client_stats": service.data_client.get_stats(),
            "processor_stats": service.processor.get_stats() if hasattr(service.processor, 'get_stats') else {}
        }
        
        return stats
    except Exception as e:
        logger.error(f"Failed to get service stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get service stats"
        )


# Middleware для логирования запросов
@app.middleware("http")
async def log_requests(request, call_next):
    """Middleware для логирования запросов"""
    start_time = asyncio.get_event_loop().time()
    
    # Логируем входящий запрос
    logger.info(f"Request: {request.method} {request.url}")
    
    try:
        response = await call_next(request)
        
        # Логируем время выполнения
        process_time = asyncio.get_event_loop().time() - start_time
        logger.info(f"Response: {response.status_code} in {process_time:.3f}s")
        
        return response
        
    except Exception as e:
        # Логируем ошибки
        process_time = asyncio.get_event_loop().time() - start_time
        logger.error(f"Request failed in {process_time:.3f}s: {e}")
        raise


# Обработчик ошибок
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Глобальный обработчик ошибок"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"error": "Internal server error", "detail": str(exc)}
    )


if __name__ == "__main__":
    import uvicorn
    
    # Настройка логирования
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    # Запуск сервера
    uvicorn.run(
        "app.services.unique_gifts.api.server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
