import ipaddress
import json
import uuid
from datetime import datetime, time

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sac.auth.models import User
from sac.assets.models import Server
from sac.policy.models import Policy


async def evaluate(
    db: AsyncSession,
    user: User,
    server: Server,
    client_ip: str,
) -> bool:
    result = await db.execute(
        select(Policy)
        .where(Policy.is_active == True)  # noqa: E712
        .order_by(Policy.priority.desc())
    )
    policies = result.scalars().all()

    for policy in policies:
        try:
            conditions: dict[str, object] = json.loads(policy.conditions)
        except (json.JSONDecodeError, TypeError):
            continue

        if not _matches_conditions(conditions, user, server, client_ip):
            continue

        if policy.effect == "deny":
            return False
        if policy.effect == "allow":
            return True

    return True


def _matches_conditions(
    conditions: dict[str, object],
    user: User,
    server: Server,
    client_ip: str,
) -> bool:
    ip_range = conditions.get("ip_range")
    if ip_range is not None:
        try:
            network = ipaddress.ip_network(str(ip_range), strict=False)
            if ipaddress.ip_address(client_ip) not in network:
                return False
        except ValueError:
            return False

    server_group_id = conditions.get("server_group_id")
    if server_group_id is not None:
        if server.group_id is None or str(server.group_id) != str(server_group_id):
            return False

    user_role_names = conditions.get("roles")
    if user_role_names is not None and isinstance(user_role_names, list):
        user_roles = {r.name for r in user.roles}
        if not user_roles.intersection(user_role_names):
            return False

    time_ranges = conditions.get("time_ranges")
    if time_ranges is not None and isinstance(time_ranges, list):
        if not _matches_time_ranges(time_ranges):
            return False

    return True


def _matches_time_ranges(time_ranges: list[object]) -> bool:
    now = datetime.utcnow()
    current_weekday = now.isoweekday()  # 1=Mon ... 7=Sun
    current_time = now.time()
    for tr in time_ranges:
        if not isinstance(tr, dict):
            continue
        days = tr.get("days")
        start_str = tr.get("start")
        end_str = tr.get("end")
        if days is not None and isinstance(days, list):
            if current_weekday not in days:
                continue
        try:
            start = time.fromisoformat(str(start_str)) if start_str else time.min
            end = time.fromisoformat(str(end_str)) if end_str else time.max
        except ValueError:
            continue
        if start <= current_time <= end:
            return True
    return False
