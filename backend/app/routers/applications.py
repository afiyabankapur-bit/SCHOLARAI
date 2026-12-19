from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.database import get_db
from app.db.models import ActivityLog, Application, Scholarship, User
from app.schemas import ApplicationCreateRequest, ApplicationUpdateRequest

router = APIRouter(prefix="/api/applications", tags=["Application Tracker"])


def _serialize_app(app_row: Application, sch: Scholarship | None) -> dict:
    return {
        "id": app_row.id,
        "scholarship_id": app_row.scholarship_id,
        "scholarship_name": sch.name if sch else "Unknown Scholarship",
        "deadline": sch.last_date if sch else "",
        "official_link": sch.official_link if sch else "",
        "status": app_row.status,
        "application_date": app_row.application_date,
        "application_reference": app_row.application_reference or "",
        "notes": app_row.notes or "",
        "updated_at": app_row.updated_at.isoformat(),
    }


@router.get("")
def list_applications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Application)
        .filter(Application.user_id == current_user.id)
        .order_by(Application.updated_at.desc())
        .all()
    )
    sch_map = {s.id: s for s in db.query(Scholarship).all()}
    return {"items": [_serialize_app(r, sch_map.get(r.scholarship_id)) for r in rows]}


@router.post("")
def create_or_update_application(
    payload: ApplicationCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sch = db.query(Scholarship).filter(Scholarship.id == payload.scholarship_id).first()
    if not sch:
        raise HTTPException(status_code=404, detail="Scholarship not found.")

    existing = (
        db.query(Application)
        .filter(
            Application.user_id == current_user.id,
            Application.scholarship_id == payload.scholarship_id,
        )
        .first()
    )
    if existing:
        existing.status = payload.status
        existing.application_date = payload.application_date or existing.application_date
        existing.application_reference = payload.application_reference or existing.application_reference
        existing.notes = payload.notes or existing.notes
        row = existing
    else:
        row = Application(
            user_id=current_user.id,
            scholarship_id=payload.scholarship_id,
            status=payload.status,
            application_date=payload.application_date,
            application_reference=payload.application_reference,
            notes=payload.notes,
        )
        db.add(row)

    db.add(
        ActivityLog(
            user_id=current_user.id,
            action="APPLICATION_TRACKED",
            details=f"{current_user.email} updated {sch.name} -> {payload.status}",
        )
    )
    db.commit()
    db.refresh(row)
    return _serialize_app(row, sch)


@router.put("/{app_id}")
def update_application(
    app_id: int,
    payload: ApplicationUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(Application)
        .filter(Application.id == app_id, Application.user_id == current_user.id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Application record not found.")

    row.status = payload.status
    row.application_date = payload.application_date
    row.application_reference = payload.application_reference
    row.notes = payload.notes
    db.commit()
    db.refresh(row)

    sch = db.query(Scholarship).filter(Scholarship.id == row.scholarship_id).first()
    return _serialize_app(row, sch)


@router.delete("/{app_id}")
def delete_application(
    app_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(Application)
        .filter(Application.id == app_id, Application.user_id == current_user.id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Application record not found.")
    db.delete(row)
    db.commit()
    return {"deleted": True}
