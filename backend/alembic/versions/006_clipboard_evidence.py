"""Add exam-level opt-in for clipboard text evidence."""
from alembic import op
import sqlalchemy as sa

revision = "006_clipboard_evidence"
down_revision = "005_institutions_labs"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("exam_sessions", sa.Column(
        "capture_clipboard_text", sa.Boolean(), nullable=False, server_default=sa.false(),
    ))


def downgrade():
    with op.batch_alter_table("exam_sessions") as batch:
        batch.drop_column("capture_clipboard_text")
