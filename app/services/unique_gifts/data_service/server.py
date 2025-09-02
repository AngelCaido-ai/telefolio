"""
FastAPI сервер для Gifts Data Service (userbot)
"""
import asyncio
import logging
import os
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException, Depends, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from models import (
    RawGiftsRequest, RawGiftsResponse,
    UpgradedGiftRequest, UpgradedGiftResponse,
    GiftsCountRequest, GiftsCountResponse,
    ServiceHealth
)
from .main import GiftsDataService
from exceptions import (
    ServiceUnavailableError, ValidationError, 
    AuthenticationError, RateLimitError
)

logger = logging.getLogger(__name__)

# Глобальный экземпляр сервиса
data_service: Optional[GiftsDataService] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Управление жизненным циклом приложения"""
    global data_service
    
    # Startup
    logger.info("Starting Gifts Data Service...")
    
    try:
        # Получаем конфигурацию из переменных окружения
        api_id = int(os.getenv("TELEGRAM_API_ID", "0"))
        api_hash = os.getenv("TELEGRAM_API_HASH", "")
        session_file = os.getenv("TELEGRAM_SESSION_FILE", "gifts_userbot.session")
        phone = os.getenv("TELEGRAM_PHONE")
        
        if not api_id or not api_hash:
            raise ValueError("TELEGRAM_API_ID and TELEGRAM_API_HASH must be set")
        
        # Инициализация сервиса
        data_service = GiftsDataService(
            api_id=api_id,
            api_hash=api_hash,
            session_file=session_file,
            phone=phone,
            flood_wait_threshold=300,
            metadata_cache_ttl=3600
        )
        
        # Запуск сервиса
        await data_service.start()
        
        logger.info("Gifts Data Service started successfully")
        yield
        
    except Exception as e:
        logger.error(f"Failed to start Gifts Data Service: {e}")
        raise
    
    finally:
        # Shutdown
        logger.info("Stopping Gifts Data Service...")
        if data_service:
            await data_service.stop()
        logger.info("Gifts Data Service stopped")


# Создание FastAPI приложения
app = FastAPI(
    title="Gifts Data Service",
    description="Микросервис для получения данных подарков через Telegram userbot",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware (ограниченный для внутреннего использования)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000"],  # Только Unique Gifts API
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


def get_data_service() -> GiftsDataService:
    """Получить экземпляр Data Service"""
    if data_service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not initialized"
        )
    return data_service


@app.get("/", tags=["Health"])
async def root():
    """Корневой эндпойнт"""
    return {
        "service": "Gifts Data Service",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health", response_model=ServiceHealth, tags=["Health"])
async def health_check(service: GiftsDataService = Depends(get_data_service)):
    """Проверка здоровья сервиса"""
    try:
        health = await service.get_health()
        
        # Определяем HTTP статус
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


@app.get("/raw/chat-gifts", response_model=RawGiftsResponse, tags=["Raw Data"])
async def get_chat_gifts(
    user: str = Query(..., description="ID или username пользователя"),
    visibility: str = Query("shown", description="Видимость подарков (shown/hidden)"),
    exclude_upgraded: bool = Query(False, description="Исключить апгрейженные подарки"),
    only_upgraded: bool = Query(False, description="Только апгрейженные подарки"),
    limit: int = Query(100, ge=1, le=1000, description="Максимальное количество результатов"),
    offset: int = Query(0, ge=0, description="Смещение для пагинации"),
    service: GiftsDataService = Depends(get_data_service)
):
    """
    Получить сырые данные подарков пользователя из Telegram API
    
    Этот эндпойнт предназначен для внутреннего использования Unique Gifts API.
    """
    try:
        request = RawGiftsRequest(
            user=user,
            visibility=visibility,
            exclude_upgraded=exclude_upgraded,
            only_upgraded=only_upgraded,
            limit=limit,
            offset=offset
        )
        
        response = await service.get_chat_gifts(request)
        return response
        
    except ValidationError as e:
        logger.warning(f"Validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    
    except RateLimitError as e:
        logger.warning(f"Rate limit error: {e}")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(e),
            headers={"Retry-After": str(e.retry_after)} if e.retry_after > 0 else None
        )
    
    except ServiceUnavailableError as e:
        logger.warning(f"Service unavailable: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e)
        )
    
    except Exception as e:
        logger.error(f"Unexpected error getting chat gifts: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@app.get("/raw/upgraded-gift", response_model=UpgradedGiftResponse, tags=["Raw Data"])
async def get_upgraded_gift(
    slug: str = Query(..., description="Slug подарка для детализации"),
    service: GiftsDataService = Depends(get_data_service)
):
    """
    Получить детализацию апгрейженного подарка
    
    Возвращает расширенную информацию о конкретном апгрейженном подарке.
    """
    try:
        request = UpgradedGiftRequest(slug=slug)
        response = await service.get_upgraded_gift(request)
        return response
        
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
        logger.error(f"Unexpected error getting upgraded gift: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@app.get("/raw/chat-gifts-count", response_model=GiftsCountResponse, tags=["Raw Data"])
async def get_chat_gifts_count(
    user: str = Query(..., description="ID или username пользователя"),
    visibility: str = Query("shown", description="Видимость подарков"),
    service: GiftsDataService = Depends(get_data_service)
):
    """
    Получить количество подарков пользователя
    
    Возвращает статистику по количеству подарков без их загрузки.
    """
    try:
        request = GiftsCountRequest(user=user, visibility=visibility)
        response = await service.get_chat_gifts_count(request)
        return response
        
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
        logger.error(f"Unexpected error getting gifts count: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@app.post("/admin/cache/clear", tags=["Admin"])
async def clear_metadata_cache(service: GiftsDataService = Depends(get_data_service)):
    """Очистить кэш метаданных"""
    try:
        await service.clear_metadata_cache()
        return {"message": "Metadata cache cleared successfully"}
    except Exception as e:
        logger.error(f"Failed to clear metadata cache: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to clear cache"
        )


@app.get("/admin/stats", tags=["Admin"])
async def get_service_stats(service: GiftsDataService = Depends(get_data_service)):
    """Получить статистику сервиса"""
    try:
        health = await service.get_health()
        
        # Дополнительная статистика
        flood_stats = service.flood_handler.get_stats()
        
        stats = {
            "health": health.model_dump(),
            "flood_handler": flood_stats,
            "telegram_client": {
                "connected": service.telegram_client.is_connected if service.telegram_client else False,
                "authenticated": service.telegram_client.is_authorized if service.telegram_client else False
            }
        }
        
        return stats
    except Exception as e:
        logger.error(f"Failed to get service stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get service stats"
        )


@app.get("/admin/session/info", tags=["Admin"])
async def get_session_info(service: GiftsDataService = Depends(get_data_service)):
    """Получить информацию о сессии"""
    try:
        session_info = service.session_manager.get_session_info()
        return session_info
    except Exception as e:
        logger.error(f"Failed to get session info: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get session info"
        )


# Middleware для ограничения доступа
@app.middleware("http")
async def restrict_access(request, call_next):
    """Middleware для ограничения доступа к сервису"""
    # Проверяем, что запрос идет от разрешенных источников
    client_host = request.client.host if request.client else "unknown"
    
    # В продакшене здесь должна быть аутентификация
    logger.info(f"Request from {client_host}: {request.method} {request.url}")
    
    response = await call_next(request)
    return response


# Middleware для логирования и мониторинга
@app.middleware("http")
async def log_requests(request, call_next):
    """Middleware для логирования запросов"""
    start_time = asyncio.get_event_loop().time()
    
    try:
        response = await call_next(request)
        
        process_time = asyncio.get_event_loop().time() - start_time
        logger.info(f"Request completed: {response.status_code} in {process_time:.3f}s")
        
        return response
        
    except Exception as e:
        process_time = asyncio.get_event_loop().time() - start_time
        logger.error(f"Request failed in {process_time:.3f}s: {e}")
        raise


# Обработчик ошибок
@app.exception_handler(AuthenticationError)
async def auth_exception_handler(request, exc):
    """Обработчик ошибок аутентификации"""
    logger.error(f"Authentication error: {exc}")
    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content={"error": "Authentication failed", "detail": str(exc)}
    )


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Глобальный обработчик ошибок"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"error": "Internal server error", "detail": str(exc)}
    )


@app.post("/init-session", tags=["Session"])
async def init_telegram_session(code: str):
    """Инициализация Telegram сессии с кодом подтверждения"""
    global data_service
    
    if not data_service:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not initialized"
        )
    
    try:
        from telethon import TelegramClient
        from telethon.errors import SessionPasswordNeededError
        import os
        
        api_id = int(os.getenv("TELEGRAM_API_ID"))
        api_hash = os.getenv("TELEGRAM_API_HASH")
        phone = os.getenv("TELEGRAM_PHONE")
        session_file = "/app/sessions/gifts_userbot"
        
        client = TelegramClient(session_file, api_id, api_hash)
        await client.start(phone=phone)
        
        # Авторизация с кодом
        try:
            if not await client.is_user_authorized():
                await client.sign_in(phone, code)
            
            me = await client.get_me()
            await client.disconnect()
            
            # Обновляем сервис
            data_service._telegram_ready = True
            
            return {
                "status": "success",
                "message": f"Successfully authorized as {me.first_name}",
                "user": {"id": me.id, "name": f"{me.first_name} {me.last_name or ''}"}
            }
            
        except SessionPasswordNeededError:
            await client.disconnect()
            return {
                "status": "2fa_required",
                "message": "Two-factor authentication required"
            }
            
    except Exception as e:
        logger.error(f"Session initialization failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Session initialization failed: {str(e)}"
        )


@app.post("/request-code", tags=["Session"])
async def request_telegram_code():
    """Запросить новый код подтверждения"""
    try:
        from telethon import TelegramClient
        import os
        
        api_id = int(os.getenv("TELEGRAM_API_ID"))
        api_hash = os.getenv("TELEGRAM_API_HASH")
        phone = os.getenv("TELEGRAM_PHONE")
        session_file = "/app/sessions/gifts_userbot"
        
        client = TelegramClient(session_file, api_id, api_hash)
        await client.connect()
        
        await client.send_code_request(phone)
        await client.disconnect()
        
        return {
            "status": "success",
            "message": f"Code sent to {phone}"
        }
        
    except Exception as e:
        logger.error(f"Code request failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Code request failed: {str(e)}"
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
        "app.services.unique_gifts.data_service.server:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info"
    )
