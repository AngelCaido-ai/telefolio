#!/usr/bin/env python3
"""
Простая заглушка API для тестирования интеграции с подарками
"""
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
import uvicorn
from typing import List, Optional
from datetime import datetime

app = FastAPI(title="Mock Gifts API", version="1.0.0")

# Тестовые данные
MOCK_GIFTS = [
    {
        "unique_key": "snoop_dogg_1",
        "title": "Snoop Dogg Backdrop #1234",
        "is_upgraded": True,
        "model_id": "snoop_dogg_backdrop_1234",
        "collection": {
            "name": "Snoop Dogg",
            "slug": "snoop-dogg"
        },
        "media": {
            "image_url": "https://example.com/snoop1.jpg",
            "video_url": "https://example.com/snoop1.mp4"
        },
        "received_at": "2023-12-01T12:00:00Z",
        "pinned": True,
        "price": 150.0,
        "currency": "STARS"
    },
    {
        "unique_key": "pepe_christmas_1",
        "title": "Pepe Christmas Gift #5678",
        "is_upgraded": False,
        "model_id": "pepe_christmas_5678",
        "collection": {
            "name": "Christmas Collection",
            "slug": "christmas"
        },
        "media": {
            "image_url": "https://example.com/pepe1.jpg"
        },
        "received_at": "2023-12-25T18:30:00Z",
        "pinned": False,
        "price": 50.0,
        "currency": "STARS"
    },
    {
        "unique_key": "stellar_rocket_1",
        "title": "Stellar Rocket #9999",
        "is_upgraded": True,
        "model_id": "stellar_rocket_9999",
        "collection": {
            "name": "Stellar Rocket",
            "slug": "stellar-rocket"
        },
        "media": {
            "image_url": "https://example.com/rocket1.jpg"
        },
        "received_at": "2023-11-15T09:45:00Z",
        "pinned": False,
        "price": 300.0,
        "currency": "TON"
    },
    {
        "unique_key": "goblins_rare_1",
        "title": "Rare Goblin #777",
        "is_upgraded": False,
        "model_id": "goblins_rare_777",
        "collection": {
            "name": "Goblins",
            "slug": "goblins"
        },
        "media": {
            "image_url": "https://example.com/goblin1.jpg"
        },
        "received_at": "2023-10-31T23:59:00Z",
        "pinned": True,
        "price": None,
        "currency": None
    },
    {
        "unique_key": "birthday_cake_1",
        "title": "Birthday Cake Gift #111",
        "is_upgraded": False,
        "model_id": "birthday_cake_111",
        "collection": {
            "name": "Birthday",
            "slug": "birthday"
        },
        "media": {
            "image_url": "https://example.com/cake1.jpg"
        },
        "received_at": "2024-01-15T14:30:00Z",
        "pinned": False,
        "price": 25.0,
        "currency": "STARS"
    }
]


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "mock-gifts-api"}


@app.get("/users/{user}/gifts")
async def get_user_gifts(
    user: str,
    collection: Optional[str] = None,
    limit: int = 20,
    offset: int = 0,
    viewer: Optional[str] = None
):
    """
    Получить подарки пользователя (заглушка)
    """
    # Фильтрация по коллекции
    gifts = MOCK_GIFTS.copy()
    
    if collection:
        collection_lower = collection.lower()
        gifts = [
            gift for gift in gifts
            if gift["collection"]["name"].lower() == collection_lower or
               gift["collection"]["slug"].lower() == collection_lower or
               collection_lower in gift["collection"]["name"].lower()
        ]
    
    # Пагинация
    total_count = len(gifts)
    paginated_gifts = gifts[offset:offset + limit]
    has_more = offset + len(paginated_gifts) < total_count
    next_offset = offset + len(paginated_gifts) if has_more else None
    
    return {
        "gifts": paginated_gifts,
        "total_count": total_count,
        "has_more": has_more,
        "next_offset": next_offset,
        "partial": False,
        "cache_hit": False
    }


@app.get("/")
async def root():
    """Root endpoint with info"""
    return {
        "service": "Mock Gifts API",
        "version": "1.0.0",
        "description": "Simple mock server for testing gifts integration",
        "endpoints": {
            "/health": "Health check",
            "/users/{user}/gifts": "Get user gifts"
        }
    }


if __name__ == "__main__":
    print("🚀 Запуск Mock Gifts API на порту 8002...")
    print("📖 Документация: http://localhost:8002/docs")
    print("🔍 Health check: http://localhost:8002/health")
    print("🎁 Test endpoint: http://localhost:8002/users/testuser/gifts")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8002,
        log_level="info"
    )
