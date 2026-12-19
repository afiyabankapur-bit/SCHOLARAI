from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.chatbot.scholar_bot import generate_scholarbot_reply
from app.core.security import get_current_user
from app.db.database import get_db
from app.db.models import (
    ChatMessage,
    DocumentVerification,
    Scholarship,
    StudentProfile,
    User,
)
from app.ml.eligibility_engine import evaluate_scholarship_eligibility
from app.schemas import ChatbotAskRequest

router = APIRouter(prefix="/api/chatbot", tags=["ScholarBot AI"])


@router.get("/history")
def get_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(ChatMessage)
        .filter(ChatMessage.user_id == current_user.id)
        .order_by(ChatMessage.created_at.asc())
        .limit(80)
        .all()
    )
    return {
        "messages": [
            {
                "id": m.id,
                "sender": m.sender,
                "text": m.text,
                "source": m.provider,
                "created_at": m.created_at.isoformat(),
            }
            for m in rows
        ]
    }


@router.post("/ask")
def ask_scholarbot(
    payload: ChatbotAskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    scholarships = db.query(Scholarship).all()
    profile = None
    eligibility_summary = None
    docs = []

    if payload.use_profile_context:
        profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
        if profile:
            eligibility_summary = evaluate_scholarship_eligibility(profile, scholarships)
        docs = (
            db.query(DocumentVerification)
            .filter(DocumentVerification.user_id == current_user.id)
            .order_by(DocumentVerification.created_at.desc())
            .all()
        )

    reply_text, provider = generate_scholarbot_reply(
        query=payload.message,
        scholarships=scholarships,
        profile=profile,
        eligibility_summary=eligibility_summary,
        docs=docs,
        use_profile=payload.use_profile_context,
    )

    db.add(ChatMessage(user_id=current_user.id, sender="user", text=payload.message, provider="user"))
    db.add(ChatMessage(user_id=current_user.id, sender="bot", text=reply_text, provider=provider))
    db.commit()

    return {"reply": reply_text, "provider": provider}


@router.delete("/history")
def clear_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(ChatMessage).filter(ChatMessage.user_id == current_user.id).delete()
    db.commit()
    return {"cleared": True}
