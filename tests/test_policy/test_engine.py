import pytest

pytestmark = pytest.mark.unit

import uuid
from unittest.mock import MagicMock

from sac.policy.engine import _matches_conditions


def _make_server(group_id: uuid.UUID | None = None) -> MagicMock:
    server = MagicMock()
    server.id = uuid.uuid4()
    server.group_id = group_id
    return server


def _make_user(role_names: list[str] | None = None) -> MagicMock:
    user = MagicMock()
    user.id = uuid.uuid4()
    roles = []
    for name in (role_names or []):
        r = MagicMock()
        r.name = name
        roles.append(r)
    user.roles = roles
    return user


def test_matches_no_conditions() -> None:
    assert _matches_conditions({}, _make_user(), _make_server(), "10.0.0.1") is True


def test_matches_ip_in_range() -> None:
    assert _matches_conditions({"ip_range": "10.0.0.0/24"}, _make_user(), _make_server(), "10.0.0.5") is True


def test_ip_not_in_range() -> None:
    assert _matches_conditions({"ip_range": "10.0.0.0/24"}, _make_user(), _make_server(), "192.168.1.1") is False


def test_server_group_match() -> None:
    group_id = uuid.uuid4()
    assert _matches_conditions({"server_group_id": str(group_id)}, _make_user(), _make_server(group_id=group_id), "1.2.3.4") is True


def test_server_group_mismatch() -> None:
    assert _matches_conditions({"server_group_id": str(uuid.uuid4())}, _make_user(), _make_server(group_id=uuid.uuid4()), "1.2.3.4") is False


def test_roles_match() -> None:
    user = _make_user(role_names=["operator"])
    assert _matches_conditions({"roles": ["operator", "admin"]}, user, _make_server(), "1.2.3.4") is True


def test_roles_no_match() -> None:
    user = _make_user(role_names=["viewer"])
    assert _matches_conditions({"roles": ["operator"]}, user, _make_server(), "1.2.3.4") is False
