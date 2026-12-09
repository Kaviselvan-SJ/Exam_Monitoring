from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from db.session import get_db
from models.db_models import Institution, Lab, LabAssignment, StaffUser
from repositories.exam_session_repository import ExamSessionRepository
from utils.security import get_current_user, require_admin, visible_labs

router = APIRouter(prefix="/labs", tags=["Laboratories"])


class LabRequest(BaseModel):
    name: str = Field(min_length=1, max_length=255)


@router.get("")
def list_labs(db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    institution = db.get(Institution, user["institution_id"])
    labs = list(db.scalars(select(Lab).where(visible_labs(user)).order_by(Lab.name, Lab.lab_id)))
    assignments = {}
    if user["role"] == "ADMIN" and labs:
        rows = db.execute(select(LabAssignment.lab_id, LabAssignment.staff_id)
                          .join(StaffUser).join(Lab)
                          .where(Lab.institution_id == user["institution_id"],
                                 StaffUser.institution_id == user["institution_id"]))
        for lab_id, staff_id in rows:
            assignments.setdefault(lab_id, []).append(staff_id)
    return {"institution_id": institution.institution_id, "institution_name": institution.name,
            "labs": [{"lab_id": lab.lab_id, "name": lab.name,
                      "staff_ids": sorted(assignments.get(lab.lab_id, []))} for lab in labs]}


@router.post("", status_code=201)
def create_lab(req: LabRequest, db: Session = Depends(get_db), user: dict = Depends(require_admin)):
    name = req.name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="A lab name is required")
    lab = Lab(lab_id=uuid4().hex, institution_id=user["institution_id"], name=name)
    db.add(lab)
    ExamSessionRepository(db).log_audit_event(
        user["user_id"], user["role"], "LAB_CREATED", details={"lab_id": lab.lab_id}, commit=False,
    )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="That lab name is already in use") from exc
    return {"lab_id": lab.lab_id, "name": lab.name, "staff_ids": []}


@router.put("/{lab_id}/staff/{staff_id}")
@router.delete("/{lab_id}/staff/{staff_id}")
def set_lab_assignment(lab_id: str, staff_id: str, request: Request,
                       db: Session = Depends(get_db), user: dict = Depends(require_admin)):
    lab = db.scalar(select(Lab).where(Lab.lab_id == lab_id, Lab.institution_id == user["institution_id"])
                    .with_for_update())
    staff = db.scalar(select(StaffUser).where(StaffUser.staff_id == staff_id,
                                             StaffUser.institution_id == user["institution_id"]))
    if lab is None or staff is None:
        raise HTTPException(status_code=404, detail="Lab or staff member not found")
    assigned = request.method == "PUT"
    existing = db.get(LabAssignment, (lab_id, staff_id))
    if assigned and existing is None:
        db.add(LabAssignment(lab_id=lab_id, staff_id=staff_id))
    elif not assigned and existing is not None:
        db.delete(existing)
    else:
        return {"assigned": assigned}
    ExamSessionRepository(db).log_audit_event(
        user["user_id"], user["role"], "LAB_STAFF_ASSIGNED" if assigned else "LAB_STAFF_REMOVED",
        details={"lab_id": lab_id, "staff_id": staff_id}, commit=False,
    )
    db.commit()
    return {"assigned": assigned}
