"""
API эндпоинты для работы с портфелем
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime

from app.database.base import get_db
from app.database.models import User, Position
from app.api.schemas import (
    PortfolioSummary, PortfolioDetails, PositionPnL,
    Position as PositionSchema, PositionCreate
)
from app.core.portfolio import PortfolioCalculator

router = APIRouter(prefix="/portfolio", tags=["Portfolio"])


@router.get("/summary/{user_id}", response_model=PortfolioSummary)
async def get_portfolio_summary(
    user_id: int,
    db: Session = Depends(get_db)
):
    """Получить сводку портфеля пользователя"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )
    
    calculator = PortfolioCalculator(db)
    portfolio_data = await calculator.calculate_portfolio(user)
    summary_data = calculator.get_portfolio_summary(user)
    
    return PortfolioSummary(
        total_value=portfolio_data['total_value'],
        total_cost=portfolio_data['total_cost'],
        unrealized_pnl=portfolio_data['unrealized_pnl'],
        pnl_percentage=portfolio_data['pnl_percentage'],
        positions_count=summary_data['positions_count'],
        assets_count=summary_data['assets_count'],
        base_currency=user.base_currency
    )


@router.get("/details/{user_id}", response_model=PortfolioDetails)
async def get_portfolio_details(
    user_id: int,
    db: Session = Depends(get_db)
):
    """Получить детальную информацию о портфеле"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )
    
    calculator = PortfolioCalculator(db)
    portfolio_data = await calculator.calculate_portfolio(user)
    summary_data = calculator.get_portfolio_summary(user)
    
    # Получаем детали позиций
    positions = db.query(Position).filter(
        Position.user_id == user_id,
        Position.is_closed == False
    ).all()
    
    position_pnls = []
    for position in positions:
        pnl_data = await calculator.calculate_position_pnl(position, user.base_currency)
        position_pnls.append(PositionPnL(
            position=PositionSchema.from_orm(position),
            current_price=pnl_data['current_price'],
            current_value=pnl_data['current_value'],
            total_cost=pnl_data['total_cost'],
            pnl=pnl_data['pnl'],
            pnl_percentage=pnl_data['pnl_percentage']
        ))
    
    summary = PortfolioSummary(
        total_value=portfolio_data['total_value'],
        total_cost=portfolio_data['total_cost'],
        unrealized_pnl=portfolio_data['unrealized_pnl'],
        pnl_percentage=portfolio_data['pnl_percentage'],
        positions_count=summary_data['positions_count'],
        assets_count=summary_data['assets_count'],
        base_currency=user.base_currency
    )
    
    return PortfolioDetails(
        summary=summary,
        positions=position_pnls
    )


@router.get("/positions/{user_id}", response_model=List[PositionSchema])
async def get_user_positions(
    user_id: int,
    include_closed: bool = False,
    db: Session = Depends(get_db)
):
    """Получить позиции пользователя"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )
    
    query = db.query(Position).filter(Position.user_id == user_id)
    
    if not include_closed:
        query = query.filter(Position.is_closed == False)
    
    positions = query.all()
    return [PositionSchema.from_orm(position) for position in positions]


@router.post("/positions", response_model=PositionSchema)
async def create_position(
    position: PositionCreate,
    db: Session = Depends(get_db)
):
    """Создать новую позицию"""
    # Проверяем существование пользователя
    user = db.query(User).filter(User.id == position.user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )
    
    # Создаём позицию
    db_position = Position(**position.dict())
    db.add(db_position)
    db.commit()
    db.refresh(db_position)
    
    return PositionSchema.from_orm(db_position)


@router.put("/positions/{position_id}", response_model=PositionSchema)
async def update_position(
    position_id: int,
    position_data: PositionCreate,
    db: Session = Depends(get_db)
):
    """Обновить позицию"""
    position = db.query(Position).filter(Position.id == position_id).first()
    if not position:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Позиция не найдена"
        )
    
    # Обновляем поля
    for field, value in position_data.dict(exclude_unset=True).items():
        setattr(position, field, value)
    
    db.commit()
    db.refresh(position)
    
    return PositionSchema.from_orm(position)


@router.delete("/positions/{position_id}")
async def delete_position(
    position_id: int,
    db: Session = Depends(get_db)
):
    """Удалить позицию"""
    position = db.query(Position).filter(Position.id == position_id).first()
    if not position:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Позиция не найдена"
        )
    
    db.delete(position)
    db.commit()
    
    return {"message": "Позиция удалена"}


@router.post("/positions/{position_id}/close")
async def close_position(
    position_id: int,
    db: Session = Depends(get_db)
):
    """Закрыть позицию"""
    position = db.query(Position).filter(Position.id == position_id).first()
    if not position:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Позиция не найдена"
        )
    
    if position.is_closed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Позиция уже закрыта"
        )
    
    position.is_closed = True
    position.closed_at = datetime.now()
    
    db.commit()
    db.refresh(position)
    
    return PositionSchema.from_orm(position)
