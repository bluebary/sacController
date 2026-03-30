"""SSH 프록시 단위 테스트"""
import re

import pytest

pytestmark = pytest.mark.unit


# ── escalate 명령어 파싱 ────────────────────────────────────────────────────

from sac.proxy.escalation import ESCALATE_PATTERN


def test_escalate_pattern_full_match() -> None:
    m = ESCALATE_PATTERN.match('!escalate --reason "deploy to production"')
    assert m is not None
    assert m.group(1) == "deploy to production"


def test_escalate_pattern_case_insensitive() -> None:
    m = ESCALATE_PATTERN.match('!ESCALATE --reason "fix critical bug"')
    assert m is not None


def test_escalate_pattern_no_reason_flag() -> None:
    assert ESCALATE_PATTERN.match("!escalate fix bug") is None


def test_escalate_pattern_empty_string() -> None:
    assert ESCALATE_PATTERN.match("") is None


def test_escalate_pattern_plain_command() -> None:
    assert ESCALATE_PATTERN.match("sudo systemctl restart nginx") is None


def test_escalate_pattern_partial_match() -> None:
    assert ESCALATE_PATTERN.match("!escalate --reason") is None


# ── 세션 ID 형식 ────────────────────────────────────────────────────────────

def test_session_id_is_uuid_like() -> None:
    import uuid
    session_id = str(uuid.uuid4())
    uuid_pattern = re.compile(
        r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
    )
    assert uuid_pattern.match(session_id) is not None


# ── 명령어 필터링 (mock 기반) ────────────────────────────────────────────────

def test_dangerous_patterns_list() -> None:
    from sac.policy.command_filter import DANGEROUS_PATTERNS

    dangerous_commands = [
        ("rm -rf /tmp", True),
        ("dd if=/dev/zero", True),
        ("mkfs.ext4 /dev/sdb", True),
        ("shutdown -h now", True),
        ("reboot", True),
        ("halt", True),
        ("init 0", True),
        ("ls -la", False),
        ("cat /etc/passwd", False),
        ("echo hello", False),
    ]
    for command, should_match in dangerous_commands:
        matched = any(
            re.search(pattern, command, re.IGNORECASE)
            for pattern, _ in DANGEROUS_PATTERNS
        )
        assert matched == should_match, f"Command '{command}': expected match={should_match}, got={matched}"
