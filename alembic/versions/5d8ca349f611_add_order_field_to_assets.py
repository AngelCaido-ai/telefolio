"""add_order_field_to_assets

Revision ID: 5d8ca349f611
Revises: remove_commission_fields
Create Date: 2025-09-05 15:47:24.833382

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '5d8ca349f611'
down_revision = 'remove_commission_fields'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Добавляем поле order в таблицу assets
    op.add_column('assets', sa.Column('order', sa.Integer(), nullable=False, server_default='1'))
    
    # Создаем индекс для поля order
    op.create_index('idx_asset_order', 'assets', ['order'])


def downgrade() -> None:
    # Удаляем индекс
    op.drop_index('idx_asset_order', table_name='assets')
    
    # Удаляем поле order
    op.drop_column('assets', 'order')
