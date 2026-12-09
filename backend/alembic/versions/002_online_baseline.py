"""Install the faculty exam schema and preserve legacy data for reconciliation."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect
from sqlalchemy.dialects import postgresql

revision = "002_online_baseline"
down_revision = "001_initial_schema"
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    tables = set(inspect(connection).get_table_names())
    if "exam_sessions" in tables:
        raise RuntimeError("Reconcile the existing online schema before applying this baseline")
    # Preserve the original schema and its rows. New names must avoid collisions
    # with PostgreSQL's existing indexes, so move the older tables to a schema.
    legacy_tables = ("predictions", "events", "sessions", "students", "exams")
    if connection.dialect.name == "postgresql":
        op.execute("CREATE SCHEMA exam_monitoring_legacy")
        for table in legacy_tables:
            op.execute(f"ALTER TABLE {table} SET SCHEMA exam_monitoring_legacy")
    elif connection.dialect.name == "sqlite":
        for table in legacy_tables:
            for index in inspect(connection).get_indexes(table):
                op.drop_index(index["name"], table_name=table)
            op.rename_table(table, f"legacy_{table}")
    else:
        raise RuntimeError("Unsupported database dialect")
    op.create_table('audit_logs',
    sa.Column('log_id', sa.String(length=64), nullable=False),
    sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
    sa.Column('actor_id', sa.String(length=64), nullable=False),
    sa.Column('actor_role', sa.String(length=32), nullable=False),
    sa.Column('action', sa.String(length=64), nullable=False),
    sa.Column('exam_session_id', sa.String(length=64), nullable=True),
    sa.Column('student_id', sa.String(length=64), nullable=True),
    sa.Column('details', postgresql.JSONB(astext_type=sa.Text()).with_variant(sa.JSON(), 'sqlite'), nullable=True),
    sa.PrimaryKeyConstraint('log_id')
    )
    op.create_index(op.f('ix_audit_logs_action'), 'audit_logs', ['action'], unique=False)
    op.create_index(op.f('ix_audit_logs_exam_session_id'), 'audit_logs', ['exam_session_id'], unique=False)
    op.create_index(op.f('ix_audit_logs_student_id'), 'audit_logs', ['student_id'], unique=False)
    op.create_index(op.f('ix_audit_logs_timestamp'), 'audit_logs', ['timestamp'], unique=False)
    op.create_table('staff_users',
    sa.Column('staff_id', sa.String(length=64), nullable=False),
    sa.Column('username', sa.String(length=64), nullable=True),
    sa.Column('name', sa.String(length=255), nullable=False),
    sa.Column('email', sa.String(length=255), nullable=False),
    sa.Column('hashed_password', sa.String(length=255), nullable=False),
    sa.Column('role', sa.String(length=32), nullable=False),
    sa.Column('department', sa.String(length=128), nullable=True),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('last_login', sa.DateTime(timezone=True), nullable=True),
    sa.Column('last_seen', sa.DateTime(timezone=True), nullable=True),
    sa.Column('current_session_name', sa.String(length=255), nullable=True),
    sa.Column('is_online', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('staff_id')
    )
    op.create_index(op.f('ix_staff_users_email'), 'staff_users', ['email'], unique=True)
    op.create_index(op.f('ix_staff_users_username'), 'staff_users', ['username'], unique=True)
    op.create_table('students',
    sa.Column('student_id', sa.String(length=64), nullable=False),
    sa.Column('roll_number', sa.String(length=64), nullable=False),
    sa.Column('name', sa.String(length=255), nullable=False),
    sa.Column('email', sa.String(length=255), nullable=True),
    sa.Column('hashed_password', sa.String(length=255), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('student_id')
    )
    op.create_index(op.f('ix_students_roll_number'), 'students', ['roll_number'], unique=True)
    op.create_table('exam_sessions',
    sa.Column('session_id', sa.String(length=64), nullable=False),
    sa.Column('session_code', sa.String(length=64), nullable=False),
    sa.Column('session_name', sa.String(length=255), nullable=False),
    sa.Column('exam_type', sa.String(length=64), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('exam_question', sa.Text(), nullable=True),
    sa.Column('start_time', sa.DateTime(timezone=True), nullable=False),
    sa.Column('end_time', sa.DateTime(timezone=True), nullable=False),
    sa.Column('timezone', sa.String(length=64), nullable=False),
    sa.Column('status', sa.String(length=32), nullable=False),
    sa.Column('created_by_faculty_id', sa.String(length=64), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('actual_end_time', sa.DateTime(timezone=True), nullable=True),
    sa.Column('ended_by', sa.String(length=64), nullable=True),
    sa.Column('end_reason', sa.String(length=64), nullable=True),
    sa.Column('blocked_applications', postgresql.JSONB(astext_type=sa.Text()).with_variant(sa.JSON(), 'sqlite'), nullable=True),
    sa.Column('blocked_websites', postgresql.JSONB(astext_type=sa.Text()).with_variant(sa.JSON(), 'sqlite'), nullable=True),
    sa.Column('enforcement_mode', sa.String(length=32), nullable=False),
    sa.Column('notify_on_blocked_app', sa.Boolean(), nullable=False),
    sa.Column('notify_on_blocked_website', sa.Boolean(), nullable=False),
    sa.Column('notify_on_exam_ended', sa.Boolean(), nullable=False),
    sa.ForeignKeyConstraint(['created_by_faculty_id'], ['staff_users.staff_id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('session_id')
    )
    op.create_index(op.f('ix_exam_sessions_created_by_faculty_id'), 'exam_sessions', ['created_by_faculty_id'], unique=False)
    op.create_index(op.f('ix_exam_sessions_session_code'), 'exam_sessions', ['session_code'], unique=True)
    op.create_index(op.f('ix_exam_sessions_status'), 'exam_sessions', ['status'], unique=False)
    op.create_table('events',
    sa.Column('event_id', sa.String(length=64), nullable=False),
    sa.Column('exam_session_id', sa.String(length=64), nullable=False),
    sa.Column('student_id', sa.String(length=64), nullable=False),
    sa.Column('monitoring_session_id', sa.String(length=64), nullable=False),
    sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
    sa.Column('event_type', sa.String(length=64), nullable=False),
    sa.Column('source', sa.String(length=64), nullable=False),
    sa.Column('data', postgresql.JSONB(astext_type=sa.Text()).with_variant(sa.JSON(), 'sqlite'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['exam_session_id'], ['exam_sessions.session_id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['student_id'], ['students.student_id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('event_id')
    )
    op.create_index(op.f('ix_events_event_type'), 'events', ['event_type'], unique=False)
    op.create_index(op.f('ix_events_exam_session_id'), 'events', ['exam_session_id'], unique=False)
    op.create_index(op.f('ix_events_monitoring_session_id'), 'events', ['monitoring_session_id'], unique=False)
    op.create_index('ix_events_session_student_ts', 'events', ['exam_session_id', 'student_id', 'timestamp'], unique=False)
    op.create_index(op.f('ix_events_student_id'), 'events', ['student_id'], unique=False)
    op.create_index(op.f('ix_events_timestamp'), 'events', ['timestamp'], unique=False)
    op.create_table('llm_reviews',
    sa.Column('review_id', sa.String(length=64), nullable=False),
    sa.Column('exam_session_id', sa.String(length=64), nullable=False),
    sa.Column('student_id', sa.String(length=64), nullable=False),
    sa.Column('assessment', sa.Text(), nullable=False),
    sa.Column('evidence', postgresql.JSONB(astext_type=sa.Text()).with_variant(sa.JSON(), 'sqlite'), nullable=False),
    sa.Column('alternative_explanations', sa.Text(), nullable=False),
    sa.Column('confidence', sa.Float(), nullable=False),
    sa.Column('uncertainty', sa.Text(), nullable=False),
    sa.Column('recommended_action', sa.String(length=255), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['exam_session_id'], ['exam_sessions.session_id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['student_id'], ['students.student_id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('review_id')
    )
    op.create_index(op.f('ix_llm_reviews_exam_session_id'), 'llm_reviews', ['exam_session_id'], unique=False)
    op.create_index(op.f('ix_llm_reviews_student_id'), 'llm_reviews', ['student_id'], unique=False)
    op.create_table('predictions',
    sa.Column('prediction_id', sa.String(length=64), nullable=False),
    sa.Column('exam_session_id', sa.String(length=64), nullable=False),
    sa.Column('student_id', sa.String(length=64), nullable=False),
    sa.Column('risk_score', sa.Float(), nullable=False),
    sa.Column('risk_level', sa.String(length=32), nullable=False),
    sa.Column('features', postgresql.JSONB(astext_type=sa.Text()).with_variant(sa.JSON(), 'sqlite'), nullable=False),
    sa.Column('explanation', postgresql.JSONB(astext_type=sa.Text()).with_variant(sa.JSON(), 'sqlite'), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['exam_session_id'], ['exam_sessions.session_id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['student_id'], ['students.student_id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('prediction_id')
    )
    op.create_index(op.f('ix_predictions_exam_session_id'), 'predictions', ['exam_session_id'], unique=False)
    op.create_index(op.f('ix_predictions_student_id'), 'predictions', ['student_id'], unique=False)
    op.create_table('student_exam_sessions',
    sa.Column('id', sa.String(length=64), nullable=False),
    sa.Column('exam_session_id', sa.String(length=64), nullable=False),
    sa.Column('student_id', sa.String(length=64), nullable=False),
    sa.Column('monitoring_session_id', sa.String(length=64), nullable=False),
    sa.Column('login_time', sa.DateTime(timezone=True), nullable=False),
    sa.Column('monitoring_status', sa.String(length=32), nullable=False),
    sa.Column('last_heartbeat', sa.DateTime(timezone=True), nullable=True),
    sa.Column('events_count', sa.Integer(), nullable=False),
    sa.Column('risk_score', sa.Float(), nullable=True),
    sa.Column('risk_level', sa.String(length=32), nullable=True),
    sa.Column('ml_predicted_label', sa.String(length=64), nullable=True),
    sa.Column('review_status', sa.String(length=32), nullable=False),
    sa.Column('review_notes', sa.Text(), nullable=True),
    sa.ForeignKeyConstraint(['exam_session_id'], ['exam_sessions.session_id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['student_id'], ['students.student_id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('exam_session_id', 'student_id', name='uq_exam_participation')
    )
    op.create_index(op.f('ix_student_exam_sessions_exam_session_id'), 'student_exam_sessions', ['exam_session_id'], unique=False)
    op.create_index(op.f('ix_student_exam_sessions_monitoring_session_id'), 'student_exam_sessions', ['monitoring_session_id'], unique=True)
    op.create_index(op.f('ix_student_exam_sessions_student_id'), 'student_exam_sessions', ['student_id'], unique=False)


def downgrade():
    raise RuntimeError("Restore a verified pre-upgrade backup to revert the online baseline")
