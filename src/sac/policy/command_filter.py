from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sac.policy.models import CommandFilter

DANGEROUS_PATTERNS: list[tuple[str, str]] = [
    (r"rm\s+-[rRf]+\s*/", "block"),
    (r"dd\s+if=", "block"),
    (r"mkfs\b", "block"),
    (r"\bshutdown\b", "block"),
    (r"\breboot\b", "block"),
    (r"\bhalt\b", "block"),
    (r"\binit\s+0\b", "block"),
]

FilterAction = Literal["allow", "block", "warn"]


@dataclass
class FilterResult:
    action: FilterAction
    matched_pattern: str | None = None
    filter_id: uuid.UUID | None = None


async def evaluate_command(
    command: str,
    db: AsyncSession,
    session_id: str,
) -> FilterResult:
    result = await db.execute(
        select(CommandFilter)
        .where(CommandFilter.is_active == True)  # noqa: E712
    )
    filters = list(result.scalars().all())

    for f in filters:
        try:
            if re.search(f.pattern, command, re.IGNORECASE):
                if f.filter_type == "blacklist":
                    action: FilterAction = "block" if f.action == "block" else "warn"
                    return FilterResult(action=action, matched_pattern=f.pattern, filter_id=f.id)
        except re.error:
            continue

    return FilterResult(action="allow")


async def seed_dangerous_filters(db: AsyncSession) -> None:
    existing = await db.execute(select(CommandFilter))
    if existing.scalars().first() is not None:
        return
    for pattern, action in DANGEROUS_PATTERNS:
        db.add(CommandFilter(
            pattern=pattern,
            filter_type="blacklist",
            action=action,
            is_active=True,
        ))
    await db.commit()
