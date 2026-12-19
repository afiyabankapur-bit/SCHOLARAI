from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.database import get_db
from app.db.models import ActivityLog, StudentProfile, User
from app.schemas import ProfileUpdateRequest

router = APIRouter(prefix="/api/profile", tags=["Student Profile"])


def compute_completion(p: StudentProfile) -> int:
    fields = [
        p.full_name,
        p.age,
        p.state,
        p.district,
        p.category,
        p.family_annual_income is not None,
        p.education_level,
        p.course_name,
        p.college_university,
        p.previous_exam_marks,
        p.percentage_cgpa is not None,
        p.academic_year,
        p.current_semester,
        p.residence_type,
        p.institution_type,
    ]
    filled = sum(1 for f in fields if f not in (None, "", False))
    return int(round((filled / len(fields)) * 100))


def serialize_profile(p: StudentProfile) -> dict:
    return {
        "id": p.id,
        "user_id": p.user_id,
        "full_name": p.full_name,
        "age": p.age,
        "gender": p.gender or "",
        "state": p.state,
        "district": p.district or "",
        "category": p.category,
        "family_annual_income": p.family_annual_income,
        "education_level": p.education_level or "",
        "course_name": p.course_name or "",
        "college_university": p.college_university or "",
        "previous_exam_marks": p.previous_exam_marks or "",
        "percentage_cgpa": p.percentage_cgpa,
        "academic_year": p.academic_year or "",
        "current_semester": p.current_semester or "",
        "disability_status": p.disability_status or "None",
        "residence_type": p.residence_type or "Day Scholar",
        "institution_type": p.institution_type or "Government",
        "completion_percentage": compute_completion(p),
    }


@router.get("")
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prof = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if not prof:
        prof = StudentProfile(
            user_id=current_user.id,
            full_name=current_user.full_name,
            state=current_user.state,
            category=current_user.category,
        )
        db.add(prof)
        db.commit()
        db.refresh(prof)
    return serialize_profile(prof)


@router.put("")
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prof = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if not prof:
        prof = StudentProfile(user_id=current_user.id, full_name=payload.full_name, state=payload.state, category=payload.category)
        db.add(prof)

    for key, val in payload.model_dump().items():
        setattr(prof, key, val)

    current_user.full_name = payload.full_name
    current_user.state = payload.state
    current_user.category = payload.category

    db.add(
        ActivityLog(
            user_id=current_user.id,
            action="PROFILE_UPDATED",
            details=f"Profile updated by {current_user.email}",
        )
    )
    db.commit()
    db.refresh(prof)
    return serialize_profile(prof)
