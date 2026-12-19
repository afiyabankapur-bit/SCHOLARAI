import json
import os
import secrets
from pathlib import Path
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.config import UPLOAD_DIR
from app.core.security import encrypt_bytes, get_current_user
from app.db.database import get_db
from app.db.models import ActivityLog, DocumentVerification, Notification, StudentProfile, User
from app.ocr_fraud.document_verifier import DOC_LABELS, compute_sha256, verify_uploaded_document
from app.schemas import ManualReviewRequest

router = APIRouter(prefix="/api/documents", tags=["AI Document Verification"])


def _serialize_doc(d: DocumentVerification) -> dict:
    try:
        issues = json.loads(d.issues_json)
    except Exception:
        issues = [d.issues_json]
    return {
        "id": d.id,
        "document_type": d.document_type,
        "document_label": d.document_label,
        "filename": d.filename,
        "status": d.status,
        "anomaly_score": d.anomaly_score,
        "ocr_engine": d.ocr_engine,
        "extracted_text_preview": d.extracted_text_preview or "",
        "issues": issues,
        "manual_review_requested": d.manual_review_requested,
        "admin_decision": d.admin_decision,
        "admin_notes": d.admin_notes,
        "created_at": d.created_at.isoformat(),
    }


@router.get("")
def list_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    docs = (
        db.query(DocumentVerification)
        .filter(DocumentVerification.user_id == current_user.id)
        .order_by(DocumentVerification.created_at.desc())
        .all()
    )
    return {"items": [_serialize_doc(d) for d in docs]}


@router.post("/verify")
async def verify_document(
    document_type: str = Form(...),
    ephemeral: bool = Form(default=False),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    raw_bytes = await file.read()
    if len(raw_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(raw_bytes) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File size exceeds 10 MB limit.")

    filename = file.filename or "document.pdf"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in {"pdf", "jpg", "jpeg", "png"}:
        raise HTTPException(status_code=400, detail="Only PDF, JPG, and PNG files are allowed.")

    file_hash = compute_sha256(raw_bytes)
    duplicate = (
        db.query(DocumentVerification)
        .filter(DocumentVerification.file_hash == file_hash)
        .first()
    )

    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    student_name = profile.full_name if profile else current_user.full_name

    result = verify_uploaded_document(
        raw_bytes=raw_bytes,
        filename=filename,
        doc_type=document_type,
        student_name=student_name,
        is_duplicate_hash=duplicate is not None,
    )

    encrypted_path_str = None
    if not ephemeral:
        enc_bytes = encrypt_bytes(raw_bytes)
        safe_name = f"u{current_user.id}_{secrets.token_hex(8)}.enc"
        enc_path = UPLOAD_DIR / safe_name
        enc_path.write_bytes(enc_bytes)
        encrypted_path_str = str(enc_path)

    doc_label = DOC_LABELS.get(document_type, document_type)
    doc = DocumentVerification(
        user_id=current_user.id,
        document_type=document_type,
        document_label=doc_label,
        filename=filename,
        file_hash=file_hash,
        encrypted_path=encrypted_path_str,
        status=result["status"],
        anomaly_score=result["anomaly_score"],
        ocr_engine=result["ocr_engine"],
        extracted_text_preview=result["extracted_text_preview"],
        issues_json=json.dumps(result["issues"]),
        manual_review_requested=result["status"] in {"Suspicious", "Unable to Verify"},
    )
    db.add(doc)
    db.add(
        Notification(
            user_id=current_user.id,
            notification_type="document_update",
            title=f"Document Screening Complete: {doc_label}",
            message=f"Status: {result['status']}. {result['issues'][0] if result['issues'] else ''}",
            is_read=False,
        )
    )
    db.add(
        ActivityLog(
            user_id=current_user.id,
            action="DOCUMENT_SCREENED",
            details=f"{current_user.email} screened {doc_label} -> {result['status']}",
        )
    )
    db.commit()
    db.refresh(doc)
    return _serialize_doc(doc)


@router.post("/{doc_id}/manual-review")
def request_manual_review(
    doc_id: int,
    payload: ManualReviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = (
        db.query(DocumentVerification)
        .filter(DocumentVerification.id == doc_id, DocumentVerification.user_id == current_user.id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Document record not found.")

    doc.manual_review_requested = True
    doc.admin_decision = "Pending Review"
    db.add(
        ActivityLog(
            user_id=current_user.id,
            action="MANUAL_REVIEW_REQUESTED",
            details=f"Manual review requested for Doc #{doc.id} ({doc.document_label}): {payload.reason}",
        )
    )
    db.commit()
    return _serialize_doc(doc)


@router.delete("/{doc_id}")
def delete_document(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = (
        db.query(DocumentVerification)
        .filter(DocumentVerification.id == doc_id, DocumentVerification.user_id == current_user.id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Document record not found.")

    if doc.encrypted_path and os.path.exists(doc.encrypted_path):
        try:
            Path(doc.encrypted_path).unlink()
        except Exception:
            pass

    db.delete(doc)
    db.commit()
    return {"deleted": True}
