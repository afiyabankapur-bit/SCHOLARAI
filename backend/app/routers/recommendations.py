from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.database import get_db
from app.db.models import Scholarship, StudentProfile, User
from app.ml.eligibility_engine import evaluate_scholarship_eligibility

router = APIRouter(prefix="/api/recommendations", tags=["AI Eligibility Engine"])


@router.get("/predict")
def predict_eligibility(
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

    scholarships = db.query(Scholarship).all()
    return evaluate_scholarship_eligibility(prof, scholarships)
