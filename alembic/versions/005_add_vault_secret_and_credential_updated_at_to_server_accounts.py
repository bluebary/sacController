from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision: str = "005"
down_revision: Union[str, None] = "004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "server_accounts",
        sa.Column(
            "vault_secret_id",
            UUID(as_uuid=True),
            sa.ForeignKey("vault_secrets.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.add_column(
        "server_accounts",
        sa.Column("credential_updated_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.alter_column("server_accounts", "encrypted_credential", nullable=True)


def downgrade() -> None:
    op.alter_column("server_accounts", "encrypted_credential", nullable=False)
    op.drop_column("server_accounts", "credential_updated_at")
    op.drop_column("server_accounts", "vault_secret_id")
