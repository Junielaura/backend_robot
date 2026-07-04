"""Add scan session models

Revision ID: b2c4f8e6d0a2
Revises: a08e3e9e3524
Create Date: 2026-07-04 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = 'b2c4f8e6d0a2'
down_revision = 'a08e3e9e3524'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('scan_sessions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('patient_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=True),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('ended_at', sa.DateTime(), nullable=True),
        sa.Column('raspberry_pi_id', sa.String(length=64), nullable=True),
        sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('scan_sessions', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_scan_sessions_patient_id'), ['patient_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_scan_sessions_user_id'), ['user_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_scan_sessions_status'), ['status'], unique=False)

    op.create_table('scan_captures',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('session_id', sa.Integer(), nullable=False),
        sa.Column('original_path', sa.String(length=512), nullable=False),
        sa.Column('enhanced_path', sa.String(length=512), nullable=True),
        sa.Column('thumbnail_path', sa.String(length=512), nullable=True),
        sa.Column('quality_score', sa.Float(), nullable=True),
        sa.Column('quality_blur', sa.Float(), nullable=True),
        sa.Column('quality_brightness', sa.Float(), nullable=True),
        sa.Column('quality_contrast', sa.Float(), nullable=True),
        sa.Column('quality_noise', sa.Float(), nullable=True),
        sa.Column('quality_motion', sa.Float(), nullable=True),
        sa.Column('quality_glare', sa.Float(), nullable=True),
        sa.Column('width', sa.Integer(), nullable=True),
        sa.Column('height', sa.Integer(), nullable=True),
        sa.Column('captured_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['session_id'], ['scan_sessions.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('scan_captures', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_scan_captures_session_id'), ['session_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_scan_captures_quality_score'), ['quality_score'], unique=False)

    op.create_table('scan_results',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('capture_id', sa.Integer(), nullable=False),
        sa.Column('maladie', sa.String(length=64), nullable=True),
        sa.Column('confidence', sa.Float(), nullable=True),
        sa.Column('all_scores', sa.JSON(), nullable=True),
        sa.Column('model_version', sa.String(length=64), nullable=True),
        sa.Column('analysis_time_ms', sa.Integer(), nullable=True),
        sa.Column('risk_score', sa.JSON(), nullable=True),
        sa.Column('xai_data', sa.JSON(), nullable=True),
        sa.Column('history_data', sa.JSON(), nullable=True),
        sa.Column('recommendations_data', sa.JSON(), nullable=True),
        sa.Column('sensor_snapshot', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['capture_id'], ['scan_captures.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('capture_id')
    )
    with op.batch_alter_table('scan_results', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_scan_results_capture_id'), ['capture_id'], unique=True)


def downgrade():
    with op.batch_alter_table('scan_results', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_scan_results_capture_id'))
    op.drop_table('scan_results')

    with op.batch_alter_table('scan_captures', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_scan_captures_quality_score'))
        batch_op.drop_index(batch_op.f('ix_scan_captures_session_id'))
    op.drop_table('scan_captures')

    with op.batch_alter_table('scan_sessions', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_scan_sessions_status'))
        batch_op.drop_index(batch_op.f('ix_scan_sessions_user_id'))
        batch_op.drop_index(batch_op.f('ix_scan_sessions_patient_id'))
    op.drop_table('scan_sessions')
