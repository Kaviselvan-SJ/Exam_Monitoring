from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update

from models.db_models import ExamNotification, ExamSessionDB, Institution, Lab
from utils.security import authenticate_staff, visible_exams, visible_labs

REPLAY_WINDOW = timedelta(hours=24)
BATCH_SIZE = 100


def enqueue_notification(db, exam, payload):
    # Allocation holds an institution row lock until commit. A later sequence
    # cannot become visible before an earlier one in the same institution.
    sequence = db.scalar(update(Institution).where(Institution.institution_id == exam.institution_id)
                         .values(notification_sequence=Institution.notification_sequence + 1)
                         .returning(Institution.notification_sequence))
    db.add(ExamNotification(institution_id=exam.institution_id, sequence=sequence,
                            exam_session_id=exam.session_id, payload=payload))


def read_notifications(db, token, session_id, after):
    user = authenticate_staff(token, db)
    visibility = visible_exams(user)
    if session_id and db.scalar(select(ExamSessionDB.session_id).where(
        ExamSessionDB.session_id == session_id, visibility,
    )) is None:
        return None
    scope = (user["role"], *db.scalars(select(Lab.lab_id).where(visible_labs(user)).order_by(Lab.lab_id)))
    latest = db.scalar(select(Institution.notification_sequence).where(
        Institution.institution_id == user["institution_id"],
    ))
    if after is None or after > latest:
        return scope, latest, []
    query = select(ExamNotification).join(ExamSessionDB).where(
        ExamNotification.institution_id == user["institution_id"], visibility,
        ExamNotification.sequence > after, ExamNotification.sequence <= latest,
        ExamNotification.created_at >= datetime.now(timezone.utc) - REPLAY_WINDOW,
    )
    if session_id:
        query = query.where(ExamNotification.exam_session_id == session_id)
    rows = list(db.scalars(query.order_by(ExamNotification.sequence).limit(BATCH_SIZE)))
    cursor = rows[-1].sequence if len(rows) == BATCH_SIZE else latest
    return scope, cursor, [{**row.payload, "cursor": str(row.sequence)} for row in rows]
