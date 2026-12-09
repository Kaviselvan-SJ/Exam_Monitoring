"""Track online source health and participation submission."""
from alembic import op
import sqlalchemy as sa

revision = "003_online_capture"
down_revision = "002_online_baseline"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("student_exam_sessions", sa.Column("submitted_at", sa.DateTime(timezone=True)))
    op.add_column("student_exam_sessions", sa.Column("browser_last_seen", sa.DateTime(timezone=True)))
    op.add_column("student_exam_sessions", sa.Column("capture_health", sa.JSON()))


def downgrade():
    for column in ("capture_health", "browser_last_seen", "submitted_at"):
        op.drop_column("student_exam_sessions", column)
