 из """
Главный файл FastAPI приложения
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging

from config import settings
from app.api.endpoints import portfolio, portals, alerts, tma, gifts, sale_batches
from app.database.base import engine, Base

# Настройка логирования
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Создание приложения FastAPI
app = FastAPI(
    title="Telefolio API",
    description="API для системы учёта портфеля Telegram-подарков",
    version="1.0.0",
    debug=settings.debug
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # В продакшене указать конкретные домены
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """События при запуске приложения"""
    # Создание таблиц в базе данных
    Base.metadata.create_all(bind=engine)
    logger.info("База данных инициализирована")
    logger.info("FastAPI приложение запущено")


@app.on_event("shutdown")
async def shutdown_event():
    """События при остановке приложения"""
    logger.info("FastAPI приложение остановлено")


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Глобальный обработчик ошибок"""
    logger.error(f"Необработанная ошибка: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": "Внутренняя ошибка сервера"}
    )


# Подключение роутеров
app.include_router(portfolio.router, prefix="/api/v1")
app.include_router(portals.router, prefix="/api/v1")
app.include_router(alerts.router, prefix="/api/v1/alerts", tags=["alerts"])
app.include_router(sale_batches.router, prefix="/api/v1")  # Sale batches endpoints
app.include_router(tma.router)  # TMA endpoints без префикса
app.include_router(gifts.router)  # Gifts endpoints


@app.get("/")
async def root():
    """Корневой эндпоинт"""
    return {
        "message": "Telefolio API",
        "version": "1.0.0",
        "environment": settings.environment
    }


@app.get("/health")
async def health_check():
    """Проверка здоровья сервиса"""
    return {
        "status": "healthy",
        "service": "telefolio-api"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug
    )
