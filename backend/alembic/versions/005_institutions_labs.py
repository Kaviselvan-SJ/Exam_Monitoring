"""Backfill institution ownership and add lab assignments and committed alerts."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "005_institutions_labs"
down_revision = "004_review_provenance"
branch_labels = None
depends_on = None


def upgrade():
    institutions = op.create_table(
        "institutions",
        sa.Column("institution_id", sa.String(64), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("notification_sequence", sa.BigInteger(), nullable=False, server_default="0"),
    )
    op.bulk_insert(institutions, [{"institution_id": "legacy", "name": "Existing institution"}])
    op.create_table(
        "labs",
        sa.Column("lab_id", sa.String(64), primary_key=True),
        sa.Column("institution_id", sa.String(64), sa.ForeignKey("institutions.institution_id"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.UniqueConstraint("institution_id", "name", name="uq_lab_institution_name"),
    )
    op.create_index("ix_labs_institution_id", "labs", ["institution_id"])
    for table in ("staff_users", "students", "exam_sessions"):
        with op.batch_alter_table(table) as batch:
            batch.add_column(sa.Column("institution_id", sa.String(64), nullable=False, server_default="legacy"))
            batch.create_foreign_key(f"fk_{table}_institution", "institutions", ["institution_id"], ["institution_id"])
            batch.create_index(f"ix_{table}_institution_id", ["institution_id"])
            if table == "students":
                batch.drop_index("ix_students_roll_number")
                batch.create_unique_constraint("uq_student_institution_roll", ["institution_id", "roll_number"])
            if table == "exam_sessions":
                batch.add_column(sa.Column("lab_id", sa.String(64), nullable=True))
                batch.create_foreign_key("fk_exam_sessions_lab", "labs", ["lab_id"], ["lab_id"])
                batch.create_index("ix_exam_sessions_lab_id", ["lab_id"])
    op.create_index("ix_exam_sessions_institution_start", "exam_sessions", ["institution_id", "start_time", "session_id"])
    op.create_index("ix_exam_sessions_lab_start", "exam_sessions", ["lab_id", "start_time", "session_id"])
    op.create_table(
        "lab_assignments",
        sa.Column("lab_id", sa.String(64), sa.ForeignKey("labs.lab_id", ondelete="CASCADE"), primary_key=True),
        sa.Column("staff_id", sa.String(64), sa.ForeignKey("staff_users.staff_id", ondelete="CASCADE"), primary_key=True),
    )
    op.create_index("ix_lab_assignments_staff_id", "lab_assignments", ["staff_id"])
    op.create_table(
        "exam_notifications",
        sa.Column("institution_id", sa.String(64), sa.ForeignKey("institutions.institution_id"), primary_key=True),
        sa.Column("sequence", sa.BigInteger(), primary_key=True),
        sa.Column("exam_session_id", sa.String(64), sa.ForeignKey("exam_sessions.session_id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("payload", sa.JSON().with_variant(postgresql.JSONB(), "postgresql"), nullable=False),
    )
    op.create_index("ix_exam_notifications_scope_sequence", "exam_notifications", ["exam_session_id", "sequence"])
    op.create_index("ix_exam_notifications_created", "exam_notifications", ["created_at"])


def downgrade():
    raise RuntimeError("Restore the pre-upgrade backup to preserve institution isolation")
