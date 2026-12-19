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


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.engine = Mock()
        self.engine.image_to_string.return_value = TEXT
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
        self.engine.image_to_string.assert_not_called()

    def test_ocr_exception_and_timeout(self):
        for failure in (FileNotFoundError(), RuntimeError("timeout")):
            self.engine.image_to_string.side_effect = failure
            self.assert_unverified(self.check())

    def test_invalid_results(self):
        for response in (None, False, 42, b"text", {}, [], "", "  \n\t", "...", "\x00marks", "\ufffd"):
            with self.subTest(response=response):
                self.engine.image_to_string.return_value = response
                self.assert_unverified(self.check())

    def test_image_success_and_duplicate_scoring(self):
        result = self.check()
        self.engine.image_to_string.assert_called_once()
        self.assertEqual(result["status"], "Verified")
        self.assertEqual(result["extracted_text_preview"], TEXT)
        self.assertEqual(self.check(duplicate=True)["status"], "Suspicious")

    def test_pdf_renders_and_runs_ocr_per_page(self):
        result = self.check(sample("PDF", 2), "marks.pdf")
        self.assertEqual(self.engine.image_to_string.call_count, 2)
        self.assertEqual(result["status"], "Verified")
        self.assertEqual(result["extracted_text_preview"], TEXT + "\n" + TEXT)

    def test_pdf_incomplete_or_invalid(self):
        self.engine.image_to_string.side_effect = [TEXT, "  "]
        self.assert_unverified(self.check(sample("PDF", 2), "marks.pdf"))
        self.assert_unverified(self.check(b"broken", "marks.pdf"))
        self.assert_unverified(self.check(sample("PDF", 7), "marks.pdf"))

    def test_embedded_text_is_not_ocr(self):
        with patch.object(verifier, "_extract_pdf_text", return_value=(TEXT, "pypdf")):
            self.assert_unverified(self.check(b"pdf", "marks.pdf"))
        self.assertFalse(verifier.has_ocr_evidence("opencv-forensics", TEXT))
        self.assertFalse(verifier.has_ocr_evidence(verifier.IMAGE_OCR, "   "))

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

        def upload():
            response = client.post("/api/documents/verify",
                data={"document_type": "marks_card", "ephemeral": "true"},
                files={"file": ("marks.png", self.png, "image/png")})
            self.assertEqual(response.status_code, 200)
            return response.json()

        self.engine.image_to_string.return_value = None
        result = upload()
        self.assert_unverified(result)
        self.assertTrue(result["manual_review_requested"])
        url = "/api/admin/documents/{}/review".format(result["id"])
        self.assertEqual(client.post(url, json={"decision": "Approved"}).status_code, 409)
        with session() as db:
            row = db.query(DocumentVerification).one()
            self.assertEqual(row.status, "Unable to Verify")
            self.assertIsNone(row.admin_decision)
        self.assertEqual(client.post(url, json={"decision": "Rejected"}).json()["status"], "Invalid")

        self.engine.image_to_string.return_value = TEXT
        second = upload()
        self.assertEqual(set(second), set(result))
        self.assertEqual(second["status"], "Suspicious")
        url = "/api/admin/documents/{}/review".format(second["id"])
        approved = client.post(url, json={"decision": "Approved"})
        self.assertEqual(approved.json()["status"], "Verified")
