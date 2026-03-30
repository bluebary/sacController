"""T3-8: 시간 기반 접근제어 정책 엔진 테스트"""
from datetime import datetime, time
from unittest.mock import MagicMock, patch

import pytest

from sac.policy.engine import _matches_time_ranges


def test_time_range_within_allows() -> None:
    now = datetime(2026, 3, 27, 10, 0, 0)  # 금요일 10:00, weekday=5
    time_ranges = [{"days": [5], "start": "09:00", "end": "18:00"}]
    with patch("sac.policy.engine.datetime") as mock_dt:
        mock_dt.utcnow.return_value = now
        result = _matches_time_ranges(time_ranges)
    assert result is True


def test_time_range_outside_denies() -> None:
    now = datetime(2026, 3, 27, 20, 0, 0)  # 금요일 20:00, 범위 외
    time_ranges = [{"days": [5], "start": "09:00", "end": "18:00"}]
    with patch("sac.policy.engine.datetime") as mock_dt:
        mock_dt.utcnow.return_value = now
        result = _matches_time_ranges(time_ranges)
    assert result is False


def test_weekday_condition_denied_on_wrong_day() -> None:
    now = datetime(2026, 3, 28, 10, 0, 0)  # 토요일(isoweekday=6), 허용일 아님
    time_ranges = [{"days": [1, 2, 3, 4, 5], "start": "09:00", "end": "18:00"}]
    with patch("sac.policy.engine.datetime") as mock_dt:
        mock_dt.utcnow.return_value = now
        result = _matches_time_ranges(time_ranges)
    assert result is False


def test_no_days_condition_matches_any_day() -> None:
    now = datetime(2026, 3, 28, 10, 0, 0)  # 토요일
    time_ranges = [{"start": "09:00", "end": "18:00"}]
    with patch("sac.policy.engine.datetime") as mock_dt:
        mock_dt.utcnow.return_value = now
        result = _matches_time_ranges(time_ranges)
    assert result is True


def test_empty_time_ranges_denies() -> None:
    result = _matches_time_ranges([])
    assert result is False


def test_multiple_ranges_any_match_allows() -> None:
    now = datetime(2026, 3, 28, 10, 0, 0)  # 토요일 10:00, isoweekday=6
    time_ranges = [
        {"days": [1, 2, 3, 4, 5], "start": "09:00", "end": "18:00"},  # 평일만
        {"days": [6, 7], "start": "10:00", "end": "16:00"},             # 주말
    ]
    with patch("sac.policy.engine.datetime") as mock_dt:
        mock_dt.utcnow.return_value = now
        result = _matches_time_ranges(time_ranges)
    assert result is True
