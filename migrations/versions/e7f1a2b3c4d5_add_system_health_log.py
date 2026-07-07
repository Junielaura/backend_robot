"""add system_health_log table

Revision ID: e7f1a2b3c4d5
Revises: b2c4f8e6d0a2
Create Date: 2026-07-04 16:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from datetime import datetime, timezone


revision = "e7f1a2b3c4d5"
down_revision = "b2c4f8e6d0a2"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "system_health_log",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("component", sa.String(64), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("cpu_percent", sa.Float(), nullable=True),
        sa.Column("temp_celsius", sa.Float(), nullable=True),
        sa.Column("mem_percent", sa.Float(), nullable=True),
        sa.Column("disk_free_bytes", sa.BigInteger(), nullable=True),
        sa.Column("fps_current", sa.Float(), nullable=True),
        sa.Column("inference_time_ms", sa.Float(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "checked_at", sa.DateTime(),
            default=lambda: datetime.now(timezone.utc),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_system_health_log_component", "system_health_log", ["component"]
    )
    op.create_index(
        "ix_system_health_log_checked_at", "system_health_log", ["checked_at"]
    )


def downgrade():
    op.drop_index("ix_system_health_log_checked_at", table_name="system_health_log")
    op.drop_index("ix_system_health_log_component", table_name="system_health_log")
    op.drop_table("system_health_log")