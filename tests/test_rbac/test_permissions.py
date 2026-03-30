import pytest

pytestmark = pytest.mark.unit

import uuid
from unittest.mock import MagicMock

from sac.rbac.service import check_permission


def _make_role(name: str, perms: list[MagicMock]) -> MagicMock:
    role = MagicMock()
    role.id = uuid.uuid4()
    role.name = name
    role.permissions = perms
    return role


def _make_perm(resource_type: str, action: str, resource_id: str | None = None) -> MagicMock:
    perm = MagicMock()
    perm.id = uuid.uuid4()
    perm.resource_type = resource_type
    perm.resource_id = resource_id
    perm.action = action
    return perm


def test_check_permission_exact_match() -> None:
    perm = _make_perm("server", "read")
    role = _make_role("operator", [perm])
    assert check_permission(uuid.uuid4(), "server", None, "read", [role]) is True


def test_check_permission_wildcard_resource() -> None:
    perm = _make_perm("*", "*")
    role = _make_role("super_admin", [perm])
    assert check_permission(uuid.uuid4(), "server", None, "write", [role]) is True


def test_check_permission_denied() -> None:
    perm = _make_perm("server", "read")
    role = _make_role("operator", [perm])
    assert check_permission(uuid.uuid4(), "server", None, "write", [role]) is False


def test_check_permission_no_roles() -> None:
    assert check_permission(uuid.uuid4(), "server", None, "read", []) is False


def test_check_permission_resource_id_match() -> None:
    server_id = str(uuid.uuid4())
    perm = _make_perm("server", "connect", resource_id=server_id)
    role = _make_role("operator", [perm])
    assert check_permission(uuid.uuid4(), "server", server_id, "connect", [role]) is True


def test_check_permission_resource_id_mismatch() -> None:
    perm = _make_perm("server", "connect", resource_id=str(uuid.uuid4()))
    role = _make_role("operator", [perm])
    assert check_permission(uuid.uuid4(), "server", str(uuid.uuid4()), "connect", [role]) is False
