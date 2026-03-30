from __future__ import annotations

import json
import os
import sys

import click
import httpx


def _get_api_base() -> str:
    return os.environ.get("SAC_API_URL", "http://localhost:8000")


def _get_token() -> str:
    token = os.environ.get("SAC_API_TOKEN", "")
    if not token:
        click.echo("Error: SAC_API_TOKEN environment variable not set.", err=True)
        sys.exit(1)
    return token


def _headers() -> dict[str, str]:
    return {"Authorization": f"Bearer {_get_token()}"}


@click.group()
def cli() -> None:
    """sac-cli — SAC command-line interface."""


@cli.group()
def escalate() -> None:
    """Manage privilege escalation requests."""


@escalate.command("list")
@click.option("--status", "status_filter", default="pending", show_default=True, help="Filter by status")
def escalate_list(status_filter: str) -> None:
    """List escalation requests."""
    url = f"{_get_api_base()}/api/approvals"
    resp = httpx.get(url, headers=_headers(), params={"status": status_filter})
    if resp.status_code != 200:
        click.echo(f"Error {resp.status_code}: {resp.text}", err=True)
        sys.exit(1)
    requests = resp.json()
    if not requests:
        click.echo("No requests found.")
        return
    for req in requests:
        click.echo(
            f"[{req['status'].upper()}] {req['id']} | {req['request_type']} | "
            f"{req['target_resource']} | {req['reason']} | {req['created_at']}"
        )


@escalate.command("approve")
@click.option("--request-id", required=True, help="Approval request ID")
@click.option("--reason", required=True, help="Approval reason")
@click.option("--duration", default=60, show_default=True, help="Duration in minutes")
def escalate_approve(request_id: str, reason: str, duration: int) -> None:
    """Approve an escalation request."""
    url = f"{_get_api_base()}/api/approvals/{request_id}/approve"
    resp = httpx.post(url, headers=_headers(), json={"approver_reason": reason, "duration_minutes": duration})
    if resp.status_code != 200:
        click.echo(f"Error {resp.status_code}: {resp.text}", err=True)
        sys.exit(1)
    req = resp.json()
    click.echo(f"Approved: {req['id']} | expires_at: {req.get('expires_at')}")


@escalate.command("deny")
@click.option("--request-id", required=True, help="Approval request ID")
@click.option("--reason", required=True, help="Denial reason")
def escalate_deny(request_id: str, reason: str) -> None:
    """Deny an escalation request."""
    url = f"{_get_api_base()}/api/approvals/{request_id}/deny"
    resp = httpx.post(url, headers=_headers(), json={"approver_reason": reason})
    if resp.status_code != 200:
        click.echo(f"Error {resp.status_code}: {resp.text}", err=True)
        sys.exit(1)
    req = resp.json()
    click.echo(f"Denied: {req['id']}")


if __name__ == "__main__":
    cli()
