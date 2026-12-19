import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.database import get_db
from app.db.models import SavedScholarship, Scholarship, User

router = APIRouter(prefix="/api/scholarships", tags=["Scholarships"])


def serialize_scholarship(s: Scholarship) -> dict:
    try:
        docs = json.loads(s.required_documents)
    except Exception:
        docs = [d.strip() for d in (s.required_documents or "").split(",") if d.strip()]
    return {
        "id": s.id,
        "name": s.name,
        "organization": s.organization,
        "amount": s.amount,
        "category_type": s.category_type,
        "state_eligibility": s.state_eligibility,
        "allowed_categories": s.allowed_categories,
        "education_level": s.education_level,
        "allowed_courses": s.allowed_courses,
        "min_percentage": s.min_percentage,
        "max_income": s.max_income,
        "institution_type": s.institution_type,
        "eligibility_criteria": s.eligibility_criteria,
        "required_documents": docs,
        "last_date": s.last_date,
        "description": s.description,
        "official_link": s.official_link,
    }


@router.get("")
def list_scholarships(
    q: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    db: Session = Depends(get_db),
):
    items = db.query(Scholarship).order_by(Scholarship.last_date.asc()).all()
    if q:
        ql = q.strip().lower()
        items = [
            s
            for s in items
            if ql in f"{s.name} {s.organization} {s.description} {s.eligibility_criteria}".lower()
        ]
    return {"items": [serialize_scholarship(s) for s in items[:limit]], "total": len(items)}


@router.get("/saved/list")
def list_saved_scholarships(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.query(SavedScholarship).filter(SavedScholarship.user_id == current_user.id).all()
    return {"saved_ids": [r.scholarship_id for r in rows]}


@router.get("/{scholarship_id}")
def get_scholarship(scholarship_id: int, db: Session = Depends(get_db)):
    s = db.query(Scholarship).filter(Scholarship.id == scholarship_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Scholarship not found.")
    return serialize_scholarship(s)


@router.post("/{scholarship_id}/save")
def toggle_save_scholarship(
    scholarship_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sch = db.query(Scholarship).filter(Scholarship.id == scholarship_id).first()
    if not sch:
        raise HTTPException(status_code=404, detail="Scholarship not found.")

    existing = (
        db.query(SavedScholarship)
        .filter(
            SavedScholarship.user_id == current_user.id,
            SavedScholarship.scholarship_id == scholarship_id,
        )
        .first()
    )
    if existing:
        db.delete(existing)
        saved = False
    else:
        db.add(SavedScholarship(user_id=current_user.id, scholarship_id=scholarship_id))
        saved = True
    db.commit()

    rows = db.query(SavedScholarship).filter(SavedScholarship.user_id == current_user.id).all()
    return {"saved": saved, "saved_ids": [r.scholarship_id for r in rows]}
