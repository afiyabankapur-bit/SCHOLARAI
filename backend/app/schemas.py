from typing import Literal, Optional
from pydantic import BaseModel, Field, StrictBool, field_validator


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    email: str = Field(..., min_length=5, max_length=190)
    mobile: str = Field(..., min_length=10, max_length=20)
    password: str = Field(..., min_length=6, max_length=100)
    state: str = "Karnataka"
    category: str = "General"


class LoginRequest(BaseModel):
    email: str
    password: str


class ForgotPasswordRequest(BaseModel):
    email: str


class ResetPasswordRequest(BaseModel):
    email: str
    reset_token: str
    new_password: str = Field(..., min_length=6)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=6)


class ProfileUpdateRequest(BaseModel):
    full_name: str
    age: Optional[int] = None
    gender: Optional[str] = ""
    state: str
    district: Optional[str] = ""
    category: str
    family_annual_income: Optional[float] = None
    education_level: Optional[str] = ""
    course_name: Optional[str] = ""
    college_university: Optional[str] = ""
    previous_exam_marks: Optional[str] = ""
    percentage_cgpa: Optional[float] = None
    academic_year: Optional[str] = ""
    current_semester: Optional[str] = ""
    disability_status: Optional[str] = "None"
    residence_type: Optional[str] = "Day Scholar"
    institution_type: Optional[str] = "Government"


class ManualReviewRequest(BaseModel):
    reason: Optional[str] = ""


ApplicationStatus = Literal[
    "Not Applied", "Application Started", "Submitted", "Under Review", "Approved", "Rejected"
]


class ApplicationCreateRequest(BaseModel):
    scholarship_id: int
    status: ApplicationStatus = "Application Started"
    application_date: Optional[str] = None
    application_reference: Optional[str] = ""
    notes: Optional[str] = ""


class ApplicationUpdateRequest(BaseModel):
    status: ApplicationStatus
    expected_updated_at: Optional[str] = None
    application_date: Optional[str] = None
    application_reference: Optional[str] = ""
    notes: Optional[str] = ""


class ChatbotAskRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1500)
    use_profile_context: StrictBool = False
    request_id: Optional[str] = Field(None, pattern=r"^[a-f0-9-]{32,36}$")

    @field_validator("message")
    @classmethod
    def validate_message(cls, value):
        value = value.strip()
        if not any(c.isprintable() and not c.isspace() for c in value) or "\x00" in value:
            raise ValueError("Please enter a readable question.")
        return value


class ChatbotConsent(BaseModel):
    enabled: StrictBool


class ScholarshipWriteRequest(BaseModel):
    name: str
    organization: str
    amount: str
    category_type: str
    state_eligibility: str = "All India"
    allowed_categories: str = "All"
    education_level: str = "All"
    allowed_courses: str = "All"
    min_percentage: float = 0.0
    max_income: float = 0.0
    institution_type: str = "All"
    gender_requirement: str = "All"
    disability_requirement: str = "All"
    eligibility_criteria: str
    required_documents: list[str]
    last_date: str
    description: str
    official_link: str


class AdminDocReviewRequest(BaseModel):
    decision: str  # Approved | Rejected
    notes: Optional[str] = ""


class BroadcastNotificationRequest(BaseModel):
    title: str
    message: str
    notification_type: str = "new_match"


class ContactRequest(BaseModel):
    name: str
    email: str
    message: str
