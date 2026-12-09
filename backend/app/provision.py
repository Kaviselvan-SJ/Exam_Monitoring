"""Provision an account or assign a roster member from a trusted console."""
import argparse
from getpass import getpass
from uuid import uuid4

from sqlalchemy import delete, select
from datetime import datetime, timedelta, timezone

from db.session import SessionLocal
from models.db_models import StaffUser, Student, Institution, ExamNotification, LEGACY_INSTITUTION
from repositories.exam_session_repository import ExamSessionRepository
from utils.security import hash_password


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    institution = commands.add_parser("institution")
    institution.add_argument("institution_id")
    institution.add_argument("name")
    commands.add_parser("prune-notifications")
    admin = commands.add_parser("admin")
    admin.add_argument("email")
    admin.add_argument("name")
    admin.add_argument("--institution", default=LEGACY_INSTITUTION)
    student = commands.add_parser("student")
    student.add_argument("roll_number")
    student.add_argument("name")
    student.add_argument("--institution", default=LEGACY_INSTITUTION)
    assignment = commands.add_parser("assign")
    assignment.add_argument("exam")
    assignment.add_argument("roll_number")
    arguments = parser.parse_args()

    with SessionLocal() as db:
        if arguments.command == "prune-notifications":
            result = db.execute(delete(ExamNotification).where(
                ExamNotification.created_at < datetime.now(timezone.utc) - timedelta(hours=24)
            ))
            db.commit()
            print(f"Removed {result.rowcount} expired notifications")
            return
        if arguments.command == "institution":
            identifier = arguments.institution_id.strip().lower()
            name = arguments.name.strip()
            if not identifier or len(identifier) > 64 or not name or len(name) > 255:
                parser.error("Provide an institution ID and name within their supported lengths")
            if db.get(Institution, identifier):
                parser.error("Institution ID already exists")
            db.add(Institution(institution_id=identifier, name=name))
            db.commit()
            return
        if arguments.command == "assign":
            repo = ExamSessionRepository(db)
            exam = repo.get_by_code_or_id(arguments.exam)
            member = (db.scalar(select(Student).filter_by(roll_number=arguments.roll_number,
                                                         institution_id=exam.institution_id)) if exam else None)
            if member is None:
                parser.error("Exam and student must already exist")
            if not repo.get_student_session(exam.session_id, member.student_id):
                repo.enroll_student_in_session(exam.session_id, member.student_id, joined=False)
            return
        if not db.get(Institution, arguments.institution):
            parser.error("Institution does not exist")
        password = getpass("Password: ")
        if len(password) < 12:
            parser.error("Use a password of at least 12 characters")
        if arguments.command == "admin":
            email = arguments.email.lower()
            if db.scalar(select(StaffUser).filter_by(email=email)):
                parser.error("Staff email already exists")
            db.add(StaffUser(staff_id=uuid4().hex, email=email, name=arguments.name,
                             role="ADMIN", institution_id=arguments.institution, hashed_password=hash_password(password)))
        else:
            member = db.scalar(select(Student).filter_by(roll_number=arguments.roll_number, institution_id=arguments.institution))
            if member is None:
                member = Student(student_id=uuid4().hex, roll_number=arguments.roll_number,
                                 name=arguments.name, institution_id=arguments.institution)
                db.add(member)
            member.hashed_password = hash_password(password)
        db.commit()


if __name__ == "__main__":
    main()
