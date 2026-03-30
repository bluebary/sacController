"""add audit tables

Revision ID: 002
Revises: 001
Create Date: 2026-03-27

"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "002"
down_revision = "001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "access_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("server_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("servers.id", ondelete="SET NULL"), nullable=True),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("result", sa.String(32), nullable=False),
        sa.Column("detail", sa.Text, nullable=True),
        sa.Column("ip_address", sa.String(45), nullable=True),
        sa.Column("user_agent", sa.String(512), nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_access_logs_timestamp", "access_logs", ["timestamp"])
    op.create_index("ix_access_logs_user_id", "access_logs", ["user_id"])
    op.create_index("ix_access_logs_server_id", "access_logs", ["server_id"])

    op.create_table(
        "command_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("session_id", sa.String(64), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("server_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("servers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("command", sa.String(4000), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_command_logs_session_id", "command_logs", ["session_id"])
    op.create_index("ix_command_logs_timestamp", "command_logs", ["timestamp"])

    op.execute("""
        CREATE OR REPLACE FUNCTION prevent_modify_audit_log()
        RETURNS TRIGGER AS $$
        BEGIN
          RAISE EXCEPTION 'Audit logs are append-only. UPDATE and DELETE are prohibited.';
        END;
        $$ LANGUAGE plpgsql;
    """)

    op.execute("""
        CREATE TRIGGER access_logs_no_modify BEFORE UPDATE OR DELETE ON access_logs
          FOR EACH ROW EXECUTE FUNCTION prevent_modify_audit_log();
    """)

    op.execute("""
        CREATE TRIGGER command_logs_no_modify BEFORE UPDATE OR DELETE ON command_logs
          FOR EACH ROW EXECUTE FUNCTION prevent_modify_audit_log();
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS command_logs_no_modify ON command_logs;")
    op.execute("DROP TRIGGER IF EXISTS access_logs_no_modify ON access_logs;")
    op.execute("DROP FUNCTION IF EXISTS prevent_modify_audit_log;")
    op.drop_index("ix_command_logs_timestamp", "command_logs")
    op.drop_index("ix_command_logs_session_id", "command_logs")
    op.drop_table("command_logs")
    op.drop_index("ix_access_logs_server_id", "access_logs")
    op.drop_index("ix_access_logs_user_id", "access_logs")
    op.drop_index("ix_access_logs_timestamp", "access_logs")
    op.drop_table("access_logs")
