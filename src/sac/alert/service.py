from __future__ import annotations

import asyncio
import json
import uuid

import aiosmtplib
from email.mime.text import MIMEText
from sqlalchemy import select

from sac.alert.models import AlertHistory, AlertRule
from sac.config import settings
from sac.core.database import async_session

VALID_EVENT_TYPES = {
    "policy_violation",
    "session_force_kill",
    "escalation_request",
    "login_failure_threshold",
    "command_blocked",
    "integrity_violation",
}


async def _send_email(target: str, event_type: str, payload: dict[str, object]) -> None:
    msg = MIMEText(json.dumps(payload, indent=2))
    msg["Subject"] = f"[SAC Alert] {event_type}"
    msg["From"] = settings.smtp_from
    msg["To"] = target
    await aiosmtplib.send(
        msg,
        hostname=settings.smtp_host,
        port=settings.smtp_port,
        username=settings.smtp_username or None,
        password=settings.smtp_password or None,
        use_tls=settings.smtp_tls,
    )


async def _send_webhook(target: str, event_type: str, payload: dict[str, object]) -> None:
    import httpx
    async with httpx.AsyncClient(timeout=10) as client:
        await client.post(target, json={"event_type": event_type, "payload": payload})


async def _dispatch_rule(rule: AlertRule, payload: dict[str, object]) -> tuple[bool, str | None]:
    try:
        if rule.channel == "email":
            await _send_email(rule.target, rule.event_type, payload)
        elif rule.channel == "webhook":
            await _send_webhook(rule.target, rule.event_type, payload)
        return True, None
    except Exception as e:
        return False, str(e)


async def fire_event(event_type: str, payload: dict[str, object]) -> None:
    async with async_session() as db:
        result = await db.execute(
            select(AlertRule).where(
                AlertRule.event_type == event_type,
                AlertRule.is_active == True,  # noqa: E712
            )
        )
        rules = result.scalars().all()
        for rule in rules:
            success, error_message = await _dispatch_rule(rule, payload)
            history = AlertHistory(
                id=uuid.uuid4(),
                rule_id=rule.id,
                event_type=event_type,
                payload=json.dumps(payload),
                success=success,
                error_message=error_message,
            )
            db.add(history)
        await db.commit()


def fire_event_task(event_type: str, payload: dict[str, object]) -> None:
    asyncio.create_task(fire_event(event_type, payload))
