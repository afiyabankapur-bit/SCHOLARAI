"""ADM-001: real authorization, conditional review writes and transactional audit."""
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.core.security import create_access_token
from app.db.database import Base, get_db
from app.db.models import ActivityLog, DocumentVerification, Notification, User
from app.routers import admin


class AdminReviewTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.engine = create_engine("sqlite:///" + (root / "review.db").as_posix())
        self.addCleanup(self.engine.dispose)
        Base.metadata.create_all(self.engine)
        self.session = sessionmaker(bind=self.engine)
        self.headers = {}
        with self.session() as db:
            for uid, role in [(1, "student"), (2, "admin"), (3, "admin"), (4, "admin")]:
                email = f"user{uid}@example.test"
                db.add(User(id=uid, email=email, role=role, is_active=uid != 4,
                            full_name="Reviewer", password_hash="unused", mobile="0000000000"))
                token = create_access_token(uid, role, email)
                self.headers[uid] = {"Authorization": "Bearer " + token}
            db.add(DocumentVerification(id=1, user_id=1, filename="test.png", file_hash="a"*64,
                document_type="marks_card", document_label="Marks", status="Suspicious",
                manual_review_requested=True, ocr_engine="tesseract-ocr+opencv",
                extracted_text_preview="Student university marks card 92 percent", issues_json="[]"))
            db.commit()

        def test_db():
            with self.session() as db:
                yield db

        app = FastAPI()
        app.include_router(admin.router)
        app.dependency_overrides[get_db] = test_db
        self.client = self.enterContext(TestClient(app))

    def decide(self, decision="Approved", reviewer=2, notes="Reviewed"):
        return self.client.post("/api/admin/documents/1/review", headers=self.headers.get(reviewer, {}),
                                json={"decision": decision, "notes": notes})

    def state(self, **values):
        with self.session() as db:
            db.query(DocumentVerification).update(values)
            db.commit()

    def effects(self, count):
        with self.session() as db:
            self.assertEqual(db.query(ActivityLog).count(), count)
            self.assertEqual(db.query(Notification).count(), count)

    def test_authorization_and_self_review(self):
        for actor, expected in [(0, 401), (1, 403), (4, 403)]:
            self.assertEqual(self.decide(reviewer=actor).status_code, expected)
        self.state(user_id=2)
        self.assertEqual(self.decide().status_code, 403)
        self.effects(0)

    def test_unrequested_unknown_and_inconsistent_states(self):
        self.assertEqual(self.decide("Pending Review").status_code, 400)
        for requested, status, decision in [
            (False, "Verified", None), (False, "Suspicious", "Pending Review"),
            (True, "Unknown", "Pending Review"), (True, "Invalid", "Approved"),
            (True, "Suspicious", "Unknown"),
        ]:
            self.state(manual_review_requested=requested, status=status, admin_decision=decision)
            self.assertEqual(self.decide().status_code, 409)
        self.effects(0)

    def test_pending_approval_retry_and_audit(self):
        self.state(admin_decision="Pending Review", status="Verified")
        first = self.decide()
        first.raise_for_status()
        self.assertEqual(self.decide().json(), first.json())
        self.assertEqual(self.decide(notes="replacement").status_code, 409)
        self.assertEqual(self.decide("Rejected").status_code, 409)
        self.effects(1)
        with self.session() as db:
            doc = db.get(DocumentVerification, 1)
            self.assertFalse(doc.manual_review_requested)
            self.assertEqual(doc.admin_notes, "Reviewed")
            log = db.query(ActivityLog).one()
            self.assertEqual((log.action, log.user_id), ("ADMIN_DOC_REVIEW", 2))
            self.assertIn("Approved", log.details)
        overview = self.client.get("/api/admin/overview", headers=self.headers[2])
        self.assertEqual(overview.json()["flagged_documents"], 0)

    def test_automatic_referral_requires_evidence(self):
        self.state(status="Unable to Verify", extracted_text_preview="")
        queue = self.client.get("/api/admin/documents", headers=self.headers[2]).json()["items"]
        self.assertTrue(queue[0]["can_review"])
        self.assertFalse(queue[0]["can_approve"])
        self.assertEqual(self.decide().status_code, 409)
        self.assertEqual(self.decide("Rejected").json()["status"], "Invalid")
        self.assertEqual(self.decide("Rejected").status_code, 200)
        self.assertEqual(self.decide().status_code, 409)
        self.effects(1)

    def test_audit_failure_rolls_back_decision(self):
        def fail_audit(conn, cursor, sql, params, context, many):
            if sql.startswith("INSERT INTO activity_logs"):
                raise RuntimeError("audit unavailable")

        event.listen(self.engine, "before_cursor_execute", fail_audit)
        with self.assertRaisesRegex(RuntimeError, "audit unavailable"):
            self.decide()
        event.remove(self.engine, "before_cursor_execute", fail_audit)
        self.effects(0)
        with self.session() as db:
            self.assertIsNone(db.get(DocumentVerification, 1).admin_decision)
        self.decide().raise_for_status()
        self.effects(1)

    def race(self, decisions):
        barrier = Barrier(2, timeout=5)

        def wait_for_both(conn, cursor, sql, params, context, many):
            if sql.startswith("UPDATE document_verifications"):
                barrier.wait()

        event.listen(self.engine, "before_cursor_execute", wait_for_both)
        with ThreadPoolExecutor(max_workers=2) as pool:
            requests = [pool.submit(self.decide, value, uid) for uid, value in enumerate(decisions, 2)]
            results = [job.result() for job in requests]
        self.effects(1)
        return sorted(result.status_code for result in results)

    def test_competing_admins(self):
        self.assertEqual(self.race(["Approved", "Rejected"]), [200, 409])

    def test_concurrent_identical_decisions(self):
        self.assertEqual(self.race(["Approved", "Approved"]), [200, 200])
