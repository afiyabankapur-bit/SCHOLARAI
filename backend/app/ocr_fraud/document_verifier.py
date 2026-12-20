import hashlib
import io
import os
import re
import sys
from datetime import datetime
from threading import Lock
from time import monotonic
from typing import Optional

import cv2
import numpy as np
from PIL import Image, ImageChops


def _tesseract_command() -> str:
    for key in ("TESSERACT_CMD", "TESSERACT_PATH"):
        command = os.getenv(key, "").strip()
        if command:
            return command

    windows_exe = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    if sys.platform == "win32" and os.path.isfile(windows_exe):
        return windows_exe
    return "tesseract"  # Let the OS search PATH as pytesseract normally does.


try:
    import pytesseract
except Exception as e:
    import traceback
    traceback.print_exc()
    _HAS_PYTESSERACT = False
else:
    pytesseract.pytesseract.tesseract_cmd = _tesseract_command()
    _HAS_PYTESSERACT = True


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


IMAGE_OCR = "tesseract-ocr+opencv"
IMAGE_OCR_NO_RESULT = "image-ocr-no-result"
PDF_OCR = "tesseract-ocr+pdfium"
_PDF_LOCK = Lock()  # PDFium must not be called concurrently from different threads.


def _usable_text(value: object) -> bool:
    return (
        isinstance(value, str)
        and any(c.isalnum() for c in value)
        and all(c.isprintable() or c.isspace() for c in value)
        and "\ufffd" not in value
    )


def has_ocr_evidence(engine: str, text: Optional[str]) -> bool:
    # Require the persisted preview to carry evidence for subsequent manual review.
    return engine in (IMAGE_OCR, PDF_OCR) and _usable_text(text) and _usable_text(text[:800])


def _recognize(image: Image.Image, timeout: float) -> str:
    if not _HAS_PYTESSERACT or timeout <= 0:
        return ""
    try:
        result = pytesseract.image_to_string(image, timeout=timeout)
    except Exception as e:
        import traceback
        traceback.print_exc()
        # Missing binary, timeout and OCR failures must never yield positive evidence.
        return ""
    return result.strip() if _usable_text(result) else ""


def _extract_pdf_text(raw: bytes) -> tuple[str, str]:
    # Embedded text is not OCR. Render and recognize every page within the existing cap.
    failure = ("", "pdf-ocr-unavailable")
    if not _HAS_PYTESSERACT:
        return failure
    deadline = monotonic() + 15
    pages = []
    try:
        import pypdfium2 as pdfium

        with _PDF_LOCK, pdfium.PdfDocument(raw) as document:
            if not 1 <= len(document) <= 6:
                return failure
            for index in range(len(document)):
                page = document[index]
                try:
                    scale = min(3.0, 3000 / max(page.get_size()))
                    bitmap = page.render(scale=scale)
                    try:
                        image = bitmap.to_pil().copy()
                    finally:
                        bitmap.close()
                finally:
                    page.close()
                with image:
                    text = _recognize(image, deadline - monotonic())
                if not text:
                    return failure
                pages.append(text)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return failure
    return "\n".join(pages), PDF_OCR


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

    ocr_text = _recognize(pil_img, timeout=15)
    # A working Tesseract can return no usable text, even on a readable image.
    ocr_engine = IMAGE_OCR if ocr_text else IMAGE_OCR_NO_RESULT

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
        # Non-HTTP callers must also stop before decoding or running OCR.
        return {
            "status": "Invalid",
            "anomaly_score": 1.0,
            "ocr_engine": "duplicate-check",
            "extracted_text_preview": "",
            "issues": ["This document has already been submitted."],
        }

    extracted_text = ""
    ocr_engine = "unknown"

    if ext == "pdf":
        extracted_text, ocr_engine = _extract_pdf_text(raw_bytes)
    elif ext in {"jpg", "jpeg", "png"}:
        forensics = _analyze_image_forensics(raw_bytes)
        ocr_engine = forensics.get("ocr_engine") or "unknown"
        extracted_text = forensics.get("ocr_text")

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
                "extracted_text_preview": extracted_text[:600] if has_ocr_evidence(ocr_engine, extracted_text) else "",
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

    else:
        return {
            "status": "Invalid",
            "anomaly_score": 1.0,
            "ocr_engine": "format-validator",
            "extracted_text_preview": "",
            "issues": ["Unsupported file format. Only PDF, JPG, and PNG files are accepted."],
        }

    # Evidence is mandatory regardless of how low the visual anomaly score is.
    expected_engine = PDF_OCR if ext == "pdf" else IMAGE_OCR
    if ocr_engine != expected_engine or not has_ocr_evidence(ocr_engine, extracted_text):
        issues.append("No valid OCR result. Retry with a clear image or a PDF of up to six readable pages.")
        return {
            "status": "Unable to Verify",
            "anomaly_score": round(min(1.0, anomaly_score), 3),
            "ocr_engine": "pdf-ocr-unavailable" if ext == "pdf" else IMAGE_OCR_NO_RESULT,
            "extracted_text_preview": "",
            "issues": issues,
        }

    text_issues, text_penalty = _validate_extracted_text(doc_type, extracted_text, student_name)
    issues.extend(text_issues)
    anomaly_score += text_penalty
    anomaly_score = round(min(1.0, anomaly_score), 3)

    if any("expired" in i.lower() or "not detected" in i.lower() for i in issues) and anomaly_score >= 0.65:
        status = "Invalid"
    elif anomaly_score >= 0.35:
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
