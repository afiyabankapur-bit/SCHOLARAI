from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.database import get_db
from app.db.integrity import ensure_index
from app.db.models import ActivityLog, Application, Scholarship, User, application_identity, utc_now
from app.schemas import ApplicationCreateRequest, ApplicationUpdateRequest

router = APIRouter(prefix="/api/applications", tags=["Application Tracker"])


# Students can import an external application at any stage. Once tracked, only
# explicit edits may change details, and final outcomes cannot be reversed.
NEXT = {
    "Not Applied": ["Application Started", "Submitted"],
    "Application Started": ["Submitted"],
    "Submitted": ["Under Review", "Approved", "Rejected"],
    "Under Review": ["Approved", "Rejected"],
    "Approved": [],
    "Rejected": [],
}


def ensure_application_index(engine):
    ensure_index(engine, application_identity)


def _serialize_app(app_row: Application, sch: Scholarship | None) -> dict:
    return {
        "id": app_row.id,
        "scholarship_id": app_row.scholarship_id,
        "scholarship_name": sch.name if sch else "Unknown Scholarship",
        "deadline": sch.last_date if sch else "",
        "official_link": sch.official_link if sch else "",
        "status": app_row.status,
        "next_statuses": NEXT.get(app_row.status, []),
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


def _apply_edit(db, row, sch, payload, *, tracking=False):
    # Legacy clients use POST both for tracking and for forward progress.
    # Repeated Track clicks and same-stage POST retries must never replace notes.
    if tracking and payload.status in ("Application Started", row.status):
        return _serialize_app(row, sch)
    if payload.status != row.status and payload.status not in NEXT.get(row.status, []):
        raise HTTPException(status_code=409, detail="This application status change is not allowed.")

    values = payload.model_dump(exclude_unset=True, exclude={"scholarship_id", "expected_updated_at"})
    if tracking:
        values = {k: v for k, v in values.items() if v not in (None, "")}
    if all(getattr(row, key) == value for key, value in values.items()):
        return _serialize_app(row, sch)

    conflict = HTTPException(status_code=409, detail="Application changed. Refresh and try again.")
    expected = getattr(payload, "expected_updated_at", None)
    if expected is not None and expected != row.updated_at.isoformat():
        raise conflict

    # The API uses updated_at as its edit version. Legacy MySQL DATETIME
    # rounds to seconds, so ensure a second edit cannot reuse the same version.
    if db.get_bind().dialect.name == "mysql":
        now = utc_now().replace(tzinfo=None, microsecond=0)
        values["updated_at"] = max(now, row.updated_at + timedelta(seconds=1))

    target = db.query(Application).filter_by(
        id=row.id, user_id=row.user_id, scholarship_id=row.scholarship_id
    )
    changed = target.filter_by(
        updated_at=row.updated_at, status=row.status, application_date=row.application_date,
        application_reference=row.application_reference, notes=row.notes,
    ).update(values, synchronize_session=False)
    if not changed:
        db.rollback()
        latest = target.populate_existing().first()
        if latest and all(getattr(latest, key) == values[key] for key in values if key != "updated_at"):
            return _serialize_app(latest, sch)
        raise conflict

    db.add(ActivityLog(user_id=row.user_id, action="APPLICATION_TRACKED",
                       details=f"Application #{row.id}: {row.status} -> {payload.status}"))
    db.commit()
    db.refresh(row)
    return _serialize_app(row, sch)


@router.post("")
def create_or_update_application(
    payload: ApplicationCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sch = db.get(Scholarship, payload.scholarship_id)
    if not sch:
        raise HTTPException(status_code=404, detail="Scholarship not found.")

    target = db.query(Application).filter_by(user_id=current_user.id, scholarship_id=sch.id)
    existing = target.first()
    if existing:
        return _apply_edit(db, existing, sch, payload, tracking=True)

    row = Application(user_id=current_user.id, **payload.model_dump())
    db.add(row)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        existing = target.first()
        if existing is None:
            raise
        return _apply_edit(db, existing, sch, payload, tracking=True)

    db.add(ActivityLog(user_id=current_user.id, action="APPLICATION_TRACKED",
                       details=f"Started tracking {sch.name} as {row.status}"))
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
    row = db.query(Application).filter_by(id=app_id, user_id=current_user.id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Application record not found.")
    return _apply_edit(db, row, db.get(Scholarship, row.scholarship_id), payload)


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
