from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core import password_recovery as recovery
from app.core.security import (
    blocked_demo_identity,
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
    if existing or blocked_demo_identity(email):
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
    if not user or blocked_demo_identity(user.email) or not verify_password(payload.password, user.password_hash):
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
def forgot_password(payload: ForgotPasswordRequest, background: BackgroundTasks):
    if not recovery.mail_configured():
        raise HTTPException(status_code=503, detail="Password recovery is temporarily unavailable.")
    background.add_task(recovery.deliver_reset, payload.email.strip().lower())
    return {"message": "If your account is active, check your email for a code valid for 15 minutes."}


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    code = payload.reset_token.strip()
    invalid = HTTPException(status_code=400, detail="Invalid or expired reset code.")
    if blocked_demo_identity(payload.email) or not recovery.valid_format_and_time(code):
        raise invalid
    # Consume the code and change the password in one conditional write.
    changed = db.query(User).filter_by(
        email=payload.email.strip().lower(), is_active=True, reset_code=recovery.digest(code)
    ).update(
        {User.password_hash: hash_password(payload.new_password), User.reset_code: None},
        synchronize_session=False,
    )
    if changed != 1:
        db.rollback()
        raise invalid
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
    current_user.reset_code = None
    db.commit()
    return {"message": "Password updated successfully."}
