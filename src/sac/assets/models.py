from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Table, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from sac.core.database import Base

if TYPE_CHECKING:
    from sac.auth.models import User
    from sac.vault.models import VaultSecret

server_tags = Table(
    "server_tags",
    Base.metadata,
    Column("server_id", UUID(as_uuid=True), ForeignKey("servers.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", UUID(as_uuid=True), ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
)

user_server_accounts = Table(
    "user_server_accounts",
    Base.metadata,
    Column("user_id", UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("server_account_id", UUID(as_uuid=True), ForeignKey("server_accounts.id", ondelete="CASCADE"), primary_key=True),
)


class ServerGroup(Base):
    __tablename__ = "server_groups"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    parent_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("server_groups.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    children: Mapped[list[ServerGroup]] = relationship("ServerGroup", back_populates="parent")
    parent: Mapped[ServerGroup | None] = relationship("ServerGroup", back_populates="children", remote_side="ServerGroup.id")
    servers: Mapped[list[Server]] = relationship("Server", back_populates="group")


class Tag(Base):
    __tablename__ = "tags"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)

    servers: Mapped[list[Server]] = relationship("Server", secondary=server_tags, back_populates="tags")


class Server(Base):
    __tablename__ = "servers"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    hostname: Mapped[str] = mapped_column(String(255), nullable=False)
    ip_address: Mapped[str] = mapped_column(String(45), nullable=False)
    port: Mapped[int] = mapped_column(Integer, nullable=False)
    os_type: Mapped[str] = mapped_column(String(32), nullable=False)
    protocol: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="unknown", nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    group_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("server_groups.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    group: Mapped[ServerGroup | None] = relationship("ServerGroup", back_populates="servers")
    tags: Mapped[list[Tag]] = relationship("Tag", secondary=server_tags, back_populates="servers", lazy="selectin")
    accounts: Mapped[list[ServerAccount]] = relationship("ServerAccount", back_populates="server", cascade="all, delete-orphan", lazy="selectin")


class ServerAccount(Base):
    __tablename__ = "server_accounts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    server_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("servers.id", ondelete="CASCADE"), nullable=False)
    username: Mapped[str] = mapped_column(String(128), nullable=False)
    auth_type: Mapped[str] = mapped_column(String(16), nullable=False)
    encrypted_credential: Mapped[str] = mapped_column(Text, nullable=True, default="")
    vault_secret_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("vault_secrets.id", ondelete="SET NULL"), nullable=True)
    credential_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    server: Mapped[Server] = relationship("Server", back_populates="accounts")
    users: Mapped[list[User]] = relationship("User", secondary=user_server_accounts)
    vault_secret: Mapped[VaultSecret | None] = relationship("VaultSecret", lazy="selectin")
