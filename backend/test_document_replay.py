"""OCR-002: exact-byte replay protection across requests, users and workers."""
import hashlib
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.security import get_current_user, require_admin
from app.db.database import Base, get_db
from app.db.models import ActivityLog, DocumentFingerprint, DocumentVerification, Notification, User
from app.routers import admin, documents

RAW = b"original test scan"
HASH = hashlib.sha256(RAW).hexdigest()


class ReplayTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        engine = create_engine("sqlite:///" + (root / "test.db").as_posix())
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        self.session = sessionmaker(bind=engine)

        def test_db():
            with self.session() as db:
                yield db

        app = FastAPI()
        app.include_router(documents.router)
        app.include_router(admin.router)
        app.dependency_overrides[get_db] = test_db
        self.student = User(id=1, email="student@example.test", full_name="Student")
        app.dependency_overrides[get_current_user] = lambda: self.student
        app.dependency_overrides[require_admin] = lambda: User(id=3, role="admin")
        self.client = self.enterContext(TestClient(app))
        self.screen = self.enterContext(patch.object(documents, "verify_uploaded_document"))
        self.screen.return_value = {
            "status": "Verified", "anomaly_score": 0, "ocr_engine": "tesseract-ocr+opencv",
            "extracted_text_preview": "Student university marks card 92 percent", "issues": [],
        }

    def upload(self, raw=RAW, name="marks.png", kind="marks_card", ephemeral=True):
        return self.client.post("/api/documents/verify",
            data={"document_type": kind, "ephemeral": str(ephemeral)},
            files={"file": (name, raw, "image/png")})

    def test_same_bytes_across_names_types_and_users(self):
        self.assertEqual(self.upload().status_code, 200)
        with patch.object(documents, "encrypt_bytes") as encrypt:
            self.assertEqual(self.upload(name="other.jpg", kind="bank_passbook",
                                         ephemeral=False).status_code, 409)
            encrypt.assert_not_called()
        self.student = User(id=2, email="second@example.test", full_name="Second")
        self.assertEqual(self.upload().status_code, 409)
        self.screen.assert_called_once()
        with self.session() as db:
            self.assertEqual(db.query(DocumentFingerprint).one().file_hash, HASH)
            for model in (DocumentVerification, ActivityLog, Notification):
                self.assertEqual(db.query(model).count(), 1)
        self.assertEqual(self.upload(RAW + b"new scan").status_code, 200)

    def test_delete_does_not_enable_replay(self):
        doc_id = self.upload().json()["id"]
        self.client.delete(f"/api/documents/{doc_id}").raise_for_status()
        self.assertEqual(self.upload().status_code, 409)
        self.screen.assert_called_once()

    def test_legacy_import_is_repeatable(self):
        self.upload().raise_for_status()
        with self.session() as db:
            db.query(DocumentFingerprint).delete()
            db.commit()
            documents.import_existing_fingerprints(db)
            documents.import_existing_fingerprints(db)
            self.assertEqual(db.query(DocumentFingerprint).count(), 1)
        self.assertEqual(self.upload().status_code, 409)

    def test_processing_failure_releases_claim(self):
        self.screen.side_effect = RuntimeError("interrupted")
        with self.assertRaisesRegex(RuntimeError, "interrupted"):
            self.upload()
        self.screen.side_effect = None
        self.assertEqual(self.upload().status_code, 200)

    def test_concurrent_claims_have_one_winner(self):
        start = Barrier(2, timeout=5)

        def worker():
            with self.session() as db:
                start.wait()
                try:
                    documents._claim_fingerprint(db, HASH)
                    db.commit()
                    return 200
                except HTTPException as exc:
                    return exc.status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(worker) for _ in range(2)]
            self.assertEqual(sorted(f.result() for f in futures), [200, 409])

    def test_manual_review_retries_have_no_extra_side_effects(self):
        doc_id = self.upload().json()["id"]
        request = f"/api/documents/{doc_id}/manual-review"
        decision = f"/api/admin/documents/{doc_id}/review"
        for _ in range(2):
            self.client.post(request, json={"reason": "review"}).raise_for_status()
        for _ in range(2):
            self.client.post(decision, json={"decision": "Approved"}).raise_for_status()
        again = self.client.post(request, json={"reason": "retry"})
        self.assertEqual(again.json()["admin_decision"], "Approved")
        self.assertEqual(self.client.post(decision, json={"decision": "Rejected"}).status_code, 409)
        with self.session() as db:
            self.assertEqual(db.query(Notification).count(), 2)
            self.assertEqual(db.query(ActivityLog).count(), 3)
