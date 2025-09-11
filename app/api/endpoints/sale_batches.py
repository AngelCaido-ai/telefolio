"""
API endpoints для работы с пакетами продаж
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from decimal import Decimal
from datetime import datetime

from app.database.base import get_db
from app.database.models import User, SaleBatch, SaleBatchItem, Asset, Position, Currency
from app.api.schemas import (
    SaleBatchResponse, 
    SaleBatchItemResponse, 
    SaleBatchCreate, 
    SaleBatchItemUpdate,
    SaleBatchSummary
)
from sqlalchemy import func

router = APIRouter(prefix="/sale-batches", tags=["sale-batches"])


@router.get("/", response_model=List[SaleBatchResponse])
async def get_user_batches(
    user_id: int,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Получить все пакеты пользователя"""
    query = db.query(SaleBatch).filter(SaleBatch.user_id == user_id)
    
    if status:
        query = query.filter(SaleBatch.status == status)
    
    batches = query.order_by(SaleBatch.created_at.desc()).all()
    return batches


@router.get("/{batch_id}", response_model=SaleBatchResponse)
async def get_batch(
    batch_id: int,
    user_id: int,
    db: Session = Depends(get_db)
):
    """Получить конкретный пакет"""
    batch = db.query(SaleBatch).filter(
        SaleBatch.id == batch_id,
        SaleBatch.user_id == user_id
    ).first()
    
    if not batch:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пакет не найден"
        )
    
    return batch


@router.get("/{batch_id}/items", response_model=List[SaleBatchItemResponse])
async def get_batch_items(
    batch_id: int,
    user_id: int,
    db: Session = Depends(get_db)
):
    """Получить элементы пакета"""
    # Проверяем права доступа
    batch = db.query(SaleBatch).filter(
        SaleBatch.id == batch_id,
        SaleBatch.user_id == user_id
    ).first()
    
    if not batch:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пакет не найден"
        )
    
    items = db.query(SaleBatchItem).filter(
        SaleBatchItem.batch_id == batch_id
    ).order_by(SaleBatchItem.created_at).all()
    
    return items


@router.get("/{batch_id}/summary", response_model=SaleBatchSummary)
async def get_batch_summary(
    batch_id: int,
    user_id: int,
    db: Session = Depends(get_db)
):
    """Получить сводку по пакету"""
    # Проверяем права доступа
    batch = db.query(SaleBatch).filter(
        SaleBatch.id == batch_id,
        SaleBatch.user_id == user_id
    ).first()
    
    if not batch:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пакет не найден"
        )
    
    items = db.query(SaleBatchItem).filter(
        SaleBatchItem.batch_id == batch_id
    ).all()
    
    total_items = len(items)
    filled_items = len([item for item in items if item.buy_price is not None])
    pending_items = total_items - filled_items
    
    # Рассчитываем потенциальный PnL
    total_potential_pnl = Decimal('0')
    for item in items:
        if item.buy_price is not None:
            sale_price = Decimal(str(item.sale_data.get('price', 0)))
            pnl = sale_price - item.buy_price
            total_potential_pnl += pnl
    
    return SaleBatchSummary(
        batch_id=batch_id,
        total_items=total_items,
        filled_items=filled_items,
        pending_items=pending_items,
        total_potential_pnl=float(total_potential_pnl),
        status=batch.status,
        created_at=batch.created_at,
        updated_at=batch.updated_at
    )


@router.post("/", response_model=SaleBatchResponse)
async def create_batch(
    batch_data: SaleBatchCreate,
    db: Session = Depends(get_db)
):
    """Создать новый пакет"""
    # Проверяем, что у пользователя нет активного пакета
    existing_batch = db.query(SaleBatch).filter(
        SaleBatch.user_id == batch_data.user_id,
        SaleBatch.status == "pending"
    ).first()
    
    if existing_batch:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="У пользователя уже есть активный пакет"
        )
    
    batch = SaleBatch(
        user_id=batch_data.user_id,
        status="pending"
    )
    
    db.add(batch)
    db.flush()
    
    # Добавляем элементы пакета
    for item_data in batch_data.items:
        # Проверяем существование актива
        asset = db.query(Asset).filter(Asset.id == item_data.asset_id).first()
        if not asset:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Актив с ID {item_data.asset_id} не найден"
            )
        
        item = SaleBatchItem(
            batch_id=batch.id,
            asset_id=item_data.asset_id,
            sale_data=item_data.sale_data,
            status="pending"
        )
        db.add(item)
    
    db.commit()
    db.refresh(batch)
    
    return batch


@router.put("/{batch_id}/items/{item_id}", response_model=SaleBatchItemResponse)
async def update_batch_item(
    batch_id: int,
    item_id: int,
    item_update: SaleBatchItemUpdate,
    user_id: int,
    db: Session = Depends(get_db)
):
    """Обновить элемент пакета"""
    # Проверяем права доступа
    batch = db.query(SaleBatch).filter(
        SaleBatch.id == batch_id,
        SaleBatch.user_id == user_id
    ).first()
    
    if not batch:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пакет не найден"
        )
    
    item = db.query(SaleBatchItem).filter(
        SaleBatchItem.id == item_id,
        SaleBatchItem.batch_id == batch_id
    ).first()
    
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Элемент пакета не найден"
        )
    
    # Обновляем поля
    if item_update.buy_price is not None:
        item.buy_price = item_update.buy_price
    if item_update.quantity is not None:
        item.quantity = item_update.quantity
    if item_update.commission is not None:
        item.commission = item_update.commission
    if item_update.purchase_date is not None:
        item.purchase_date = item_update.purchase_date
    if item_update.note is not None:
        item.note = item_update.note
    
    item.status = "processing"
    db.commit()
    db.refresh(item)
    
    return item


@router.delete("/{batch_id}/items/{item_id}")
async def remove_batch_item(
    batch_id: int,
    item_id: int,
    user_id: int,
    db: Session = Depends(get_db)
):
    """Удалить элемент из пакета"""
    # Проверяем права доступа
    batch = db.query(SaleBatch).filter(
        SaleBatch.id == batch_id,
        SaleBatch.user_id == user_id
    ).first()
    
    if not batch:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пакет не найден"
        )
    
    item = db.query(SaleBatchItem).filter(
        SaleBatchItem.id == item_id,
        SaleBatchItem.batch_id == batch_id
    ).first()
    
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Элемент пакета не найден"
        )
    
    db.delete(item)
    db.commit()
    
    return {"message": "Элемент удален из пакета"}


@router.post("/{batch_id}/process")
async def process_batch(
    batch_id: int,
    user_id: int,
    db: Session = Depends(get_db)
):
    """Обработать пакет - создать позиции и закрыть их"""
    # Проверяем права доступа
    batch = db.query(SaleBatch).filter(
        SaleBatch.id == batch_id,
        SaleBatch.user_id == user_id
    ).first()
    
    if not batch:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пакет не найден"
        )
    
    if batch.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пакет уже обработан или отменен"
        )
    
    items = db.query(SaleBatchItem).filter(
        SaleBatchItem.batch_id == batch_id
    ).all()
    
    if not items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пакет пуст"
        )
    
    # Проверяем, что все элементы заполнены
    unfilled_items = [item for item in items if item.buy_price is None]
    if unfilled_items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Не все элементы заполнены. Осталось: {len(unfilled_items)}"
        )
    
    try:
        with db.begin():
            user = db.query(User).filter(User.id == user_id).with_for_update().first()
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Пользователь не найден"
                )
            
            successes = 0
            failures = 0
            total_pnl_increment = Decimal('0')
            
            for item in items:
                try:
                    # Создаем или находим позицию
                    position = db.query(Position).filter(
                        Position.user_id == user.id,
                        Position.asset_id == item.asset_id,
                        Position.is_closed == False
                    ).first()
                    
                    if position is None:
                        position = Position(
                            user_id=user.id,
                            asset_id=item.asset_id,
                            qty=item.quantity or Decimal('1'),
                            buy_price=item.buy_price,
                            buy_currency=Currency.TON,
                            is_closed=False
                        )
                        db.add(position)
                    
                    # Закрываем позицию
                    sale_data = item.sale_data
                    sell_price = Decimal(str(sale_data.get('price')))
                    sell_currency = Currency(sale_data.get('currency', Currency.TON.value))
                    
                    position.is_closed = True
                    position.closed_at = db.query(func.now()).scalar()
                    position.sell_price = sell_price
                    position.sell_currency = sell_currency
                    
                    pnl = position.sell_price - position.buy_price
                    position.realized_pnl = pnl
                    position.realized_pnl_currency = Currency.TON
                    
                    total_pnl_increment += pnl
                    successes += 1
                    
                    # Обновляем статус элемента
                    item.status = "completed"
                    
                except Exception:
                    failures += 1
                    continue
            
            # Обновляем общий PnL пользователя
            if user.total_realized_pnl is None:
                user.total_realized_pnl = Decimal('0')
            user.total_realized_pnl += total_pnl_increment
            user.total_realized_pnl_currency = Currency.TON
            
            # Завершаем пакет
            batch.status = "completed"
            batch.completed_at = db.query(func.now()).scalar()
        
        return {
            "message": "Пакет успешно обработан",
            "successes": successes,
            "failures": failures,
            "total_pnl": float(total_pnl_increment)
        }
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при обработке пакета: {str(e)}"
        )


@router.post("/{batch_id}/cancel")
async def cancel_batch(
    batch_id: int,
    user_id: int,
    db: Session = Depends(get_db)
):
    """Отменить пакет"""
    # Проверяем права доступа
    batch = db.query(SaleBatch).filter(
        SaleBatch.id == batch_id,
        SaleBatch.user_id == user_id
    ).first()
    
    if not batch:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пакет не найден"
        )
    
    if batch.status == "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Нельзя отменить завершенный пакет"
        )
    
    batch.status = "cancelled"
    batch.completed_at = db.query(func.now()).scalar()
    
    db.commit()
    
    return {"message": "Пакет отменен"}

