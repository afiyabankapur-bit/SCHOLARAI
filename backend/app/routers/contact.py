from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import ContactInquiry
from app.schemas import ContactRequest

router = APIRouter(prefix="/api/contact", tags=["Contact"])


@router.post("")
def submit_contact(payload: ContactRequest, db: Session = Depends(get_db)):
    row = ContactInquiry(
        name=payload.name.strip(),
        email=payload.email.strip(),
        message=payload.message.strip(),
    )
    db.add(row)
    db.commit()
    return {"ok": True, "message": "Inquiry received by SCHOLARAI team."}
