import secrets
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.db.database import get_db
from app.db.models import ActivityLog, Notification, StudentProfile, User
from app.schemas import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _serialize_user(user: User) -> dict:
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "mobile": user.mobile,
        "role": user.role,
        "state": user.state,
        "category": user.category,
        "is_active": user.is_active,
    }


@router.post("/register")
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(status_code=400, detail="An account with this email already exists.")

    user = User(
        full_name=payload.full_name.strip(),
        email=email,
        mobile=payload.mobile.strip(),
        password_hash=hash_password(payload.password),
        role="student",
        state=payload.state,
        category=payload.category,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    profile = StudentProfile(
        user_id=user.id,
        full_name=user.full_name,
        state=user.state,
        category=user.category,
    )
    db.add(profile)
    db.add(
        Notification(
            user_id=user.id,
            notification_type="missing_document",
            title="Welcome to SCHOLARAI — Complete Your Profile",
            message="Fill in your academic marks, course, and annual family income in My Profile to unlock AI Eligibility Predictions.",
            is_read=False,
        )
    )
    db.add(
        ActivityLog(
            user_id=user.id,
            action="USER_REGISTERED",
            details=f"New student registered: {user.email} ({user.state})",
        )
    )
    db.commit()

    token = create_access_token(user.id, user.role, user.email)
    return {"access_token": token, "token_type": "bearer", "user": _serialize_user(user)}


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="This account has been deactivated by an administrator.")

    db.add(
        ActivityLog(
            user_id=user.id,
            action="USER_LOGIN",
            details=f"{user.role.capitalize()} signed in: {user.email}",
        )
    )
    db.commit()

    token = create_access_token(user.id, user.role, user.email)
    return {"access_token": token, "token_type": "bearer", "user": _serialize_user(user)}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user:
        return {"message": "If an account exists for this email, a reset code has been generated."}

    code = secrets.token_hex(3).upper()
    user.reset_code = code
    db.commit()
    return {
        "message": "Password reset code generated (demo mode).",
        "demo_reset_code": code,
    }


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not user.reset_code or user.reset_code != payload.reset_token.strip().upper():
        raise HTTPException(status_code=400, detail="Invalid email or reset code.")

    user.password_hash = hash_password(payload.new_password)
    user.reset_code = None
    db.commit()
    return {"message": "Password has been reset successfully. Please sign in."}


@router.get("/me")
def me(current_user: User = Depends(get_current_user)):
    return _serialize_user(current_user)


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    current_user.password_hash = hash_password(payload.new_password)
    db.commit()
    return {"message": "Password updated successfully."}
