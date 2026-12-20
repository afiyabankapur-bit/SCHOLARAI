from datetime import timedelta
from hashlib import sha256
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.chatbot.scholar_bot import generate_scholarbot_reply
from app.core.security import get_current_user
from app.db.database import get_db
from app.db.models import (
    ChatMessage,
    ChatReceipt,
    ChatState,
    utc_now,
    DocumentVerification,
    Scholarship,
    StudentProfile,
    User,
)
from app.ml.eligibility_engine import evaluate_scholarship_eligibility
from app.schemas import ChatbotAskRequest, ChatbotConsent

router = APIRouter(prefix="/api/chatbot", tags=["ScholarBot AI"])


@router.get("/history")
def get_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(ChatMessage)
        .filter(ChatMessage.user_id == current_user.id)
        .order_by(ChatMessage.id.desc())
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
            for m in reversed(rows)
        ]
    }


@router.post("/ask")
def ask_scholarbot(
    payload: ChatbotAskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    uid = current_user.id
    _ensure_state(db, uid)
    # A short lease serializes turns without holding a write lock across Gemini.
    token = uuid4().hex
    now = utc_now()
    state = db.query(ChatState).filter_by(user_id=uid)
    if not state.filter((ChatState.active.is_(None)) | (ChatState.expires <= now)).update(
        {"active": token, "expires": now + timedelta(seconds=45)}, synchronize_session=False
    ):
        db.rollback()
        raise HTTPException(409, "ScholarBot is already answering. Please retry shortly.")
    db.commit()
    owned = state.filter_by(active=token)
    try:
        current = owned.one_or_none()
        if current is None:
            raise HTTPException(409, "Conversation changed. Please ask again.")
        personal = payload.use_profile_context and current.enabled
        fingerprint = sha256(f"{payload.use_profile_context}:{personal}:{payload.message}".encode()).hexdigest()
        key = payload.request_id or "legacy"
        receipt = db.get(ChatReceipt, (uid, key))
        if receipt:
            previous = db.query(ChatMessage).filter_by(id=receipt.reply_id, user_id=uid, sender="bot").one()
            same = receipt.fingerprint == fingerprint
            if payload.request_id and not same:
                raise HTTPException(409, "Request ID already used for another question or consent setting.")
            if same and (payload.request_id or previous.created_at >= now.replace(tzinfo=None) - timedelta(seconds=5)):
                return {"reply": previous.text, "provider": previous.provider}

        reply, provider = _answer(db, uid, payload, personal)
        # Clearing history or changing consent invalidates outstanding work.
        if not owned.update({"active": None, "expires": None}, synchronize_session=False):
            raise HTTPException(409, "Conversation changed. Please ask again.")
        bot = ChatMessage(user_id=uid, sender="bot", text=reply, provider=provider)
        db.add_all([ChatMessage(user_id=uid, sender="user", text=payload.message, provider="user"), bot])
        db.flush()
        db.merge(ChatReceipt(user_id=uid, request_id=key, fingerprint=fingerprint, reply_id=bot.id))
        db.commit()
        token = None
        return {"reply": reply, "provider": provider}
    finally:
        if token:
            db.rollback()
            owned.update({"active": None, "expires": None}, synchronize_session=False)
            db.commit()


def _ensure_state(db, uid):
    if db.get(ChatState, uid) is None:
        db.add(ChatState(user_id=uid))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            if db.get(ChatState, uid) is None:
                raise


@router.get("/consent")
def get_consent(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    state = db.get(ChatState, current_user.id)
    return {"enabled": bool(state and state.enabled)}


@router.put("/consent")
def set_consent(payload: ChatbotConsent, current_user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    uid = current_user.id
    _ensure_state(db, uid)
    db.query(ChatState).filter_by(user_id=uid).filter(ChatState.enabled != payload.enabled).update(
        {"enabled": payload.enabled, "active": None, "expires": None})
    db.commit()
    return {"enabled": payload.enabled}


def _answer(db, uid, payload, personal):
    scholarships = db.query(Scholarship).all()
    profile = None
    eligibility_summary = None
    docs = []

    if personal:
        profile = db.query(StudentProfile).filter(StudentProfile.user_id == uid).first()
        if profile:
            eligibility_summary = evaluate_scholarship_eligibility(profile, scholarships)
        docs = (
            db.query(DocumentVerification)
            .filter(DocumentVerification.user_id == uid)
            .order_by(DocumentVerification.id.desc())
            .limit(20).all()
        )

    return generate_scholarbot_reply(
        query=payload.message,
        scholarships=scholarships,
        profile=profile,
        eligibility_summary=eligibility_summary,
        docs=docs,
        use_profile=personal,
        allow_external=not payload.use_profile_context,
    )


@router.delete("/history")
def clear_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    uid = current_user.id
    _ensure_state(db, uid)
    db.query(ChatState).filter_by(user_id=uid).update({"active": None, "expires": None})
    db.query(ChatReceipt).filter_by(user_id=uid).delete()
    db.query(ChatMessage).filter_by(user_id=uid).delete()
    db.commit()
    return {"cleared": True}
