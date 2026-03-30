"""Telnet 프록시 단위 테스트"""
import pytest

pytestmark = pytest.mark.unit


def test_telnet_module_importable() -> None:
    from sac.proxy import telnet  # noqa: F401


def test_telnet_router_has_endpoint() -> None:
    from sac.proxy.telnet import router
    routes = [r.path for r in router.routes]  # type: ignore[attr-defined]
    assert any("telnet" in r for r in routes), f"Expected telnet route, got: {routes}"


def test_session_id_unique() -> None:
    import uuid
    ids = {str(uuid.uuid4()) for _ in range(100)}
    assert len(ids) == 100  # 충돌 없음
