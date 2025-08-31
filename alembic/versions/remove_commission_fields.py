"""remove commission fields

Revision ID: remove_commission_fields
Revises: f8269a3e97fa
Create Date: 2025-01-27 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'remove_commission_fields'
down_revision = 'f8269a3e97fa'
branch_labels = None
depends_on = None


def upgrade():
    # Удаляем поле default_fee_rate из таблицы users
    op.drop_column('users', 'default_fee_rate')
    
    # Удаляем поле fee_rate из таблицы positions
    op.drop_column('positions', 'fee_rate')


def downgrade():
    # Восстанавливаем поле default_fee_rate в таблице users
    op.add_column('users', sa.Column('default_fee_rate', sa.Numeric(precision=5, scale=4), nullable=True, default=0.05))
    
    # Восстанавливаем поле fee_rate в таблице positions
    op.add_column('positions', sa.Column('fee_rate', sa.Numeric(precision=5, scale=4), nullable=False, default=0.05))
