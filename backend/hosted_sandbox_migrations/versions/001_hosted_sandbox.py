"""Dedicated sandbox schema; never part of personal application migrations."""
from alembic import op
import sqlalchemy as sa

revision = 'sandbox_001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('hosted_sandbox_quota',
        sa.Column('id', sa.Integer(), primary_key=True), sa.Column('generation', sa.Integer(), nullable=False),
        sa.Column('window', sa.BigInteger(), nullable=False), sa.Column('created', sa.Integer(), nullable=False),
        sa.Column('request_window', sa.BigInteger(), nullable=False), sa.Column('requests', sa.Integer(), nullable=False),
        sa.CheckConstraint('id = 1'), sa.CheckConstraint('created >= 0 AND created <= 20'),
        sa.CheckConstraint('requests >= 0 AND requests <= 600'))
    op.create_table('hosted_sandbox_sessions',
        sa.Column('token_hash', sa.String(64), primary_key=True), sa.Column('csrf_hash', sa.String(64), nullable=False),
        sa.Column('expires', sa.BigInteger(), nullable=False), sa.Column('revoked', sa.Integer(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False), sa.Column('actions', sa.Integer(), nullable=False),
        sa.Column('records', sa.String(1024), nullable=False), sa.CheckConstraint('actions >= 0 AND actions <= 24'),
        sa.CheckConstraint('revoked IN (0, 1)'))
    op.create_index('ix_hosted_sandbox_sessions_expires', 'hosted_sandbox_sessions', ['expires'])
    op.execute(sa.text('INSERT INTO hosted_sandbox_quota (id, generation, window, created, request_window, requests) VALUES (1, 0, 0, 0, 0, 0)'))


def downgrade():
    raise RuntimeError('Sandbox data removal requires an explicitly reviewed operation')
