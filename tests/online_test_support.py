from datetime import datetime, timezone
from uuid import uuid4

from db.session import SessionLocal
from models.db_models import StaffUser, Student
from repositories.exam_session_repository import ExamSessionRepository
from utils.security import hash_password


def staff_headers(client, *, role="STAFF", email=None, password="Test staff password!", institution_id="legacy"):
    email = email or f"{uuid4().hex}@test.invalid"
    with SessionLocal() as db:
        if not db.query(StaffUser).filter_by(email=email).first():
            db.add(StaffUser(staff_id=uuid4().hex, name="Test examiner", email=email,
                             role=role, institution_id=institution_id, hashed_password=hash_password(password)))
            db.commit()
    result = client.post("/api/v1/auth/staff/login", json={"email": email, "password": password})
    assert result.status_code == 200, result.text
    return {"Authorization": "Bearer " + result.json()["token"]}


def assign_student(session, roll_number, name, password):
    with SessionLocal() as db:
        repo = ExamSessionRepository(db)
        exam = repo.get_by_code_or_id(session)
        student = db.query(Student).filter_by(roll_number=roll_number, institution_id=exam.institution_id).one_or_none()
        if student is None:
            student = Student(student_id=uuid4().hex, roll_number=roll_number, name=name,
                              institution_id=exam.institution_id, hashed_password=hash_password(password))
            db.add(student)
            db.commit()
        if not repo.get_student_session(exam.session_id, student.student_id):
            repo.enroll_student_in_session(exam.session_id, student.student_id, joined=False)
        return student.student_id


def join_student(client, session, roll_number, name="Test student", password="Test student password!"):
    assign_student(session, roll_number, name, password)
    return client.post("/api/v1/auth/student/login", json={
        "session_id": session, "roll_number": roll_number, "name": name, "password": password,
    })


def telemetry_headers(response):
    assert response.status_code == 200, response.text
    return {"Authorization": "Bearer " + response.json()["token"]}
