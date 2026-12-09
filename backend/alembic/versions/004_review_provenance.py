"""Permit review assessments without a reported confidence."""
from alembic import op
import sqlalchemy as sa

revision = "004_review_provenance"
down_revision = "003_online_capture"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("llm_reviews") as batch:
        batch.alter_column("confidence", existing_type=sa.Float(), nullable=True)


def downgrade():
    op.execute("UPDATE llm_reviews SET confidence = 0 WHERE confidence IS NULL")
    with op.batch_alter_table("llm_reviews") as batch:
        batch.alter_column("confidence", existing_type=sa.Float(), nullable=False)
