from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
import httpx
import logging

router = APIRouter(prefix="/api/gifts", tags=["gifts"])
logger = logging.getLogger(__name__)

@router.get("/metadata/{slug}")
async def get_gift_metadata(slug: str):
    """
    Получить метаданные подарка из Fragment API
    """
    try:
        url = f"https://nft.fragment.com/gift/{slug.lower()}.json"
        logger.info(f"Запрашиваем метаданные для {slug} с URL: {url}")
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, timeout=10.0)
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"Успешно получены метаданные для {slug}")
                return JSONResponse(content=data)
            else:
                logger.error(f"Ошибка получения метаданных для {slug}: {response.status_code}")
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"Ошибка получения метаданных: {response.status_code}"
                )
                
    except httpx.TimeoutException:
        logger.error(f"Таймаут при получении метаданных для {slug}")
        raise HTTPException(status_code=504, detail="Таймаут запроса")
    except httpx.RequestError as e:
        logger.error(f"Ошибка запроса для {slug}: {str(e)}")
        raise HTTPException(status_code=502, detail="Ошибка соединения")
    except Exception as e:
        logger.error(f"Неожиданная ошибка для {slug}: {str(e)}")
        raise HTTPException(status_code=500, detail="Внутренняя ошибка сервера")

@router.get("/lottie/{slug}")
async def get_gift_lottie(slug: str):
    """
    Получить Lottie анимацию подарка из Fragment API
    """
    try:
        url = f"https://nft.fragment.com/gift/{slug.lower()}.lottie.json"
        logger.info(f"Запрашиваем Lottie анимацию для {slug} с URL: {url}")
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, timeout=15.0)
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"Успешно получена Lottie анимация для {slug}")
                return JSONResponse(content=data)
            else:
                logger.error(f"Ошибка получения Lottie анимации для {slug}: {response.status_code}")
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"Ошибка получения анимации: {response.status_code}"
                )
                
    except httpx.TimeoutException:
        logger.error(f"Таймаут при получении Lottie анимации для {slug}")
        raise HTTPException(status_code=504, detail="Таймаут запроса")
    except httpx.RequestError as e:
        logger.error(f"Ошибка запроса для {slug}: {str(e)}")
        raise HTTPException(status_code=502, detail="Ошибка соединения")
    except Exception as e:
        logger.error(f"Неожиданная ошибка для {slug}: {str(e)}")
        raise HTTPException(status_code=500, detail="Внутренняя ошибка сервера")

