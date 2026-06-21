"""initial schema: authorized_plates + access_events

Revision ID: 0001_initial
Revises:
Create Date: 2026-06-21
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

_decision = sa.Enum("allow", "deny", "unknown", name="decision")


def upgrade() -> None:
    op.create_table(
        "authorized_plates",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("normalized_plate", sa.String(length=16), nullable=False),
        sa.Column("raw_plate", sa.String(length=32), nullable=False),
        sa.Column("valid_from", sa.DateTime(timezone=True), nullable=True),
        sa.Column("valid_to", sa.DateTime(timezone=True), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_authorized_plates_normalized_plate",
        "authorized_plates",
        ["normalized_plate"],
        unique=True,
    )

    op.create_table(
        "access_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ts", sa.DateTime(timezone=True), nullable=False),
        sa.Column("camera_id", sa.String(length=64), nullable=False),
        sa.Column("raw_plate", sa.String(length=32), nullable=False),
        sa.Column("normalized_plate", sa.String(length=16), nullable=False),
        sa.Column("decision", _decision, nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("snapshot_path", sa.String(length=255), nullable=True),
        sa.Column("uploaded", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_index("ix_access_events_ts", "access_events", ["ts"])
    op.create_index("ix_access_events_camera_id", "access_events", ["camera_id"])
    op.create_index("ix_access_events_normalized_plate", "access_events", ["normalized_plate"])
    op.create_index("ix_access_events_decision", "access_events", ["decision"])
    op.create_index("ix_access_events_uploaded", "access_events", ["uploaded"])
    op.create_index(
        "ix_access_events_plate_camera_ts",
        "access_events",
        ["normalized_plate", "camera_id", "ts"],
    )


def downgrade() -> None:
    op.drop_table("access_events")
    op.drop_table("authorized_plates")
    _decision.drop(op.get_bind(), checkfirst=True)
