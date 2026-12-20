from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.db.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(150), nullable=False)
    email = Column(String(190), unique=True, index=True, nullable=False)
    mobile = Column(String(20), nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), default="student", nullable=False)
    state = Column(String(80), default="Karnataka", nullable=False)
    category = Column(String(40), default="General", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    reset_code = Column(String(32), nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    profile = relationship("StudentProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    full_name = Column(String(150), nullable=False)
    age = Column(Integer, nullable=True)
    gender = Column(String(30), nullable=True)
    state = Column(String(80), nullable=False)
    district = Column(String(100), nullable=True)
    category = Column(String(40), nullable=False)
    family_annual_income = Column(Float, nullable=True)
    education_level = Column(String(80), nullable=True)
    course_name = Column(String(140), nullable=True)
    college_university = Column(String(180), nullable=True)
    previous_exam_marks = Column(String(80), nullable=True)
    percentage_cgpa = Column(Float, nullable=True)
    academic_year = Column(String(30), nullable=True)
    current_semester = Column(String(40), nullable=True)
    disability_status = Column(String(60), default="None", nullable=True)
    residence_type = Column(String(40), default="Day Scholar", nullable=True)
    institution_type = Column(String(40), default="Government", nullable=True)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    user = relationship("User", back_populates="profile")


class Scholarship(Base):
    __tablename__ = "scholarships"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(220), nullable=False)
    organization = Column(String(180), nullable=False)
    amount = Column(String(100), nullable=False)
    category_type = Column(String(80), nullable=False)
    state_eligibility = Column(String(80), default="All India", nullable=False)
    allowed_categories = Column(String(200), default="All", nullable=False)
    education_level = Column(String(120), default="All", nullable=False)
    allowed_courses = Column(String(250), default="All", nullable=False)
    min_percentage = Column(Float, default=0.0, nullable=False)
    max_income = Column(Float, default=0.0, nullable=False)
    institution_type = Column(String(60), default="All", nullable=False)
    gender_requirement = Column(String(40), default="All", nullable=False)
    disability_requirement = Column(String(40), default="All", nullable=False)
    eligibility_criteria = Column(Text, nullable=False)
    required_documents = Column(Text, nullable=False)
    last_date = Column(String(20), nullable=False)
    description = Column(Text, nullable=False)
    official_link = Column(String(300), nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)


class SavedScholarship(Base):
    __tablename__ = "saved_scholarships"
    __table_args__ = (UniqueConstraint("user_id", "scholarship_id", name="uq_saved_user_sch"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    scholarship_id = Column(Integer, ForeignKey("scholarships.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)


class Application(Base):
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    scholarship_id = Column(Integer, ForeignKey("scholarships.id", ondelete="CASCADE"), nullable=False)
    status = Column(String(40), default="Application Started", nullable=False)
    application_date = Column(String(20), nullable=True)
    application_reference = Column(String(100), nullable=True)
    notes = Column(Text, nullable=True)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now, nullable=False)


application_identity = Index(
    "uq_application_user_sch", Application.user_id, Application.scholarship_id, unique=True
)


class DocumentFingerprint(Base):
    """A committed SHA-256 remains spent even after the document itself is removed."""
    __tablename__ = "document_fingerprints"

    file_hash = Column(String(64), primary_key=True)


class DocumentVerification(Base):
    __tablename__ = "document_verifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    document_type = Column(String(60), nullable=False)
    document_label = Column(String(120), nullable=False)
    filename = Column(String(220), nullable=False)
    file_hash = Column(String(64), nullable=False)
    encrypted_path = Column(String(300), nullable=True)
    status = Column(String(40), nullable=False)
    anomaly_score = Column(Float, default=0.0, nullable=False)
    ocr_engine = Column(String(60), nullable=False)
    extracted_text_preview = Column(Text, nullable=True)
    issues_json = Column(Text, nullable=False)
    manual_review_requested = Column(Boolean, default=False, nullable=False)
    admin_decision = Column(String(40), nullable=True)
    admin_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    notification_type = Column(String(50), nullable=False)
    title = Column(String(180), nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    sender = Column(String(20), nullable=False)
    text = Column(Text, nullable=False)
    provider = Column(String(40), nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)


class ChatState(Base):
    __tablename__ = "chat_states"

    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    enabled = Column(Boolean, nullable=False, default=False)
    active = Column(String(32))
    expires = Column(DateTime)


class ChatReceipt(Base):
    __tablename__ = "chat_receipts"

    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    request_id = Column(String(36), primary_key=True)
    fingerprint = Column(String(64), nullable=False)
    reply_id = Column(Integer, ForeignKey("chat_messages.id", ondelete="CASCADE"), nullable=False)


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=True)
    action = Column(String(80), nullable=False)
    details = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)


class ContactInquiry(Base):
    __tablename__ = "contact_inquiries"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(190), nullable=False)
    message = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)


# Ordered per-user history queries. Also installed on pre-existing tables at startup.
history_indexes = (
    Index("ix_applications_user_updated_at", Application.user_id, Application.updated_at),
    Index("ix_document_verifications_user_created_at", DocumentVerification.user_id, DocumentVerification.created_at),
    Index("ix_notifications_user_created_at", Notification.user_id, Notification.created_at),
    Index("ix_chat_messages_user_id", ChatMessage.user_id, ChatMessage.id),
)
