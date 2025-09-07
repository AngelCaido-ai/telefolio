"""
API эндпоинты для Telegram Mini App
"""
from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import hashlib
import hmac
import json
import urllib.parse

from app.database.base import get_db
from app.database.models import User, Position, Alert, Asset
from app.api.schemas import Position as PositionSchema
from app.core.portfolio import PortfolioCalculator
from app.bot.utils.telegram_link_parser import parse_telegram_link, is_telegram_nft_link
from app.bot.utils.asset_creator import find_asset_from_link_data
import httpx

router = APIRouter(prefix="/api", tags=["TMA"])


def verify_telegram_auth(init_data: str = Header(None, alias="X-Telegram-Init-Data")) -> dict:
    """Проверка авторизации Telegram WebApp"""
    # Если нет данных авторизации, возвращаем тестового пользователя
    if not init_data:
        return {
            "user": {
                "id": 123456789,  # Тестовый ID пользователя
                "first_name": "Test",
                "last_name": "User",
                "username": "testuser"
            }
        }
    
    try:
        # Парсим данные
        parsed_data = urllib.parse.parse_qs(init_data)
        
        # Извлекаем hash
        received_hash = parsed_data.get('hash', [None])[0]
        if not received_hash:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid telegram data"
            )
        
        # Создаем строку для проверки
        data_check_string = init_data.replace(f'&hash={received_hash}', '').replace(f'hash={received_hash}', '')
        
        # Создаем секретный ключ
        from config import settings
        bot_token = settings.bot_token
        if not bot_token:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Bot token not configured"
            )
        
        secret_key = hmac.new(
            "WebAppData".encode(),
            bot_token.encode(),
            hashlib.sha256
        ).digest()
        
        # Проверяем подпись
        calculated_hash = hmac.new(
            secret_key,
            data_check_string.encode(),
            hashlib.sha256
        ).hexdigest()
        
        if calculated_hash != received_hash:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid telegram signature"
            )
        
        # Парсим пользователя
        user_data = json.loads(parsed_data.get('user', ['{}'])[0])
        return user_data
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid telegram data"
        )


@router.get("/portfolio/stats")
async def get_portfolio_stats(
    user_data: dict = Depends(verify_telegram_auth),
    db: Session = Depends(get_db)
):
    """Получить статистику портфеля для TMA"""
    # ВРЕМЕННО: используем тестовый ID пользователя
    tg_id = str(user_data.get('user', {}).get('id', '123456789'))
    if not tg_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User ID not found"
        )
    
    user = db.query(User).filter(User.tg_id == tg_id).first()
    if not user:
        # Создаем пользователя если не существует
        user = User(
            tg_id=tg_id,
            base_currency='USD'
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    
    calculator = PortfolioCalculator(db)
    portfolio_data = await calculator.calculate_portfolio(user)
    summary_data = calculator.get_portfolio_summary(user)
    
    return {
        "data": {
            "total_value": float(portfolio_data['total_value']),
            "total_cost": float(portfolio_data['total_cost']),
            "total_profit": float(portfolio_data['unrealized_pnl']),
            "profit_percentage": float(portfolio_data['pnl_percentage']),
            "total_positions": summary_data['positions_count'],
            "active_positions": summary_data['positions_count'],
            "closed_positions": summary_data['closed_positions_count']
        },
        "success": True
    }


@router.get("/portfolio/positions")
async def get_positions(
    user_data: dict = Depends(verify_telegram_auth),
    db: Session = Depends(get_db)
):
    """Получить позиции портфеля для TMA"""
    tg_id = str(user_data.get('user', {}).get('id', '123456789'))
    if not tg_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User ID not found"
        )
    
    user = db.query(User).filter(User.tg_id == tg_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    positions = db.query(Position).filter(Position.user_id == user.id).all()
    calculator = PortfolioCalculator(db)
    
    result = []
    for position in positions:
        pnl_data = await calculator.calculate_position_pnl(position, user.base_currency)
        
        # Получаем данные актива
        asset = position.asset
        asset_name = asset.name if asset else "Неизвестный актив"
        asset_type = asset.gift_model if asset and asset.gift_model else "Unknown"
        asset_background = asset.gift_background if asset and asset.gift_background else "Default"
        asset_symbol = asset.gift_symbol if asset and asset.gift_symbol else None
        asset_rarity = asset.rarity if asset and asset.rarity else "Unknown"
        
        result.append({
            "id": position.id,
            "asset_name": asset_name,
            "asset_type": asset_type,
            "asset_background": asset_background,
            "asset_slug": asset.slug if asset else None,
            "asset_symbol": asset_symbol,
            "asset_rarity": asset_rarity,
            "quantity": float(position.qty),
            "buy_price": float(position.buy_price),
            "current_price": float(pnl_data['current_price']),
            "total_value": float(pnl_data['current_value']),
            "profit_loss": float(pnl_data['pnl']),
            "profit_percentage": float(pnl_data['pnl_percentage']),
            "status": "closed" if position.is_closed else "active",
            "created_at": position.created_at.isoformat() if position.created_at else None,
            "closed_at": position.closed_at.isoformat() if position.closed_at else None
        })
    
    return {
        "data": result,
        "success": True
    }


@router.get("/portfolio/positions/{position_id}/history")
async def get_position_history(
    position_id: int,
    user_data: dict = Depends(verify_telegram_auth),
    db: Session = Depends(get_db)
):
    """Получить историю цены позиции"""
    tg_id = str(user_data.get('user', {}).get('id', '123456789'))
    if not tg_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User ID not found"
        )
    
    user = db.query(User).filter(User.tg_id == tg_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    position = db.query(Position).filter(
        Position.id == position_id,
        Position.user_id == user.id
    ).first()
    
    if not position:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Position not found"
        )
    
    # Здесь можно добавить логику получения исторических данных
    # Пока возвращаем заглушку
    history = [
        {"date": position.created_at.isoformat(), "price": float(position.buy_price)},
        {"date": datetime.now().isoformat(), "price": float(position.buy_price) * 1.1}
    ]
    
    return {
        "data": history,
        "success": True
    }


@router.get("/alerts")
async def get_alerts(
    user_data: dict = Depends(verify_telegram_auth),
    db: Session = Depends(get_db)
):
    """Получить уведомления пользователя"""
    tg_id = str(user_data.get('user', {}).get('id', '123456789'))
    if not tg_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User ID not found"
        )
    
    user = db.query(User).filter(User.tg_id == tg_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    alerts = db.query(Alert).filter(Alert.user_id == user.id).all()
    
    result = []
    for alert in alerts:
        result.append({
            "id": alert.id,
            "asset_name": alert.asset.name if alert.asset else "Unknown Asset",
            "rule_type": alert.rule_type.value,
            "threshold_value": float(alert.threshold),
            "threshold_unit": "absolute",  # По умолчанию абсолютное значение
            "is_active": alert.is_active,
            "created_at": alert.created_at.isoformat(),
            "triggered_at": alert.last_triggered_at.isoformat() if alert.last_triggered_at else None
        })
    
    return {
        "data": result,
        "success": True
    }


@router.post("/alerts")
async def create_alert(
    alert_data: dict,
    user_data: dict = Depends(verify_telegram_auth),
    db: Session = Depends(get_db)
):
    """Создать новое уведомление"""
    tg_id = str(user_data.get('user', {}).get('id', '123456789'))
    if not tg_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User ID not found"
        )
    
    user = db.query(User).filter(User.tg_id == tg_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Находим актив по имени (упрощенная логика)
    from app.database.models import Asset
    asset = db.query(Asset).filter(Asset.gift_name == alert_data['asset_name']).first()
    if not asset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Asset not found"
        )
    
    # Маппинг типов правил
    rule_type_mapping = {
        'price_above': 'PRICE_GT',
        'price_below': 'PRICE_LT',
        'profit_above': 'PRICE_GT',
        'profit_below': 'PRICE_LT'
    }
    
    rule_type = rule_type_mapping.get(alert_data['rule_type'], 'PRICE_GT')
    
    alert = Alert(
        user_id=user.id,
        asset_id=asset.id,
        rule_type=rule_type,
        threshold=alert_data['threshold_value'],
        currency='USD',  # По умолчанию USD
        is_active=alert_data.get('is_active', True)
    )
    
    db.add(alert)
    db.commit()
    db.refresh(alert)
    
    return {
        "data": {
            "id": alert.id,
            "asset_name": alert.asset_name,
            "rule_type": alert.rule_type.value,
            "threshold_value": float(alert.threshold_value),
            "threshold_unit": alert.threshold_unit.value,
            "is_active": alert.is_active,
            "created_at": alert.created_at.isoformat()
        },
        "success": True
    }


@router.put("/alerts/{alert_id}")
async def update_alert(
    alert_id: int,
    alert_data: dict,
    user_data: dict = Depends(verify_telegram_auth),
    db: Session = Depends(get_db)
):
    """Обновить уведомление"""
    tg_id = str(user_data.get('user', {}).get('id', '123456789'))
    if not tg_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User ID not found"
        )
    
    user = db.query(User).filter(User.tg_id == tg_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    alert = db.query(Alert).filter(
        Alert.id == alert_id,
        Alert.user_id == user.id
    ).first()
    
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found"
        )
    
    # Обновляем поля
    for field, value in alert_data.items():
        if hasattr(alert, field):
            setattr(alert, field, value)
    
    db.commit()
    db.refresh(alert)
    
    return {
        "data": {
            "id": alert.id,
            "asset_name": alert.asset_name,
            "rule_type": alert.rule_type.value,
            "threshold_value": float(alert.threshold_value),
            "threshold_unit": alert.threshold_unit.value,
            "is_active": alert.is_active,
            "created_at": alert.created_at.isoformat()
        },
        "success": True
    }


@router.delete("/alerts/{alert_id}")
async def delete_alert(
    alert_id: int,
    user_data: dict = Depends(verify_telegram_auth),
    db: Session = Depends(get_db)
):
    """Удалить уведомление"""
    tg_id = str(user_data.get('user', {}).get('id', '123456789'))
    if not tg_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User ID not found"
        )
    
    user = db.query(User).filter(User.tg_id == tg_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    alert = db.query(Alert).filter(
        Alert.id == alert_id,
        Alert.user_id == user.id
    ).first()
    
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found"
        )
    
    db.delete(alert)
    db.commit()
    
    return {
        "data": None,
        "success": True
    }


@router.post("/portfolio/positions/from-link")
async def create_position_from_link(
    link_data: dict,
    user_data: dict = Depends(verify_telegram_auth),
    db: Session = Depends(get_db)
):
    """Создать позицию из Telegram ссылки на подарок"""
    tg_id = str(user_data.get('user', {}).get('id', '123456789'))
    if not tg_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User ID not found"
        )
    
    user = db.query(User).filter(User.tg_id == tg_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    link = link_data.get('link')
    if not link:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Link is required"
        )
    
    # Проверяем, является ли ссылка валидной
    if not is_telegram_nft_link(link):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Telegram NFT link format"
        )
    
    # Парсим ссылку
    parsed_data = await parse_telegram_link(link)
    if not parsed_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to parse link"
        )
    
    # Ищем актив в базе данных
    asset = find_asset_from_link_data(db, parsed_data)
    if not asset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Asset not found: {parsed_data.get('collection_name')}"
        )
    
    # Создаем позицию
    position = Position(
        user_id=user.id,
        asset_id=asset.id,
        qty=link_data.get('quantity', 1.0),
        buy_price=link_data.get('buy_price', 0.0),
        buy_currency=link_data.get('buy_currency', 'USD'),
        is_closed=False
    )
    
    db.add(position)
    db.commit()
    db.refresh(position)
    
    return {
        "data": {
            "id": position.id,
            "asset_name": f"{asset.gift_name} {asset.gift_model} {asset.gift_background}",
            "quantity": float(position.qty),
            "buy_price": float(position.buy_price),
            "buy_currency": position.buy_currency,
            "created_at": position.created_at.isoformat() if position.created_at else None
        },
        "success": True
    }


@router.get("/gift/{slug}/metadata")
async def get_gift_metadata(slug: str):
    """Получить метаданные подарка из Fragment API"""
    try:
        async with httpx.AsyncClient() as client:
            # Сначала пробуем получить .lottie.json файл
            lottie_response = await client.get(f"https://nft.fragment.com/gift/{slug.lower()}.lottie.json")
            if lottie_response.status_code == 200:
                lottie_data = lottie_response.json()
                return {
                    "data": {
                        "lottie_url": f"https://nft.fragment.com/gift/{slug.lower()}.lottie.json",
                        "animation_url": f"https://nft.fragment.com/gift/{slug.lower()}.lottie.json",
                        "background": None,  # Будем получать из других источников
                        "symbol": None,
                        "icon": None,
                        "lottie_data": lottie_data
                    },
                    "success": True
                }
            else:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Gift metadata not found"
                )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch gift metadata: {str(e)}"
        )


@router.post("/portfolio/positions/{position_id}/close")
async def close_position(
    position_id: int,
    close_data: dict,
    user_data: dict = Depends(verify_telegram_auth),
    db: Session = Depends(get_db)
):
    """Закрыть позицию"""
    tg_id = str(user_data.get('user', {}).get('id', '123456789'))
    if not tg_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User ID not found")
    
    user = db.query(User).filter(User.tg_id == tg_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    
    position = db.query(Position).filter(
        Position.id == position_id,
        Position.user_id == user.id
    ).first()
    
    if not position:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Position not found")
    
    if position.is_closed:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Position already closed")
    
    # Обновляем позицию
    position.is_closed = True
    position.sell_price = close_data.get('sell_price', 0.0)
    position.sell_currency = close_data.get('sell_currency', 'USD')
    position.closed_at = datetime.utcnow()
    
    db.commit()
    db.refresh(position)
    
    return {
        "data": {
            "id": position.id,
            "is_closed": position.is_closed,
            "sell_price": float(position.sell_price) if position.sell_price else None,
            "sell_currency": position.sell_currency,
            "closed_at": position.closed_at.isoformat() if position.closed_at else None
        },
        "success": True
    }


@router.delete("/portfolio/positions/{position_id}")
async def delete_position(
    position_id: int,
    user_data: dict = Depends(verify_telegram_auth),
    db: Session = Depends(get_db)
):
    """Удалить позицию"""
    tg_id = str(user_data.get('user', {}).get('id', '123456789'))
    if not tg_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User ID not found")
    
    user = db.query(User).filter(User.tg_id == tg_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    
    position = db.query(Position).filter(
        Position.id == position_id,
        Position.user_id == user.id
    ).first()
    
    if not position:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Position not found")
    
    db.delete(position)
    db.commit()
    
    return {
        "data": {"message": "Position deleted successfully"},
        "success": True
    }
