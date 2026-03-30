from __future__ import annotations

import asyncio
import io
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from openpyxl import Workbook  # type: ignore[import-untyped]
from reportlab.lib.pagesizes import A4  # type: ignore[import-untyped]
from reportlab.lib.styles import getSampleStyleSheet  # type: ignore[import-untyped]
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle  # type: ignore[import-untyped]
from sqlalchemy import func, select

from sac.audit.models import AccessLog, CommandLog
from sac.core.database import async_session
from sac.config import settings


_REPORT_DIR = Path(settings.recording_storage_path).parent / "reports"


def _ensure_report_dir() -> Path:
    _REPORT_DIR.mkdir(parents=True, exist_ok=True)
    return _REPORT_DIR


async def _gather_stats(start: datetime, end: datetime) -> dict[str, Any]:
    async with async_session() as db:
        total_access = await db.scalar(
            select(func.count(AccessLog.id)).where(
                AccessLog.timestamp >= start, AccessLog.timestamp < end
            )
        )
        successful_logins = await db.scalar(
            select(func.count(AccessLog.id)).where(
                AccessLog.timestamp >= start,
                AccessLog.timestamp < end,
                AccessLog.action == "login",
                AccessLog.result == "success",
            )
        )
        failed_logins = await db.scalar(
            select(func.count(AccessLog.id)).where(
                AccessLog.timestamp >= start,
                AccessLog.timestamp < end,
                AccessLog.action == "login",
                AccessLog.result == "failure",
            )
        )
        total_commands = await db.scalar(
            select(func.count(CommandLog.id)).where(
                CommandLog.timestamp >= start, CommandLog.timestamp < end
            )
        )
        recent_access = await db.execute(
            select(AccessLog)
            .where(AccessLog.timestamp >= start, AccessLog.timestamp < end)
            .order_by(AccessLog.timestamp.desc())
            .limit(50)
        )
        access_rows = recent_access.scalars().all()

    return {
        "total_access": total_access or 0,
        "successful_logins": successful_logins or 0,
        "failed_logins": failed_logins or 0,
        "total_commands": total_commands or 0,
        "access_rows": access_rows,
    }


def _build_pdf(stats: dict[str, Any], report_type: str, start: datetime, end: datetime) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph(f"SAC Audit Report — {report_type.capitalize()}", styles["Title"]))
    story.append(Paragraph(f"Period: {start.date()} to {end.date()}", styles["Normal"]))
    story.append(Spacer(1, 12))

    summary_data = [
        ["Metric", "Value"],
        ["Total Access Events", str(stats["total_access"])],
        ["Successful Logins", str(stats["successful_logins"])],
        ["Failed Logins", str(stats["failed_logins"])],
        ["Total Commands", str(stats["total_commands"])],
    ]
    t = Table(summary_data, colWidths=[200, 100])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), (0.7, 0.7, 0.9)),
        ("GRID", (0, 0), (-1, -1), 0.5, (0.5, 0.5, 0.5)),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ]))
    story.append(t)
    story.append(Spacer(1, 12))

    story.append(Paragraph("Recent Access Events (up to 50)", styles["Heading2"]))
    access_data = [["Timestamp", "Action", "Result", "IP"]]
    for row in stats["access_rows"]:
        access_data.append([
            str(row.timestamp)[:19] if row.timestamp else "",
            row.action,
            row.result,
            row.ip_address or "",
        ])
    if len(access_data) > 1:
        at = Table(access_data, colWidths=[130, 100, 80, 100])
        at.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), (0.7, 0.7, 0.9)),
            ("GRID", (0, 0), (-1, -1), 0.3, (0.7, 0.7, 0.7)),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
        ]))
        story.append(at)

    doc.build(story)
    return buf.getvalue()


def _build_excel(stats: dict[str, Any], report_type: str, start: datetime, end: datetime) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"
    ws.append(["SAC Audit Report", report_type.capitalize()])
    ws.append(["Period", f"{start.date()} to {end.date()}"])
    ws.append([])
    ws.append(["Metric", "Value"])
    ws.append(["Total Access Events", stats["total_access"]])
    ws.append(["Successful Logins", stats["successful_logins"]])
    ws.append(["Failed Logins", stats["failed_logins"]])
    ws.append(["Total Commands", stats["total_commands"]])
    ws2 = wb.create_sheet("Access Events")
    ws2.append(["Timestamp", "Action", "Result", "IP", "User Agent"])
    for row in stats["access_rows"]:
        ws2.append([
            str(row.timestamp)[:19] if row.timestamp else "",
            row.action,
            row.result,
            row.ip_address or "",
            row.user_agent or "",
        ])

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


class AuditReport:
    def __init__(self, report_id: uuid.UUID, report_type: str, format: str, path: Path, generated_at: datetime):
        self.id = report_id
        self.report_type = report_type
        self.format = format
        self.path = path
        self.generated_at = generated_at


_reports: dict[uuid.UUID, AuditReport] = {}


async def generate_report(report_type: str = "monthly", format: str = "pdf") -> AuditReport:
    now = datetime.now(timezone.utc)
    if report_type == "daily":
        start = now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)
        end = start + timedelta(days=1)
    elif report_type == "weekly":
        start = (now - timedelta(days=now.weekday() + 7)).replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=7)
    else:
        first_of_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        start = (first_of_month - timedelta(days=1)).replace(day=1)
        end = first_of_month

    stats = await _gather_stats(start, end)
    report_id = uuid.uuid4()
    report_dir = _ensure_report_dir()

    if format == "excel":
        data = _build_excel(stats, report_type, start, end)
        path = report_dir / f"{report_id}.xlsx"
    else:
        data = _build_pdf(stats, report_type, start, end)
        path = report_dir / f"{report_id}.pdf"

    path.write_bytes(data)
    report = AuditReport(report_id, report_type, format, path, now)
    _reports[report_id] = report
    return report


async def run_report_scheduler() -> None:
    while True:
        now = datetime.now(timezone.utc)
        await asyncio.sleep(3600 - (now.second + now.minute * 60) % 3600)
        now = datetime.now(timezone.utc)
        if now.hour == 1:
            await generate_report("daily", "pdf")
        if now.weekday() == 0 and now.hour == 2:
            await generate_report("weekly", "pdf")
        if now.day == 1 and now.hour == 3:
            await generate_report("monthly", "pdf")


def list_reports() -> list[AuditReport]:
    return sorted(_reports.values(), key=lambda r: r.generated_at, reverse=True)


def get_report(report_id: uuid.UUID) -> AuditReport | None:
    return _reports.get(report_id)
