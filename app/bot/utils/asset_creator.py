"""
Утилиты для создания активов из данных ссылок на подарки
"""
from sqlalchemy.orm import Session
from app.database.models import Asset, AssetType, AssetDomain


def find_asset_from_link_data(db: Session, link_data: dict) -> Asset:
    """
    Ищет существующий актив из данных ссылки на подарок или создает новый
    
    Args:
        db: Сессия базы данных
        link_data: Данные из парсинга ссылки
        
    Returns:
        Объект Asset
    """
    collection_name = link_data.get('collection_name')  # Используем collection_name без ID
    model = link_data.get('model')
    backdrop = link_data.get('backdrop')
    nft_id = link_data.get('nft_id')  # Номер подарка
    
    # Ищем существующий актив по collection_name и номеру
    existing_asset = db.query(Asset).filter(
        Asset.gift_name == collection_name,
        Asset.gift_number == nft_id,
        Asset.is_active == True
    ).first()
    
    if existing_asset:
        # Обновляем данные если они изменились
        updated = False
        if existing_asset.gift_model != model:
            existing_asset.gift_model = model
            updated = True
        if existing_asset.gift_background != backdrop:
            existing_asset.gift_background = backdrop
            updated = True
        
        if updated:
            db.commit()
        
        return existing_asset
    
    # Если актив не найден, создаем новый
    new_asset = Asset(
        type=AssetType.GIFT,
        domain=AssetDomain.OFFCHAIN_STARS,
        gift_name=collection_name,
        gift_model=model,
        gift_background=backdrop,
        gift_number=nft_id,
        is_active=True
    )
    
    db.add(new_asset)
    db.commit()
    db.refresh(new_asset)
    
    return new_asset


def format_asset_info(asset: Asset) -> str:
    """
    Форматирует информацию об активе для отображения в боте
    
    Args:
        asset: Объект Asset
        
    Returns:
        Отформатированная строка с информацией об активе
    """
    info_parts = []
    
    if asset.gift_name:
        info_parts.append(f"🎁 <b>{asset.gift_name}</b>")
    
    if asset.gift_model:
        info_parts.append(f"🎨 Модель: {asset.gift_model}")
    
    if asset.gift_background:
        info_parts.append(f"🖼️ Фон: {asset.gift_background}")
    
    return "\n".join(info_parts)
