import hashlib
import io
import re
from datetime import datetime
from typing import Optional

import cv2
import numpy as np
from PIL import Image, ImageChops
from pypdf import PdfReader

try:
    import pytesseract
    _HAS_PYTESSERACT = True
except Exception:
    _HAS_PYTESSERACT = False


DOC_LABELS = {
    "income_certificate": "Income Certificate",
    "caste_certificate": "Caste Certificate",
    "aadhaar_support": "Aadhaar-Related Supporting Document",
    "marks_card": "Marks Card / Academic Transcript",
    "bonafide_certificate": "Bonafide Certificate",
    "bank_passbook": "Bank Passbook (DBT Seeded)",
    "disability_certificate": "Disability Certificate (UDID)",
}


def compute_sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _extract_pdf_text(raw: bytes) -> tuple[str, str]:
    try:
        reader = PdfReader(io.BytesIO(raw))
        pages_text = [p.extract_text() or "" for p in reader.pages[:6]]
        return "\n".join(pages_text).strip(), "pypdf"
    except Exception:
        return "", "pypdf-error"


def _analyze_image_forensics(raw: bytes) -> dict:
    """
    Runs OpenCV + Pillow preliminary visual forensic checks:
    - Blur / Sharpness via Laplacian variance
    - Error Level Analysis (ELA) re-compression variance
    - Block-wise brightness / noise inconsistency (potential splice/text paste)
    - Optional Tesseract OCR if binary is present
    """
    np_arr = np.frombuffer(raw, np.uint8)
    img_cv = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    if img_cv is None:
        return {
            "readable": False,
            "ocr_text": "",
            "ocr_engine": "opencv-decode-failed",
            "blur_score": 0.0,
            "ela_score": 0.0,
            "noise_inconsistency": 0.0,
            "resolution": (0, 0),
        }

    h, w = img_cv.shape[:2]
    gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    # Error Level Analysis (ELA)
    pil_img = Image.open(io.BytesIO(raw)).convert("RGB")
    buf = io.BytesIO()
    pil_img.save(buf, format="JPEG", quality=90)
    buf.seek(0)
    recompressed = Image.open(buf).convert("RGB")
    diff = ImageChops.difference(pil_img, recompressed)
    diff_np = np.asarray(diff, dtype=np.float32)
    ela_mean = float(np.mean(diff_np))
    ela_std = float(np.std(diff_np))
    ela_max_ratio = float(np.percentile(diff_np, 99.5) / max(1.0, ela_mean))

    # Block-wise edge/noise inconsistency across a 4x4 grid
    grid_stds = []
    bh, bw = max(1, h // 4), max(1, w // 4)
    for r in range(4):
        for c in range(4):
            patch = gray[r * bh : (r + 1) * bh, c * bw : (c + 1) * bw]
            if patch.size > 0:
                grid_stds.append(float(np.std(patch)))
    noise_inconsistency = float(np.std(grid_stds) / max(1.0, np.mean(grid_stds))) if grid_stds else 0.0

    # OCR attempt via pytesseract (graceful fallback if Tesseract binary missing)
    ocr_text = ""
    ocr_engine = "opencv-forensics"
    if _HAS_PYTESSERACT:
        try:
            # Upscale slightly & threshold for cleaner OCR
            ocr_text = pytesseract.image_to_string(pil_img).strip()
            ocr_engine = "tesseract-ocr+opencv"
        except Exception:
            ocr_engine = "opencv-forensics (tesseract binary unavailable)"

    return {
        "readable": True,
        "ocr_text": ocr_text,
        "ocr_engine": ocr_engine,
        "blur_score": blur_score,
        "ela_mean": ela_mean,
        "ela_std": ela_std,
        "ela_max_ratio": ela_max_ratio,
        "noise_inconsistency": noise_inconsistency,
        "resolution": (w, h),
    }


def _validate_extracted_text(
    doc_type: str, text: str, student_name: Optional[str]
) -> tuple[list[str], float]:
    issues: list[str] = []
    penalty = 0.0
    low_text = text.lower()

    if len(text.strip()) < 25:
        return [
            "Very little machine-readable text extracted; ensure document is clear or contains selectable text."
        ], 0.15

    # Name consistency check
    if student_name:
        tokens = [t.lower() for t in student_name.split() if len(t) >= 3]
        if tokens and not any(tok in low_text for tok in tokens):
            issues.append(
                f"Applicant name matching '{student_name}' was not clearly detected in extracted text — verify ownership."
            )
            penalty += 0.28

    # Expiry / Year check
    years = [int(y) for y in re.findall(r"\b(20\d{2})\b", text)]
    current_year = datetime.now().year
    if doc_type in {"income_certificate", "bonafide_certificate"} and years:
        latest_year = max(years)
        if latest_year < current_year - 2:
            issues.append(
                f"Latest detected year ({latest_year}) may indicate an expired {DOC_LABELS.get(doc_type, doc_type)}."
            )
            penalty += 0.32

    # Document-specific required fields
    if doc_type == "income_certificate":
        if not any(k in low_text for k in ["income", "rupees", "rs", "₹", "annual", "tahsildar", "tehsildar", "revenue"]):
            issues.append("Expected Income Certificate keywords (annual income / issuing authority) not detected.")
            penalty += 0.35
        if not re.search(r"[A-Z0-9/-]{6,}", text):
            issues.append("Certificate / Reference number format not clearly detected.")
            penalty += 0.20

    elif doc_type == "caste_certificate":
        if not any(k in low_text for k in ["caste", "category", "obc", "sc", "st", "ews", "backward", "tehsildar"]):
            issues.append("Expected Caste/Category Certificate fields not detected.")
            penalty += 0.35

    elif doc_type == "aadhaar_support":
        if not re.search(r"(\d{4}\s?\d{4}\s?\d{4}|xxxx\s?xxxx\s?\d{4}|\d{16})", low_text):
            issues.append("Valid 12-digit / masked Aadhaar or 16-digit VID pattern not detected.")
            penalty += 0.40

    elif doc_type == "marks_card":
        if not any(k in low_text for k in ["marks", "grade", "cgpa", "percentage", "university", "board", "result", "semester"]):
            issues.append("Academic marksheet keywords (marks, CGPA, board/university) not detected.")
            penalty += 0.35

    elif doc_type == "bonafide_certificate":
        if not any(k in low_text for k in ["bonafide", "student", "studying", "college", "university", "institute", "principal"]):
            issues.append("Bonafide enrollment confirmation terms not detected.")
            penalty += 0.35

    elif doc_type == "bank_passbook":
        if not re.search(r"\b[A-Z]{4}0[A-Z0-9]{6}\b", text.upper()):
            issues.append("Valid 11-character Indian IFSC code pattern (e.g., SBIN0001234) not detected.")
            penalty += 0.35

    elif doc_type == "disability_certificate":
        if not any(k in low_text for k in ["disability", "udid", "medical", "benchmark", "%"]):
            issues.append("Expected UDID / Disability percentage fields not detected.")
            penalty += 0.35

    return issues, min(1.0, penalty)


def verify_uploaded_document(
    *,
    raw_bytes: bytes,
    filename: str,
    doc_type: str,
    student_name: Optional[str],
    is_duplicate_hash: bool,
) -> dict:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    issues: list[str] = []
    anomaly_score = 0.0

    if is_duplicate_hash:
        issues.append(
            "Duplicate file submission detected (identical cryptographic hash to a previously uploaded document)."
        )
        anomaly_score += 0.45

    extracted_text = ""
    ocr_engine = "unknown"

    if ext == "pdf":
        extracted_text, ocr_engine = _extract_pdf_text(raw_bytes)
        if not extracted_text:
            issues.append(
                "Scanned or image-only PDF with no selectable text layer; OCR text verification could not extract fields."
            )
            return {
                "status": "Unable to Verify",
                "anomaly_score": round(min(1.0, anomaly_score + 0.1), 3),
                "ocr_engine": ocr_engine,
                "extracted_text_preview": "",
                "issues": issues,
            }
        text_issues, text_penalty = _validate_extracted_text(doc_type, extracted_text, student_name)
        issues.extend(text_issues)
        anomaly_score = min(1.0, anomaly_score + text_penalty)

    elif ext in {"jpg", "jpeg", "png"}:
        forensics = _analyze_image_forensics(raw_bytes)
        ocr_engine = forensics["ocr_engine"]
        extracted_text = forensics["ocr_text"]

        if not forensics["readable"]:
            return {
                "status": "Unable to Verify",
                "anomaly_score": 0.5,
                "ocr_engine": ocr_engine,
                "extracted_text_preview": "",
                "issues": ["Uploaded image could not be decoded. Please upload a valid JPG, PNG, or PDF."],
            }

        w, h = forensics["resolution"]
        if w < 300 or h < 300 or forensics["blur_score"] < 18.0:
            issues.append(
                f"Image resolution ({w}x{h}) or sharpness (Laplacian={forensics['blur_score']:.1f}) is too low for reliable verification."
            )
            return {
                "status": "Unable to Verify",
                "anomaly_score": round(min(1.0, anomaly_score + 0.25), 3),
                "ocr_engine": ocr_engine,
                "extracted_text_preview": extracted_text[:600],
                "issues": issues,
            }

        if forensics["ela_max_ratio"] > 18.0 and forensics["ela_std"] > 8.5:
            issues.append(
                "Elevated Error Level Analysis (ELA) compression variance detected — preliminary screening recommends manual check for possible localized edits."
            )
            anomaly_score += 0.38

        if forensics["noise_inconsistency"] > 0.72:
            issues.append(
                "Uneven block-level edge/noise density detected across document regions — manual verification recommended."
            )
            anomaly_score += 0.25

        if extracted_text:
            text_issues, text_penalty = _validate_extracted_text(doc_type, extracted_text, student_name)
            issues.extend(text_issues)
            anomaly_score = min(1.0, anomaly_score + text_penalty)
        else:
            issues.append(
                "Visual image integrity checks completed; text-level OCR requires Tesseract binary or searchable PDF for full field parsing."
            )
    else:
        return {
            "status": "Invalid",
            "anomaly_score": 1.0,
            "ocr_engine": "format-validator",
            "extracted_text_preview": "",
            "issues": ["Unsupported file format. Only PDF, JPG, and PNG files are accepted."],
        }

    anomaly_score = round(min(1.0, anomaly_score), 3)

    if any("expired" in i.lower() or "not detected" in i.lower() for i in issues) and anomaly_score >= 0.65:
        status = "Invalid"
    elif anomaly_score >= 0.35 or is_duplicate_hash:
        status = "Suspicious"
    elif not issues:
        status = "Verified"
        issues = [
            "Preliminary OCR field checks and visual consistency screening passed without major anomalies. Remember: official portal verification still applies."
        ]
    else:
        status = "Verified"

    return {
        "status": status,
        "anomaly_score": anomaly_score,
        "ocr_engine": ocr_engine,
        "extracted_text_preview": extracted_text[:800],
        "issues": issues,
    }
