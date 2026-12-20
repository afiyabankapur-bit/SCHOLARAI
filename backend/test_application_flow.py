"""FLOW-001: student tracking, concurrent writes and the independent review workflow."""
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, inspect
from sqlalchemy.orm import sessionmaker

from app.core.security import create_access_token
from app.db.database import Base, get_db
from app.db.models import ActivityLog, Application, Notification, Scholarship, User, application_identity
from app.db.seed import SAMPLE_SCHOLARSHIPS
from app.routers import admin, applications, auth, documents, notifications


class ApplicationFlowTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.engine = create_engine("sqlite:///" + (root / "flow.db").as_posix())
        self.addCleanup(self.engine.dispose)
        Base.metadata.create_all(self.engine)
        self.session = sessionmaker(bind=self.engine)
        with self.session() as db:
            db.add(Scholarship(**dict(SAMPLE_SCHOLARSHIPS[0], last_date="2099-01-01")))
            db.commit()

        def test_db():
            with self.session() as db:
                yield db

        app = FastAPI()
        for module in (auth, applications, documents, admin, notifications):
            app.include_router(module.router)
        app.dependency_overrides[get_db] = test_db
        self.client = self.enterContext(TestClient(app))
        self.student = self.register("student@example.test")

    def register(self, email):
        response = self.client.post("/api/auth/register", json={
            "full_name": "Test Student", "email": email, "password": "student-password",
            "mobile": "0000000000",
        })
        response.raise_for_status()
        return {"Authorization": "Bearer " + response.json()["access_token"]}

    def track(self, **fields):
        return self.client.post("/api/applications", headers=self.student,
                                json={"scholarship_id": 1, **fields})

    def edit(self, status, **fields):
        return self.client.put("/api/applications/1", headers=self.student,
                               json={"status": status, **fields})

    def assert_events(self, count):
        with self.session() as db:
            self.assertEqual(db.query(Application).count(), 1)
            self.assertEqual(db.query(ActivityLog).filter_by(action="APPLICATION_TRACKED").count(), count)

    def test_retrack_preserves_dates_notes_and_reference(self):
        initial = self.track(status="Submitted", application_date="2026-10-01",
                             application_reference="ABC-123", notes="Student notes").json()
        for status in ("Application Started", "Submitted"):
            retry = self.track(status=status, application_date="2026-12-01", notes="default")
            self.assertEqual(retry.json(), initial)
        self.assert_events(1)

    def test_forward_progress_and_partial_updates(self):
        self.track(notes="keep").raise_for_status()
        self.track(status="Submitted", application_reference="REF").raise_for_status()
        result = self.edit("Under Review").json()
        self.assertEqual((result["notes"], result["application_reference"]), ("keep", "REF"))
        self.assertEqual(self.edit("Under Review").json(), result)
        self.assertEqual(self.edit("Approved", notes="").json()["notes"], "")
        self.assertEqual(self.edit("Rejected").status_code, 409)
        self.assertEqual(self.edit("Submitted").status_code, 409)
        self.assert_events(4)

    def test_invalid_status_and_stale_edits(self):
        self.assertEqual(self.track(status="Unknown").status_code, 422)
        self.track().raise_for_status()
        self.assertEqual(self.edit("Approved").status_code, 409)
        self.assertEqual(self.edit("Under Review").status_code, 409)
        self.assertEqual(self.edit("Submitted", expected_updated_at="stale").status_code, 409)
        self.assertEqual(self.edit("Nonexistent").status_code, 422)
        self.assert_events(1)

    def test_ownership_and_independent_students(self):
        self.track().raise_for_status()
        self.student = self.register("other@example.test")
        self.assertEqual(self.edit("Submitted").status_code, 404)
        self.assertEqual(self.client.delete("/api/applications/1", headers=self.student).status_code, 404)
        self.assertNotEqual(self.track().json()["id"], 1)

    def race(self, statement, actions):
        barrier = Barrier(2, timeout=5)

        def wait(conn, cursor, sql, params, context, many):
            if sql.startswith(statement):
                barrier.wait()

        event.listen(self.engine, "before_cursor_execute", wait)
        try:
            with ThreadPoolExecutor(max_workers=2) as pool:
                jobs = [pool.submit(action) for action in actions]
                return sorted(job.result().status_code for job in jobs)
        finally:
            event.remove(self.engine, "before_cursor_execute", wait)

    def test_concurrent_tracking(self):
        self.assertEqual(self.race("INSERT INTO applications", [self.track, self.track]), [200, 200])
        self.assert_events(1)

    def test_conflicting_final_outcomes(self):
        self.track(status="Submitted").raise_for_status()
        result = self.race("UPDATE applications", [
            lambda: self.edit("Approved"), lambda: self.edit("Rejected")])
        self.assertEqual(result, [200, 409])
        self.assert_events(2)

    def test_existing_database_index(self):
        application_identity.drop(self.engine)
        self.track().raise_for_status()
        applications.ensure_application_index(self.engine)
        applications.ensure_application_index(self.engine)
        indexes = inspect(self.engine).get_indexes("applications")
        self.assertTrue(any(i["unique"] and i["column_names"] == ["user_id", "scholarship_id"]
                            for i in indexes))
        self.assert_events(1)

    def test_registration_to_review_and_notifications(self):
        self.track().raise_for_status()
        submitted = self.edit("Submitted", notes="Portal submission").json()
        with patch.object(documents, "verify_uploaded_document", return_value={
            "status": "Suspicious", "anomaly_score": 0.4, "issues": ["Check scan"],
            "ocr_engine": "tesseract-ocr+opencv", "extracted_text_preview": "Student marks card",
        }):
            upload = self.client.post("/api/documents/verify", headers=self.student,
                data={"document_type": "marks_card", "ephemeral": "true"},
                files={"file": ("marks.png", b"test-scan", "image/png")})
        upload.raise_for_status()
        with self.session() as db:
            reviewer = User(full_name="Operator", email="review@example.test", mobile="0000000000",
                            password_hash="unused", role="admin")
            db.add(reviewer)
            db.commit()
            token = create_access_token(reviewer.id, reviewer.role, reviewer.email)
        review = "/api/admin/documents/{}/review".format(upload.json()["id"])
        for _ in range(2):
            response = self.client.post(review, headers={"Authorization": "Bearer " + token},
                                        json={"decision": "Approved"})
            self.assertEqual(response.json()["status"], "Verified")
            self.assertEqual(self.track().json(), submitted)
            notices = self.client.get("/api/notifications", headers=self.student).json()["items"]
            self.assertEqual(len(notices), 3)
            self.client.post("/api/notifications/read-all", headers=self.student).raise_for_status()
        with self.session() as db:
            self.assertEqual(db.query(Notification).filter_by(is_read=False).count(), 0)
        self.assert_events(2)
