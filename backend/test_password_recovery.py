"""AUTH-001 API regression tests. SMTP is mocked and all queries use SQLite in memory."""
import os
import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core import password_recovery as recovery
from app.db.database import Base, get_db
from app.db.models import User
from app.routers.auth import router

EMAIL = "student@example.test"


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite://", poolclass=StaticPool,
                               connect_args={"check_same_thread": False})
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        self.session = sessionmaker(bind=engine)
        self.enterContext(patch.object(recovery, "SessionLocal", self.session))
        self.enterContext(patch.dict(os.environ, SMTP_HOST="smtp.example.test",
                                     SMTP_USER="test", SMTP_PASSWORD="test", SMTP_FROM=EMAIL))
        smtp = self.enterContext(patch("smtplib.SMTP_SSL"))
        self.send = smtp.return_value.__enter__.return_value.send_message

        def test_db():
            with self.session() as db:
                yield db

        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_db] = test_db
        self.client = self.enterContext(TestClient(app))
        self.post("register", email=EMAIL, full_name="Test Student", mobile="0000000000",
                  password="original-password").raise_for_status()

    def post(self, action, **data):
        return self.client.post("/api/auth/" + action, json=data)

    def issue(self):
        response = self.post("forgot-password", email=EMAIL.upper())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.json()), {"message"})
        message = self.send.call_args.args[0]
        self.assertEqual(str(message["To"]), EMAIL)
        code = message.get_content().splitlines()[2]
        self.assertNotIn(code, response.text)
        with self.session() as db:
            self.assertEqual(db.query(User).one().reset_code, recovery.digest(code))
        return code

    def reset(self, code, email=EMAIL):
        return self.post("reset-password", email=email, reset_token=code,
                         new_password="replacement-password").status_code

    def test_single_use_and_login(self):
        code = self.issue()
        self.assertEqual(self.reset(code, "other@example.test"), 400)
        self.assertEqual(self.reset(code), 200)
        self.assertEqual(self.reset(code), 400)
        self.assertEqual(self.post("login", email=EMAIL, password="original-password").status_code, 401)
        self.assertEqual(self.post("login", email=EMAIL, password="replacement-password").status_code, 200)

    def test_replacement_expiry_and_legacy(self):
        first, second = self.issue(), self.issue()
        self.assertEqual(self.reset(first), 400)
        self.assertEqual(self.reset("ABC123"), 400)
        with patch.object(recovery, "time") as clock:
            clock.time.return_value = int(second[:8], 16)
            self.assertEqual(self.reset(second), 400)

    def test_generic_response(self):
        result = self.post("forgot-password", email=EMAIL)
        with self.session() as db:
            db.query(User).one().is_active = False
            db.commit()
        for email in (EMAIL, "unknown@example.test"):
            self.assertEqual(self.post("forgot-password", email=email).json(), result.json())
        self.send.assert_called_once()

    def test_unconfigured(self):
        with patch.dict(os.environ, SMTP_HOST=""):
            self.assertEqual(self.post("forgot-password", email=EMAIL).status_code, 503)
        self.send.assert_not_called()

    def test_delivery_failure(self):
        self.send.side_effect = OSError()
        with self.assertLogs(recovery.__name__, level="ERROR"):
            self.assertEqual(self.post("forgot-password", email=EMAIL).status_code, 200)
        with self.session() as db:
            self.assertIsNone(db.query(User).one().reset_code)

    def test_change_password_cancels_reset(self):
        code = self.issue()
        login = self.post("login", email=EMAIL, password="original-password").json()
        response = self.client.post("/api/auth/change-password",
            headers={"Authorization": "Bearer " + login["access_token"]},
            json={"current_password": "original-password", "new_password": "changed-password"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.reset(code), 400)
