import json
from collections import Counter
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import require_admin
from app.db.database import get_db
from app.db.models import (
    ActivityLog,
    Application,
    DocumentVerification,
    Notification,
    SavedScholarship,
    Scholarship,
    StudentProfile,
    User,
)
from app.ocr_fraud.document_verifier import has_ocr_evidence
from app.routers.profile import compute_completion
from app.routers.scholarships import serialize_scholarship
from app.schemas import (
    AdminDocReviewRequest,
    BroadcastNotificationRequest,
    ScholarshipWriteRequest,
)

router = APIRouter(prefix="/api/admin", tags=["Admin Management"])


REVIEW_OUTCOMES = {"Approved": "Verified", "Rejected": "Invalid"}


def _pending_review(doc: DocumentVerification) -> bool:
    # Automatic referrals have no decision yet. Student requests set "Pending Review".
    return doc.manual_review_requested and (
        (doc.admin_decision is None and doc.status in {"Suspicious", "Unable to Verify"})
        or (doc.admin_decision == "Pending Review"
            and doc.status in {"Verified", "Invalid", "Suspicious", "Unable to Verify"})
    )


def _review_result(doc: DocumentVerification, payload: AdminDocReviewRequest) -> dict:
    if doc is None:
        raise HTTPException(status_code=404, detail="Document record not found.")
    if (doc.admin_decision != payload.decision or doc.status != REVIEW_OUTCOMES[payload.decision]
            or (doc.admin_notes or "") != (payload.notes or "")):
        raise HTTPException(status_code=409, detail="Document is not pending or the review has changed.")
    return {"ok": True, "status": doc.status, "admin_decision": doc.admin_decision}


@router.get("/overview")
def admin_overview(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    students = db.query(User).filter(User.role == "student").all()
    scholarships = db.query(Scholarship).all()
    apps = db.query(Application).all()
    docs = db.query(DocumentVerification).all()

    app_counts = Counter(a.status for a in apps)
    doc_counts = Counter(d.status for d in docs)
    flagged = sum(_pending_review(d) for d in docs)

    return {
        "total_students": len(students),
        "total_scholarships": len(scholarships),
        "total_applications": len(apps),
        "flagged_documents": flagged,
        "applications_by_status": [
            {"status": k, "count": v} for k, v in app_counts.items()
        ] or [{"status": "None", "count": 0}],
        "documents_by_status": [
            {"status": k, "count": v} for k, v in doc_counts.items()
        ] or [{"status": "No Uploads", "count": 0}],
    }


@router.get("/students")
def list_students(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    students = db.query(User).filter(User.role == "student").order_by(User.created_at.desc()).all()
    profiles = {p.user_id: p for p in db.query(StudentProfile).all()}
    result = []
    for u in students:
        p = profiles.get(u.id)
        result.append(
            {
                "id": u.id,
                "full_name": u.full_name,
                "email": u.email,
                "mobile": u.mobile,
                "state": u.state,
                "category": u.category,
                "is_active": u.is_active,
                "completion_percentage": compute_completion(p) if p else 0,
            }
        )
    return {"items": result}


@router.patch("/students/{user_id}/toggle")
def toggle_student(
    user_id: int,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    u = db.query(User).filter(User.id == user_id, User.role == "student").first()
    if not u:
        raise HTTPException(status_code=404, detail="Student account not found.")
    u.is_active = not u.is_active
    db.add(
        ActivityLog(
            user_id=admin_user.id,
            action="ADMIN_TOGGLE_STUDENT",
            details=f"Admin set student {u.email} active={u.is_active}",
        )
    )
    db.commit()
    return {"id": u.id, "is_active": u.is_active}


@router.post("/scholarships")
def create_scholarship(
    payload: ScholarshipWriteRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    data = payload.model_dump()
    data["required_documents"] = json.dumps(payload.required_documents)
    sch = Scholarship(**data)
    db.add(sch)
    db.add(
        ActivityLog(
            user_id=admin_user.id,
            action="ADMIN_SCHOLARSHIP_CREATED",
            details=f"Admin created scholarship: {payload.name}",
        )
    )
    db.commit()
    db.refresh(sch)
    return serialize_scholarship(sch)


@router.put("/scholarships/{sch_id}")
def update_scholarship(
    sch_id: int,
    payload: ScholarshipWriteRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    sch = db.query(Scholarship).filter(Scholarship.id == sch_id).first()
    if not sch:
        raise HTTPException(status_code=404, detail="Scholarship not found.")
    data = payload.model_dump()
    data["required_documents"] = json.dumps(payload.required_documents)
    for k, v in data.items():
        setattr(sch, k, v)
    db.add(
        ActivityLog(
            user_id=admin_user.id,
            action="ADMIN_SCHOLARSHIP_UPDATED",
            details=f"Admin updated scholarship #{sch_id}: {payload.name}",
        )
    )
    db.commit()
    db.refresh(sch)
    return serialize_scholarship(sch)


@router.delete("/scholarships/{sch_id}")
def delete_scholarship(
    sch_id: int,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    sch = db.query(Scholarship).filter(Scholarship.id == sch_id).first()
    if not sch:
        raise HTTPException(status_code=404, detail="Scholarship not found.")
    name = sch.name
    # Check references in the DELETE itself so a stale admin view cannot
    # cascade-delete student records created after the initial lookup.
    removed = db.query(Scholarship).filter(
        Scholarship.id == sch_id,
        ~db.query(Application).filter(Application.scholarship_id == sch_id).exists(),
        ~db.query(SavedScholarship).filter(SavedScholarship.scholarship_id == sch_id).exists(),
    ).delete(synchronize_session=False)
    if not removed:
        raise HTTPException(status_code=409, detail="Scholarship is in use or has already been removed.")
    db.add(
        ActivityLog(
            user_id=admin_user.id,
            action="ADMIN_SCHOLARSHIP_DELETED",
            details=f"Admin deleted scholarship #{sch_id}: {name}",
        )
    )
    db.commit()
    return {"deleted": True}


@router.get("/documents")
def list_documents_queue(
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    docs = db.query(DocumentVerification).order_by(DocumentVerification.created_at.desc()).all()
    users = {u.id: u for u in db.query(User).all()}
    items = []
    for d in docs:
        u = users.get(d.user_id)
        reviewable = _pending_review(d) and d.user_id != admin_user.id
        try:
            issues = json.loads(d.issues_json)
        except Exception:
            issues = [d.issues_json]
        items.append(
            {
                "id": d.id,
                "student_name": u.full_name if u else "Unknown",
                "student_email": u.email if u else "",
                "document_type": d.document_type,
                "document_label": d.document_label,
                "filename": d.filename,
                "status": d.status,
                "anomaly_score": d.anomaly_score,
                "issues": issues,
                "manual_review_requested": d.manual_review_requested,
                "can_review": reviewable,
                "can_approve": reviewable and has_ocr_evidence(d.ocr_engine, d.extracted_text_preview),
                "admin_decision": d.admin_decision,
                "admin_notes": d.admin_notes,
                "created_at": d.created_at.isoformat(),
            }
        )
    return {"items": items}


@router.post("/documents/{doc_id}/review")
def review_document(
    doc_id: int,
    payload: AdminDocReviewRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if payload.decision not in REVIEW_OUTCOMES:
        raise HTTPException(status_code=400, detail="Invalid review decision.")

    query = db.query(DocumentVerification).filter_by(id=doc_id)
    doc = query.with_for_update().first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document record not found.")
    if doc.user_id == admin_user.id:
        raise HTTPException(status_code=403, detail="You cannot review your own document.")
    if payload.decision == "Approved" and not has_ocr_evidence(doc.ocr_engine, doc.extracted_text_preview):
        raise HTTPException(status_code=409, detail="Approval requires valid OCR evidence. Request a new scan.")
    if not _pending_review(doc):
        return _review_result(doc, payload)

    # Compare the original state in the write too, including on SQLite without row locks.
    previous = doc.status
    outcome = REVIEW_OUTCOMES[payload.decision]
    target = query.filter_by(user_id=doc.user_id, file_hash=doc.file_hash)
    changed = target.filter_by(
        status=previous,
        manual_review_requested=True, admin_decision=doc.admin_decision,
        ocr_engine=doc.ocr_engine, extracted_text_preview=doc.extracted_text_preview,
    ).update({
        "admin_decision": payload.decision,
        "admin_notes": payload.notes,
        "status": outcome,
        "manual_review_requested": False,
    }, synchronize_session=False)
    if not changed:
        db.rollback()
        return _review_result(target.populate_existing().first(), payload)

    db.add(
        Notification(
            user_id=doc.user_id,
            notification_type="document_update",
            title=f"Manual Verification {payload.decision}: {doc.document_label}",
            message=payload.notes or f"An administrator reviewed your document and marked it {payload.decision}.",
            is_read=False,
        )
    )
    db.add(
        ActivityLog(
            user_id=admin_user.id,
            action="ADMIN_DOC_REVIEW",
            details=f"Doc #{doc.id} ({doc.document_label}): {previous} -> {outcome} ({payload.decision})",
        )
    )
    # Persist the decision, notification and audit event together.
    db.commit()
    return {"ok": True, "status": outcome, "admin_decision": payload.decision}


@router.post("/notifications/broadcast")
def broadcast_notification(
    payload: BroadcastNotificationRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    students = db.query(User).filter(User.role == "student", User.is_active == True).all()  # noqa: E712
    for st in students:
        db.add(
            Notification(
                user_id=st.id,
                notification_type=payload.notification_type,
                title=payload.title,
                message=payload.message,
                is_read=False,
            )
        )
    db.add(
        ActivityLog(
            user_id=admin_user.id,
            action="ADMIN_BROADCAST",
            details=f"Broadcast '{payload.title}' to {len(students)} active students",
        )
    )
    db.commit()
    return {"sent_count": len(students)}


@router.get("/activity")
def get_activity_logs(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    logs = db.query(ActivityLog).order_by(ActivityLog.created_at.desc()).limit(60).all()
    return {
        "items": [
            {
                "id": l.id,
                "user_id": l.user_id,
                "action": l.action,
                "details": l.details,
                "created_at": l.created_at.isoformat(),
            }
            for l in logs
        ]
    }
