import hashlib
import logging
import os
import re
import secrets
import smtplib
import ssl
import time
from email.headerregistry import Address
from email.message import EmailMessage

from app.core.config import DEMO_MODE
from app.core.security import blocked_demo_identity
from app.db.database import SessionLocal
from app.db.models import User

TTL = 15 * 60
MAIL_KEYS = ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "SMTP_FROM")


def mail_configured():
    return not DEMO_MODE and all(os.getenv(key, "").strip() for key in MAIL_KEYS)


def digest(code: str) -> str:
    # Bind expiry and secret together in the existing 32-character column.
    return hashlib.sha256(code.encode("ascii")).hexdigest()[:32]


def valid_format_and_time(code: str) -> bool:
    if not re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{32}", code):
        return False
    return int(code[:8], 16) > time.time()


def send_code(recipient: str, code: str):
    message = EmailMessage()
    message["From"] = Address(addr_spec=os.environ["SMTP_FROM"])
    message["To"] = Address(addr_spec=recipient)
    message["Subject"] = "SCHOLARAI password reset"
    message.set_content(
        f"Your single-use code expires in 15 minutes.\n\n{code}\n\n"
        "If you did not request this reset, ignore this email."
    )
    with smtplib.SMTP_SSL(
        os.environ["SMTP_HOST"], 465, timeout=10, context=ssl.create_default_context()
    ) as smtp:
        smtp.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        smtp.send_message(message)


def deliver_reset(email: str):
    # Background work owns its session and releases it before SMTP.
    with SessionLocal() as db:
        user = db.query(User).filter_by(email=email, is_active=True).first()
        if not user or blocked_demo_identity(user.email):
            return
        recipient, user_id = user.email, user.id
        code = f"{int(time.time()) + TTL:08x}-{secrets.token_hex(16)}"
        stored = digest(code)
        user.reset_code = stored
        db.commit()
    try:
        send_code(recipient, code)
    except (OSError, ValueError):
        logging.getLogger(__name__).error("Password reset email delivery failed")
        with SessionLocal() as db:
            db.query(User).filter_by(id=user_id, reset_code=stored).update(
                {User.reset_code: None}, synchronize_session=False
            )
            db.commit()
