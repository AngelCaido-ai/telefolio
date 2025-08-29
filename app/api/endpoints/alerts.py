"""
API эндпоинты для управления алертами
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from typing import List, Optional
from decimal import Decimal

from app.database.base import get_db
from app.database.models import Alert, Asset, User, AlertRuleType, Currency
from app.api.schemas import (
    Alert as AlertSchema,
    AlertCreate,
    AlertCreateByAsset,
    AlertUpdate,
    StatusResponse
)
from app.core.portfolio import PortfolioCalculator

router = APIRouter()


@router.post("/", response_model=AlertSchema)
async def create_alert(alert_data: AlertCreate, db: Session = Depends(get_db)):
    """Создать новый алерт"""
    # Проверяем существование пользователя
    user = db.query(User).filter(User.id == alert_data.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    
    # Проверяем существование актива
    asset = db.query(Asset).filter(Asset.id == alert_data.asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Актив не найден")
    
    # Проверяем, нет ли уже активного алерта с такими же параметрами
    existing_alert = db.query(Alert).filter(
        and_(
            Alert.user_id == alert_data.user_id,
            Alert.asset_id == alert_data.asset_id,
            Alert.rule_type == alert_data.rule_type,
            Alert.is_active == True
        )
    ).first()
    
    if existing_alert:
        raise HTTPException(
            status_code=400, 
            detail="Активный алерт с такими параметрами уже существует"
        )
    
    # Получаем текущую цену для процентных алертов
    base_price = None
    base_currency = None
    
    if alert_data.rule_type in [AlertRuleType.PRICE_GT_PCT, AlertRuleType.PRICE_LT_PCT]:
        calculator = PortfolioCalculator(db)
        current_price = await calculator.get_current_price(asset, alert_data.currency)
        if current_price is None:
            raise HTTPException(
                status_code=400, 
                detail="Не удалось получить текущую цену актива"
            )
        base_price = current_price
        base_currency = alert_data.currency
    
    # Создаем алерт
    alert = Alert(
        user_id=alert_data.user_id,
        asset_id=alert_data.asset_id,
        rule_type=alert_data.rule_type,
        threshold=alert_data.threshold,
        currency=alert_data.currency,
        base_price=base_price,
        base_currency=base_currency,
        auto_delete_after_trigger=alert_data.auto_delete_after_trigger
    )
    
    db.add(alert)
    db.commit()
    db.refresh(alert)
    
    return alert


@router.post("/by-asset", response_model=AlertSchema)
async def create_alert_by_asset(alert_data: AlertCreateByAsset, db: Session = Depends(get_db)):
    """Создать алерт по параметрам актива (название, модель, фон)"""
    # Проверяем существование пользователя
    user = db.query(User).filter(User.id == alert_data.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    
    # Ищем актив по параметрам
    query = db.query(Asset)
    
    if alert_data.gift_name:
        query = query.filter(Asset.gift_name == alert_data.gift_name)
    if alert_data.gift_model:
        query = query.filter(Asset.gift_model == alert_data.gift_model)
    if alert_data.gift_background:
        query = query.filter(Asset.gift_background == alert_data.gift_background)
    
    asset = query.first()
    
    if not asset:
        # Актив не найден в базе данных
        raise HTTPException(
            status_code=404,
            detail=f"Актив не найден: {alert_data.gift_name} {alert_data.gift_model} {alert_data.gift_background}"
        )
    
    # Создаем алерт
    alert_create = AlertCreate(
        user_id=alert_data.user_id,
        asset_id=asset.id,
        rule_type=alert_data.rule_type,
        threshold=alert_data.threshold,
        currency=alert_data.currency,
        auto_delete_after_trigger=alert_data.auto_delete_after_trigger
    )
    
    return await create_alert(alert_create, db)


@router.get("/", response_model=List[AlertSchema])
async def get_user_alerts(
    user_id: int,
    active_only: bool = Query(True, description="Показать только активные алерты"),
    db: Session = Depends(get_db)
):
    """Получить алерты пользователя"""
    query = db.query(Alert).filter(Alert.user_id == user_id)
    
    if active_only:
        query = query.filter(Alert.is_active == True)
    
    alerts = query.order_by(Alert.created_at.desc()).all()
    return alerts


@router.get("/{alert_id}", response_model=AlertSchema)
async def get_alert(alert_id: int, db: Session = Depends(get_db)):
    """Получить конкретный алерт"""
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Алерт не найден")
    return alert


@router.put("/{alert_id}", response_model=AlertSchema)
async def update_alert(
    alert_id: int, 
    alert_update: AlertUpdate, 
    db: Session = Depends(get_db)
):
    """Обновить алерт"""
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Алерт не найден")
    
    # Обновляем поля
    if alert_update.is_active is not None:
        alert.is_active = alert_update.is_active
    
    if alert_update.threshold is not None:
        alert.threshold = alert_update.threshold
    
    if alert_update.auto_delete_after_trigger is not None:
        alert.auto_delete_after_trigger = alert_update.auto_delete_after_trigger
    
    db.commit()
    db.refresh(alert)
    
    return alert


@router.delete("/{alert_id}", response_model=StatusResponse)
async def delete_alert(alert_id: int, db: Session = Depends(get_db)):
    """Удалить алерт"""
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Алерт не найден")
    
    db.delete(alert)
    db.commit()
    
    return StatusResponse(status="success", message="Алерт удален")


@router.post("/{alert_id}/toggle", response_model=AlertSchema)
async def toggle_alert(alert_id: int, db: Session = Depends(get_db)):
    """Включить/выключить алерт"""
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Алерт не найден")
    
    alert.is_active = not alert.is_active
    db.commit()
    db.refresh(alert)
    
    return alert


@router.get("/asset/{asset_id}", response_model=List[AlertSchema])
async def get_asset_alerts(
    asset_id: int,
    user_id: Optional[int] = Query(None, description="ID пользователя для фильтрации"),
    db: Session = Depends(get_db)
):
    """Получить алерты для конкретного актива"""
    query = db.query(Alert).filter(Alert.asset_id == asset_id)
    
    if user_id:
        query = query.filter(Alert.user_id == user_id)
    
    alerts = query.filter(Alert.is_active == True).all()
    return alerts
