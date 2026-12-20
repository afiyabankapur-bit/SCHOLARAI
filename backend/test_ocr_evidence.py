"""OCR-001: exercise real image/PDF decoding and simulate the Tesseract boundary."""
import io
import unittest
from unittest.mock import Mock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import get_current_user, require_admin
from app.db.database import Base, get_db
from app.db.models import DocumentVerification, User
from app.ocr_fraud import document_verifier as verifier
from app.routers import admin, documents

TEXT = "Student A University marks card semester grade 91"


def ocr_data(text=TEXT, confidence=95):
    words = text.split(" ")
    return {"text": ["", *words], "conf": [-1, *([confidence] * len(words))]}


def sample(fmt="PNG", pages=1):
    image = Image.new("RGB", (500, 350), "white")
    draw = ImageDraw.Draw(image)
    for y in range(5, 340, 20):
        draw.text((10, y), TEXT, fill="black")
    stream = io.BytesIO()
    if fmt == "PDF":
        image.save(stream, fmt, save_all=True, append_images=[image] * (pages - 1))
    else:
        image.save(stream, fmt)
    return stream.getvalue()


class TesseractCommandTests(unittest.TestCase):
    def test_environment_precedence(self):
        with patch.dict("os.environ", TESSERACT_CMD=" custom ", TESSERACT_PATH="/opt/tesseract"), \
                patch("sys.platform", "win32"), patch("os.path.isfile") as exists:
            self.assertEqual(verifier._tesseract_command(), "custom")
            with patch.dict("os.environ", TESSERACT_CMD=" "):
                self.assertEqual(verifier._tesseract_command(), "/opt/tesseract")
            exists.assert_not_called()

    def test_windows_installation_or_path(self):
        exe = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
        with patch.dict("os.environ", TESSERACT_CMD="", TESSERACT_PATH=""), \
                patch("sys.platform", "win32"), patch("os.path.isfile", return_value=True) as exists:
            self.assertEqual(verifier._tesseract_command(), exe)
            exists.assert_called_once_with(exe)
            exists.return_value = False
            self.assertEqual(verifier._tesseract_command(), "tesseract")

    def test_linux_and_macos_use_path(self):
        for platform in ("linux", "darwin"):
            with self.subTest(platform=platform), patch("sys.platform", platform), \
                    patch.dict("os.environ", TESSERACT_CMD="", TESSERACT_PATH=""), \
                    patch("os.path.isfile") as exists:
                self.assertEqual(verifier._tesseract_command(), "tesseract")
                exists.assert_not_called()


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.engine = Mock()
        self.engine.image_to_data.return_value = ocr_data()
        self.enterContext(patch.object(verifier, "pytesseract", self.engine, create=True))
        self.enterContext(patch.object(verifier, "_HAS_PYTESSERACT", True))
        self.png = sample()

    def check(self, raw=None, name="marks.png", duplicate=False):
        return verifier.verify_uploaded_document(
            raw_bytes=self.png if raw is None else raw, filename=name,
            student_name="Student A", doc_type="marks_card", is_duplicate_hash=duplicate,
        )

    def assert_unverified(self, result):
        self.assertEqual(result["status"], "Unable to Verify")
        self.assertEqual(result["extracted_text_preview"], "")
        self.assertTrue(result["issues"])

    def test_missing_ocr_module(self):
        with patch.object(verifier, "_HAS_PYTESSERACT", False):
            self.assert_unverified(self.check())
            self.assert_unverified(self.check(sample("PDF"), "marks.pdf"))
        self.engine.image_to_data.assert_not_called()

    def test_ocr_exception_and_timeout(self):
        for failure in (FileNotFoundError(), RuntimeError("timeout")):
            self.engine.image_to_data.side_effect = failure
            self.assert_unverified(self.check())

    def test_invalid_results(self):
        for response in (None, False, 42, b"text", {}, [], "", "  \n\t", "...", "\x00marks", "\ufffd"):
            with self.subTest(response=response):
                self.engine.image_to_data.return_value = ocr_data(response) if isinstance(response, str) else response
                self.assert_unverified(self.check())

    def test_image_success_and_duplicate_rejection(self):
        result = self.check()
        self.engine.image_to_data.assert_called_once()
        self.assertEqual(result["ocr_engine"], verifier.IMAGE_OCR)
        self.assertEqual(result["status"], "Verified")
        self.assertEqual(result["extracted_text_preview"], TEXT)
        self.assertEqual(self.check(duplicate=True)["status"], "Invalid")
        self.engine.image_to_data.assert_called_once()

    def test_pdf_renders_and_runs_ocr_per_page(self):
        result = self.check(sample("PDF", 2), "marks.pdf")
        self.assertEqual(result["ocr_engine"], verifier.PDF_OCR)
        self.assertEqual(self.engine.image_to_data.call_count, 2)
        self.assertEqual(result["status"], "Verified")
        self.assertEqual(result["extracted_text_preview"], TEXT + "\n" + TEXT)

    def test_pdf_incomplete_or_invalid(self):
        self.engine.image_to_data.side_effect = [ocr_data(), ocr_data("  ")]
        self.assert_unverified(self.check(sample("PDF", 2), "marks.pdf"))
        self.assert_unverified(self.check(b"broken", "marks.pdf"))
        self.assert_unverified(self.check(sample("PDF", 7), "marks.pdf"))

    def test_embedded_text_is_not_ocr(self):
        with patch.object(verifier, "_extract_pdf_text", return_value=(TEXT, "pypdf")):
            self.assert_unverified(self.check(b"pdf", "marks.pdf"))
        self.assertFalse(verifier.has_ocr_evidence("opencv-forensics", TEXT))
        self.assertFalse(verifier.has_ocr_evidence(verifier.IMAGE_OCR, "   "))

    def test_sparse_evidence_all_types(self):
        for kind in verifier.DOC_LABELS:
            for text in ("X", "Student A", "marks " * 12, "1" * 50):
                with self.subTest(kind=kind, text=text):
                    self.assert_unverified(self.screen(kind, text))
        self.assertFalse(verifier.has_ocr_evidence(verifier.IMAGE_OCR, "X"))

    def screen(self, kind="marks_card", text=TEXT, owner="Student A"):
        with patch.object(verifier, "_extract_pdf_text", return_value=(text, verifier.PDF_OCR)):
            return verifier.verify_uploaded_document(
                raw_bytes=b"fixture", filename="test.pdf", student_name=owner,
                doc_type=kind, is_duplicate_hash=False,
            )

    def test_supported_document_evidence(self):
        samples = {
            "marks_card": TEXT,
            "income_certificate": "Student A Annual income Rs 30000 Cert No RD123456 Valid till 01/01/2099",
            "caste_certificate": "Student A Caste certificate category OBC",
            "bonafide_certificate": "Student A enrolled at college Expires on 2099-01-01",
            "bank_passbook": "Student A Savings bank IFSC SBIN0001234",
            "aadhaar_support": "Student A Aadhaar XXXX XXXX 1234",
            "disability_certificate": "Student A UDID Disability Certificate 45%",
        }
        for kind, text in samples.items():
            with self.subTest(kind=kind):
                self.assertEqual(self.screen(kind, text)["status"], "Verified")

    def test_low_or_missing_confidence(self):
        for result in (ocr_data(confidence=20), ocr_data(confidence=-1), ocr_data(confidence=101),
                       ocr_data(confidence="NaN"), {"text": [TEXT]}, {"text": [TEXT], "conf": []}):
            self.engine.image_to_data.return_value = result
            self.assert_unverified(self.check())
        self.engine.image_to_data.side_effect = [ocr_data(), ocr_data(confidence=10)]
        self.assert_unverified(self.check(sample("PDF", 2), "marks.pdf"))

    def test_owner_must_match_whole_name(self):
        wrong = "Applicant Name: Student B Parent: Student A university grade 91"
        self.assertEqual(self.screen(text=wrong)["status"], "Unable to Verify")
        for owner in ("Student B", "Stud", "", None):
            result = self.screen(text=TEXT, owner=owner)
            self.assertEqual(result["status"], "Unable to Verify")
            self.assertEqual(result["anomaly_score"], 0.28)
        self.assertEqual(self.screen(text=TEXT, owner="STUDENT  A.")["status"], "Verified")

    def test_validity_uses_labeled_dates(self):
        text = "Student A Bonafide Certificate enrolled in college "
        for ending in ("Valid until 2001-12-31 other year 2099", "Expiry date: 01/01/2000",
                       "Expires: illegible", "Valid till 31.02.2099", "2001 and 2099"):
            with self.subTest(ending=ending):
                result = self.screen("bonafide_certificate", text + ending)
                self.assertEqual(result["status"], "Unable to Verify")
                self.assertEqual(result["anomaly_score"], 0.32)
        valid = self.screen("bonafide_certificate", text + "Founded 1901. Valid until 31/12/2099")
        self.assertEqual(valid["status"], "Verified")

    def test_issued_year_must_be_labeled(self):
        from datetime import date

        text = "Student A enrolled at university "
        year = str(date.today().year)
        self.assertEqual(self.screen("bonafide_certificate", text + "Class " + year)["status"],
                         "Unable to Verify")
        self.assertEqual(self.screen("bonafide_certificate", text + "Issued on 01/01/" + year)["status"],
                         "Verified")

    def test_type_specific_evidence(self):
        for kind in verifier.DOC_LABELS:
            with self.subTest(kind=kind):
                result = self.screen(kind, "Student A unrelated statement about university history")
                self.assertNotEqual(result["status"], "Verified")
        self.assertEqual(self.screen("unknown", TEXT)["status"], "Invalid")

    def test_image_header_and_decoder_failures(self):
        self.assert_unverified(self.check(sample("JPEG"), "misnamed.png"))
        self.assert_unverified(self.check(b"broken"))
        with patch.object(verifier, "MAX_IMAGE_PIXELS", 1), patch.object(verifier.cv2, "imdecode") as decode:
            self.assert_unverified(self.check())
            decode.assert_not_called()
        with patch.object(verifier.cv2, "imdecode", side_effect=verifier.cv2.error("decode")):
            self.assert_unverified(self.check())
        self.engine.image_to_data.assert_not_called()

    def test_legacy_image_report_preserves_forensics_and_stored_evidence(self):
        from datetime import datetime

        legacy = "opencv-forensics (tesseract binary unavailable)"
        row = DocumentVerification(
            created_at=datetime.now(), ocr_engine=legacy, extracted_text_preview="",
            status="Unable to Verify", anomaly_score=0.38,
            issues_json='["ELA warning", "Visual image integrity checks completed; text-level OCR '
                        'requires Tesseract binary or searchable PDF for full field parsing."]',
        )
        report = documents._serialize_doc(row)
        self.assertEqual(report["ocr_engine"], "opencv-forensics")
        self.assertEqual(report["issues"][0], "ELA warning")
        self.assertIn("No OCR text", report["issues"][1])
        self.assertEqual(report["anomaly_score"], row.anomaly_score)
        self.assertEqual(report["status"], row.status)
        self.assertEqual(row.ocr_engine, legacy)
        self.assertFalse(verifier.has_ocr_evidence(report["ocr_engine"], report["extracted_text_preview"]))
        self.engine.image_to_data.assert_not_called()

    def test_upload_and_admin_review_contract(self):
        engine = create_engine("sqlite://", poolclass=StaticPool,
                               connect_args={"check_same_thread": False})
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        session = sessionmaker(bind=engine)

        def test_db():
            with session() as db:
                yield db

        app = FastAPI()
        app.include_router(documents.router)
        app.include_router(admin.router)
        app.dependency_overrides[get_db] = test_db
        app.dependency_overrides[get_current_user] = lambda: User(
            id=1, full_name="Student A", email="test@example.test")
        app.dependency_overrides[require_admin] = lambda: User(id=2, role="admin")
        client = self.enterContext(TestClient(app))

        invalid = client.post("/api/documents/verify",
            data={"document_type": "unsupported"},
            files={"file": ("marks.png", self.png, "image/png")})
        self.assertEqual(invalid.status_code, 400)

        def upload(raw, filename="marks.png"):
            response = client.post("/api/documents/verify",
                data={"document_type": "marks_card", "ephemeral": "true"},
                files={"file": (filename, raw, "image/jpeg" if filename.endswith(".jpg") else "image/png")})
            self.assertEqual(response.status_code, 200)
            return response.json()

        self.engine.image_to_data.return_value = None
        result = upload(self.png)
        self.assert_unverified(result)
        self.assertTrue(result["manual_review_requested"])
        url = "/api/admin/documents/{}/review".format(result["id"])
        self.assertEqual(client.post(url, json={"decision": "Approved"}).status_code, 409)
        with session() as db:
            row = db.query(DocumentVerification).one()
            self.assertEqual(row.status, "Unable to Verify")
            self.assertIsNone(row.admin_decision)
        self.assertEqual(client.post(url, json={"decision": "Rejected"}).json()["status"], "Invalid")

        self.engine.image_to_data.return_value = ocr_data(TEXT + " ID 1234 5678 9012")
        # Use a different scan for the evidence-backed approval case.
        second = upload(sample("JPEG"), "marks.jpg")
        self.assertEqual(set(second), set(result))
        self.assertTrue(second["extracted_text_preview"])
        self.assertNotIn("1234", second["extracted_text_preview"])
        self.assertIn("9012", second["extracted_text_preview"])
        url = "/api/admin/documents/{}/review".format(second["id"])
        client.post("/api/documents/{}/manual-review".format(second["id"]),
                    json={"reason": "Check OCR evidence"}).raise_for_status()
        approved = client.post(url, json={"decision": "Approved"})
        self.assertEqual(approved.json()["status"], "Verified")
if __name__ == "__main__":
    unittest.main(verbosity=2)
