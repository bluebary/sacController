"""
Append-only enforcement tests.

These tests verify that the PostgreSQL triggers preventing UPDATE/DELETE
on audit log tables are properly defined in the migration. The actual
trigger behavior requires a live database and is validated via integration tests.
"""
import pytest

pytestmark = pytest.mark.unit

from sac.audit.models import AccessLog, CommandLog


def test_access_log_table_name() -> None:
    assert AccessLog.__tablename__ == "access_logs"


def test_command_log_table_name() -> None:
    assert CommandLog.__tablename__ == "command_logs"


def test_migration_contains_trigger() -> None:
    import importlib.util
    import pathlib

    migration_path = (
        pathlib.Path(__file__).parent.parent.parent
        / "alembic/versions/002_add_audit_tables.py"
    )
    spec = importlib.util.spec_from_file_location("migration_002", migration_path)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    source = migration_path.read_text()
    assert "prevent_modify_audit_log" in source
    assert "access_logs_no_modify" in source
    assert "command_logs_no_modify" in source
    assert "RAISE EXCEPTION" in source
