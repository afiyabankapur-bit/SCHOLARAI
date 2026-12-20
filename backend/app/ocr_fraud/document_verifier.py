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


# Screening thresholds, independent of the visual anomaly score.
MIN_PAGE_CONFIDENCE = 60
MAX_IMAGE_PIXELS = 16_000_000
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


def _readable_preview(text: Optional[str]) -> bool:
    if not _usable_text(text):
        return False
    tokens = re.findall(r"[^\W_]+", text[:800].casefold())
    return len(set(tokens)) >= 3 and sum(map(len, tokens)) >= 12


def has_ocr_evidence(engine: str, text: Optional[str]) -> bool:
    return engine in (IMAGE_OCR, PDF_OCR) and _readable_preview(text)


def _sufficient_text(text: Optional[str]) -> bool:
    return _readable_preview(text) and len(" ".join(text.split())) >= 25


def redact_ocr_preview(text: str) -> str:
    # Mask long numeric identifiers only after validation, never in evidence used for scoring.
    return re.sub(r"(?<!\d)(?:\d[ -]?){7,}\d(?!\d)", lambda m: "********" + re.sub(r"\D", "", m[0])[-4:], text)


def _recognize(image: Image.Image, timeout: float) -> str:
    if not _HAS_PYTESSERACT or timeout <= 0:
        return ""
    try:
        # Use words and confidence from the same recognition pass. Blank layout
        # rows carry -1 in Tesseract TSV and are not recognized words.
        data = pytesseract.image_to_data(image, output_type="dict", timeout=timeout)
        if not isinstance(data, dict) or not all(isinstance(data.get(k), list) for k in ("text", "conf")):
            return ""
        if len(data["text"]) != len(data["conf"]):
            return ""
        words, scores = [], []
        for word, confidence in zip(data["text"], data["conf"]):
            if not isinstance(word, str):
                return ""
            if not word.strip():
                continue
            score = float(confidence)
            if not 0 <= score <= 100:
                return ""
            words.append(word.strip())
            if any(c.isalnum() for c in word):
                scores.append(score)
        if not scores or sum(scores) / len(scores) < MIN_PAGE_CONFIDENCE:
            return ""
        result = " ".join(words)
    except Exception as e:
        import traceback
        traceback.print_exc()
        # Missing binary, timeout and OCR failures must never yield positive evidence.
        return ""
    return result if _sufficient_text(result) else ""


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


def _analyze_image_forensics(raw: bytes, ext: str) -> dict:
    """
    Runs OpenCV + Pillow preliminary visual forensic checks:
    - Blur / Sharpness via Laplacian variance
    - Error Level Analysis (ELA) re-compression variance
    - Block-wise brightness / noise inconsistency (potential splice/text paste)
    - Optional Tesseract OCR if binary is present
    """
    # Check the header before allocating OpenCV and ELA buffers.
    with Image.open(io.BytesIO(raw), formats=("PNG", "JPEG")) as source:
        if source.format != ("PNG" if ext == "png" else "JPEG"):
            raise ValueError("Image format does not match the extension.")
        if source.width * source.height > MAX_IMAGE_PIXELS:
            raise ValueError("Image exceeds the pixel budget.")
        pil_img = source.convert("RGB")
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


_DATE = r"(\d{4}[-/.]\d{1,2}[-/.]\d{1,2}|\d{1,2}[-/.]\d{1,2}[-/.]\d{4})"
_EXPIRY = re.compile(
    r"\b(?:valid\s+(?:up\s*to|until|till|through|to)|expir(?:y|ation|es|ed)(?:\s+(?:date|on))?|date of expiry)\b"
    rf"\s*[:\-]?\s*{_DATE}?\b", re.IGNORECASE,
)
_ISSUE = re.compile(rf"\b(?:date of issue|issue date|issued(?: on)?)\s*[:\-]?\s*{_DATE}\b", re.IGNORECASE)


def _document_date(label: re.Match):
    raw = (label.group(1) or "").replace("/", "-").replace(".", "-")
    try:
        fmt = "%Y-%m-%d" if len(raw.split("-")[0]) == 4 else "%d-%m-%Y"
        return datetime.strptime(raw, fmt).date()
    except ValueError:
        return None


def _validity_issue(doc_type: str, text: str) -> Optional[str]:
    today = datetime.now().date()
    expiries = [_document_date(m) for m in _EXPIRY.finditer(text)]
    if any(expiry and expiry < today for expiry in expiries):
        return "The document has an expired validity date. Check the original."
    if None in expiries or len(set(expiries)) > 1:
        return "The expiry date could not be confirmed. Check the original."
    if not expiries and doc_type in {"income_certificate", "bonafide_certificate"}:
        # A year elsewhere on the page is not proof of expiry or renewal.
        issued = _ISSUE.search(text)
        date = _document_date(issued) if issued else None
        if not date or date > today or date.year < today.year - 2:
            return "Confirm the issue and validity dates before accepting this certificate."
    return None


def _validate_extracted_text(
    doc_type: str, text: str, student_name: Optional[str]
) -> tuple[list[str], float]:
    issues: list[str] = []
    penalty = 0.0
    low_text = text.casefold()

    # Require the full name, including initials, rather than a shared surname.
    def normalized(value: str) -> str:
        return " ".join(re.findall(r"[^\W_]+", value.casefold()))

    name = normalized(student_name or "")
    # An explicit applicant label takes precedence over a parent or signatory.
    applicant = re.search(r"\b(?:student|applicant|candidate)(?:'s)?\s+name\s*[:\-]?\s*", low_text)
    if not applicant:
        applicant = re.search(r"\bname\s*[:\-]\s*", low_text)
    if applicant:
        owner_matches = (normalized(low_text[applicant.end():]) + " ").startswith(name + " ")
    else:
        owner_matches = f" {name} " in f" {normalized(text)} "
    if len(name) < 2 or not owner_matches:
        issues.append("Applicant name could not be confirmed. Check document ownership.")
        penalty += 0.28

    validity = _validity_issue(doc_type, text)
    if validity:
        issues.append(validity)
        penalty += 0.32

    # Document-specific required fields
    if doc_type == "income_certificate":
        if not re.search(r"\bincome\b[^\d]{0,32}\d", low_text):
            issues.append("Expected income declaration not detected.")
            penalty += 0.35
        if not re.search(
            r"\b(?:cert(?:ificate)?|ref(?:erence)?|rd)\s*(?:no\.?|number|id)?\s*[:#-]?\s*"
            r"(?=[a-z0-9/-]*\d)[a-z0-9/-]{6,}\b", low_text
        ):
            issues.append("Certificate / Reference number format not clearly detected.")
            penalty += 0.20

    elif doc_type == "caste_certificate":
        if not re.search(r"\b(?:obc|sc|st|ews|scheduled caste|scheduled tribe|backward class)\b", low_text):
            issues.append("Expected Caste/Category Certificate fields not detected.")
            penalty += 0.35

    elif doc_type == "aadhaar_support":
        if not re.search(r"\b(?:\d{4}\s?\d{4}\s?\d{4}|xxxx\s?xxxx\s?\d{4}|\d{16})\b", low_text):
            issues.append("Valid 12-digit / masked Aadhaar or 16-digit VID pattern not detected.")
            penalty += 0.40

    elif doc_type == "marks_card":
        if not (re.search(r"\b(?:marks(?:heet|card)?|grades?|cgpa|percentage|result)\b", low_text)
                and re.search(r"\b\d{1,3}(?:\.\d+)?\b|\bgrade\s*[:\-]?\s*[a-f]\b", low_text)):
            issues.append("Academic marks or grade evidence not detected.")
            penalty += 0.35

    elif doc_type == "bonafide_certificate":
        if not re.search(r"\b(?:bona\s*fide|studying|enrolled|enrolment|enrollment)\b", low_text):
            issues.append("Bonafide enrollment confirmation terms not detected.")
            penalty += 0.35

    elif doc_type == "bank_passbook":
        if not re.search(r"\b[A-Z]{4}0[A-Z0-9]{6}\b", text.upper()):
            issues.append("Valid 11-character Indian IFSC code pattern (e.g., SBIN0001234) not detected.")
            penalty += 0.35

    elif doc_type == "disability_certificate":
        if not (re.search(r"\b(?:disability|udid|disabled)\b", low_text)
                and re.search(r"\b(?:100|\d{1,2})\s*%|\budid\s*[:#-]?\s*[a-z0-9]{6,}\b", low_text)):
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

    if doc_type not in DOC_LABELS:
        return {"status": "Invalid", "anomaly_score": 1.0, "ocr_engine": "format-validator",
                "extracted_text_preview": "", "issues": ["Unsupported document type."]}

    extracted_text = ""
    ocr_engine = "unknown"

    if ext == "pdf":
        extracted_text, ocr_engine = _extract_pdf_text(raw_bytes)
    elif ext in {"jpg", "jpeg", "png"}:
        try:
            forensics = _analyze_image_forensics(raw_bytes, ext)
        except (OSError, ValueError, SyntaxError, OverflowError, Image.DecompressionBombError, cv2.error):
            forensics = {"readable": False, "ocr_engine": "opencv-decode-failed"}
        ocr_engine = forensics.get("ocr_engine") or "unknown"
        extracted_text = forensics.get("ocr_text")

        if not forensics["readable"]:
            return {
                "status": "Unable to Verify",
                "anomaly_score": 0.5,
                "ocr_engine": ocr_engine,
                "extracted_text_preview": "",
                "issues": ["Upload a valid JPG or PNG matching its extension and no larger than 16 megapixels."],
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
    if ocr_engine != expected_engine or not _sufficient_text(extracted_text):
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
    elif text_issues:
        # A low anomaly score cannot resolve missing ownership or validity evidence.
        status = "Unable to Verify"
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
