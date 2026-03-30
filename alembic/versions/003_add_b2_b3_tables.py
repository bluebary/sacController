"""add B2/B3 tables: command_filters, escalation_requests, alert_rules, alert_history,
recording_policies, recording_files, vault_secrets, rotation_schedules,
approval_requests, sso_providers, file_transfer_logs

Revision ID: 003
Revises: 002
Create Date: 2026-03-29
"""
from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "003"
down_revision = "002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    import alembic.op as _op

    # access_logs / command_logs 에 B2 컬럼 추가
    _op.add_column("access_logs", sa.Column("log_hash", sa.String(64), nullable=True))
    _op.add_column("access_logs", sa.Column("shipped_to_siem", sa.Boolean, nullable=False, server_default="false"))
    _op.create_index("ix_access_logs_shipped_to_siem", "access_logs", ["shipped_to_siem"])

    _op.add_column("command_logs", sa.Column("log_hash", sa.String(64), nullable=True))
    _op.add_column("command_logs", sa.Column("shipped_to_siem", sa.Boolean, nullable=False, server_default="false"))
    _op.create_index("ix_command_logs_shipped_to_siem", "command_logs", ["shipped_to_siem"])

    # command_filters
    _op.create_table(
        "command_filters",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("pattern", sa.String(1024), nullable=False),
        sa.Column("filter_type", sa.String(16), nullable=False),
        sa.Column("action", sa.String(8), nullable=False, server_default="block"),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
    )

    # escalation_requests
    _op.create_table(
        "escalation_requests",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("session_id", sa.String(64), nullable=False, index=True),
        sa.Column("server_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("servers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("reason", sa.Text, nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="pending"),
        sa.Column("approver_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("approved_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
    )

    # alert_rules
    _op.create_table(
        "alert_rules",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("event_type", sa.String(64), nullable=False),
        sa.Column("channel", sa.String(16), nullable=False),
        sa.Column("target", sa.String(512), nullable=False),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
    )

    # alert_history
    _op.create_table(
        "alert_history",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("rule_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("alert_rules.id", ondelete="CASCADE"), nullable=False),
        sa.Column("event_type", sa.String(64), nullable=False),
        sa.Column("payload", sa.Text, nullable=False, server_default="{}"),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()"), index=True),
        sa.Column("success", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("error_message", sa.String(1024), nullable=True),
    )

    # recording_policies
    _op.create_table(
        "recording_policies",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("storage_path", sa.String(512), nullable=False),
        sa.Column("retention_days", sa.Integer, nullable=False, server_default="90"),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
    )

    # recording_files
    _op.create_table(
        "recording_files",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("session_id", sa.String(64), nullable=False, index=True),
        sa.Column("file_path", sa.String(1024), nullable=False),
        sa.Column("file_size", sa.Integer, nullable=False, server_default="0"),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()"), index=True),
    )

    # vault_secrets
    _op.create_table(
        "vault_secrets",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("name", sa.String(255), nullable=False, unique=True, index=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("encrypted_value", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
    )

    # rotation_schedules
    _op.create_table(
        "rotation_schedules",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("server_account_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("server_accounts.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("interval_days", sa.Integer, nullable=False, server_default="90"),
        sa.Column("last_rotated", sa.DateTime(timezone=True), nullable=True),
        sa.Column("next_rotation", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
    )

    # approval_requests
    _op.create_table(
        "approval_requests",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("request_type", sa.String(32), nullable=False),
        sa.Column("requester_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("approver_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("status", sa.String(16), nullable=False, server_default="pending"),
        sa.Column("reason", sa.Text, nullable=False),
        sa.Column("approver_reason", sa.Text, nullable=True),
        sa.Column("target_resource", sa.Text, nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
    )

    # sso_providers
    _op.create_table(
        "sso_providers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("name", sa.String(128), nullable=False, unique=True),
        sa.Column("provider_type", sa.String(16), nullable=False),
        sa.Column("config", sa.Text, nullable=False, server_default="{}"),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
    )

    # file_transfer_logs
    _op.create_table(
        "file_transfer_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("server_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("servers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("direction", sa.String(8), nullable=False),
        sa.Column("remote_path", sa.String(2048), nullable=False),
        sa.Column("file_size", sa.Integer, nullable=False, server_default="0"),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()"), index=True),
    )


def downgrade() -> None:
    import alembic.op as _op
    _op.execute("DROP INDEX IF EXISTS ix_command_logs_shipped_to_siem")
    _op.drop_column("command_logs", "shipped_to_siem")
    _op.drop_column("command_logs", "log_hash")
    _op.execute("DROP INDEX IF EXISTS ix_access_logs_shipped_to_siem")
    _op.drop_column("access_logs", "shipped_to_siem")
    _op.drop_column("access_logs", "log_hash")
    _op.drop_table("file_transfer_logs")
    _op.drop_table("sso_providers")
    _op.drop_table("approval_requests")
    _op.drop_table("rotation_schedules")
    _op.drop_table("vault_secrets")
    _op.drop_table("recording_files")
    _op.drop_table("recording_policies")
    _op.drop_table("alert_history")
    _op.drop_table("alert_rules")
    _op.drop_table("escalation_requests")
    _op.drop_table("command_filters")
