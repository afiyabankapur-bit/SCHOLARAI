"""Regression coverage for normal startup and opt-in demo isolation."""
import os
import subprocess
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core import password_recovery as recovery
from app.core.config import DEMO_ADMIN, DEMO_MODE, DEMO_STUDENT
from app.core.security import create_access_token, hash_password
from app.db.database import Base, get_db
from app.db.models import Scholarship, User
from app.db.seed import seed_database
from app.routers.auth import router


class DemoAuthTests(unittest.TestCase):
    def setUp(self):
        self.assertFalse(DEMO_MODE, "Run these tests from a normal (non-demo) shell")
        engine = create_engine("sqlite://", poolclass=StaticPool,
                               connect_args={"check_same_thread": False})
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        self.session = sessionmaker(bind=engine)
        self.enterContext(patch.object(recovery, "SessionLocal", self.session))

        def test_db():
            with self.session() as db:
                yield db

        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_db] = test_db
        self.client = self.enterContext(TestClient(app))

    def test_normal_seed_preserves_catalog_without_accounts(self):
        with self.session() as db:
            seed_database(db)
            seed_database(db)
            self.assertGreater(db.query(Scholarship).count(), 0)
            self.assertEqual(db.query(User).count(), 0)

    def test_reserved_registration(self):
        for email in (DEMO_ADMIN, DEMO_STUDENT):
            response = self.client.post("/api/auth/register", json={
                "full_name": "Test Student", "email": email.upper(),
                "mobile": "0000000000", "password": "test-password",
            })
            self.assertEqual(response.status_code, 400)

    def test_existing_demo_users_cannot_authenticate_or_recover(self):
        for email, role in ((DEMO_ADMIN, "admin"), (DEMO_STUDENT, "student")):
            code = f"{int(time.time()) + 900:08x}-" + "a" * 32
            with self.session() as db:
                user = User(email=email, role=role, full_name="Legacy", mobile="0000000000",
                            password_hash=hash_password("changed-password"),
                            reset_code=recovery.digest(code))
                db.add(user)
                db.commit()
                token = create_access_token(user.id, role, email)
            login = self.client.post("/api/auth/login", json={
                "email": email.upper(), "password": "changed-password",
            })
            self.assertEqual(login.status_code, 401)
            me = self.client.get("/api/auth/me", headers={"Authorization": "Bearer " + token})
            self.assertEqual(me.status_code, 401)
            with patch.object(recovery, "send_code") as send:
                recovery.deliver_reset(email)
                send.assert_not_called()
            reset = self.client.post("/api/auth/reset-password", json={
                "email": email, "reset_token": code, "new_password": "other-password",
            })
            self.assertEqual(reset.status_code, 400)

    def test_real_admin_still_works(self):
        email = "operator@example.test"
        with self.session() as db:
            db.add(User(email=email, role="admin", full_name="Operator", mobile="0000000000",
                        password_hash=hash_password("test-password")))
            db.commit()
            seed_database(db)
        result = self.client.post("/api/auth/login", json={"email": email, "password": "test-password"})
        result.raise_for_status()
        token = result.json()["access_token"]
        me = self.client.get("/api/auth/me", headers={"Authorization": "Bearer " + token})
        self.assertEqual(me.json()["role"], "admin")

    def test_demo_process_ignores_production_resources(self):
        env = dict(os.environ, SCHOLARAI_MODE="demo", DATABASE_URL="mysql://unused",
                   JWT_SECRET_KEY="normal-secret", DOCUMENT_ENCRYPTION_KEY="unused",
                   GEMINI_API_KEY="unused")
        subprocess.run([sys.executable, "-B", "-c", """
from app.core.config import BASE_DIR, DATA_DIR, UPLOAD_DIR, settings
from app.core.password_recovery import mail_configured
from app.db.database import engine
from pathlib import Path
assert DATA_DIR != BASE_DIR and UPLOAD_DIR.parent == DATA_DIR
assert engine.dialect.name == "sqlite" and Path(engine.url.database).parent == DATA_DIR
assert settings.JWT_SECRET_KEY != "normal-secret"
assert settings.DOCUMENT_ENCRYPTION_KEY != "unused"
assert not settings.GEMINI_API_KEY and not mail_configured()
"""], cwd=Path(__file__).parent, env=env, check=True)
