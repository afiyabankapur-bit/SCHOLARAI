"""Database integrity checks on isolated files, never the configured application database."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy import event, inspect
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import sessionmaker

from app import main
from app.db import database, seed
from app.db.integrity import initialize_schema
from app.db.models import (
    ActivityLog, Application, SavedScholarship, Scholarship, User, application_identity, history_indexes,
)
from app.routers import admin, applications
from app.schemas import ApplicationUpdateRequest


class DatabaseIntegrityTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.engine, _ = database._create_engine("development", "sqlite:///" + (root / "qa.db").as_posix())
        self.addCleanup(self.engine.dispose)
        initialize_schema(self.engine)
        self.session = sessionmaker(self.engine, autoflush=False)

    def populate(self, model=Application):
        with self.session.begin() as db:
            db.add(User(full_name="QA", email="qa@example.test", mobile="0000000000", password_hash="unused"))
            db.add(Scholarship(**seed.SAMPLE_SCHOLARSHIPS[0]))
            db.flush()
            db.add(model(user_id=1, scholarship_id=1))

    def test_each_connection_enforces_foreign_keys(self):
        with self.engine.connect() as first, self.engine.connect() as second:
            for conn in (first, second):
                self.assertEqual(conn.exec_driver_sql("PRAGMA foreign_keys").scalar(), 1)
        with self.assertRaises(IntegrityError), self.session.begin() as db:
            db.add(Application(user_id=90, scholarship_id=80))
        self.populate()
        with self.session.begin() as db:
            db.delete(db.get(User, 1))
        with self.session() as db:
            self.assertEqual(db.query(Application).count(), 0)

    def test_reference_guard_and_audit(self):
        self.populate()
        actor = User(id=2)
        with self.session() as db:
            for model in (Application, SavedScholarship):
                with self.assertRaises(HTTPException) as refusal:
                    admin.delete_scholarship(1, actor, db)
                self.assertEqual(refusal.exception.status_code, 409)
                self.assertEqual(db.query(model).count(), 1)
                self.assertEqual(db.query(ActivityLog).count(), 0)
                db.query(model).delete()
                if model is Application:
                    db.add(SavedScholarship(user_id=1, scholarship_id=1))
                db.commit()
            self.assertTrue(admin.delete_scholarship(1, actor, db)["deleted"])
            self.assertEqual(db.query(ActivityLog).count(), 1)

    def test_failed_request_rolls_back_deletion_and_audit(self):
        self.populate()
        with self.session.begin() as db:
            db.query(Application).delete()
        with patch.object(database, "SessionLocal", self.session):
            dependency = database.get_db()
            db = next(dependency)
            with patch.object(db, "commit", side_effect=RuntimeError("audit failure")):
                with self.assertRaisesRegex(RuntimeError, "audit failure"):
                    try:
                        admin.delete_scholarship(1, User(id=2), db)
                    except RuntimeError as exc:
                        dependency.throw(exc)
        with self.session() as db:
            self.assertIsNotNone(db.get(Scholarship, 1))
            self.assertEqual(db.query(ActivityLog).count(), 0)

    def test_index_upgrade_preserves_existing_rows(self):
        self.populate()
        for index in (*history_indexes, application_identity):
            index.drop(self.engine)
        initialize_schema(self.engine)
        initialize_schema(self.engine)
        for index in (*history_indexes, application_identity):
            actual = inspect(self.engine).get_indexes(index.table.name)
            matches = [i for i in actual if i["column_names"] == list(index.columns.keys())]
            self.assertEqual(len(matches), 1)
            self.assertEqual(bool(matches[0]["unique"]), index.unique)
        with self.session() as db:
            self.assertEqual(db.query(Application).count(), 1)

    def test_wrong_unique_index_refused(self):
        application_identity.drop(self.engine)
        with self.engine.begin() as conn:
            conn.exec_driver_sql("CREATE INDEX uq_application_user_sch ON applications(user_id)")
        with self.assertRaisesRegex(RuntimeError, "incompatible definition"):
            initialize_schema(self.engine)

    def test_orphaned_history_is_preserved_and_reported(self):
        self.populate()
        with self.engine.connect() as conn:
            conn.exec_driver_sql("PRAGMA foreign_keys=OFF")
            conn.exec_driver_sql("DELETE FROM scholarships")
            conn.commit()
        self.engine.dispose()
        with self.assertRaisesRegex(RuntimeError, "Orphaned records in applications"):
            initialize_schema(self.engine)
        with self.session() as db:
            self.assertEqual(db.query(Application).count(), 1)

    def test_missing_columns_rejected(self):
        with self.engine.begin() as conn:
            conn.exec_driver_sql("ALTER TABLE applications RENAME COLUMN notes TO legacy_notes")
        with self.assertRaisesRegex(RuntimeError, "Missing columns in applications.*notes"):
            initialize_schema(self.engine)

    def test_seed_failure_is_atomic(self):
        def fail(*_):
            raise RuntimeError("audit failure")

        with self.session() as db, patch.object(seed, "DEMO_MODE", True):
            event.listen(ActivityLog, "before_insert", fail)
            try:
                with self.assertRaisesRegex(RuntimeError, "audit failure"):
                    seed.seed_database(db)
            finally:
                event.remove(ActivityLog, "before_insert", fail)
            self.assertEqual(db.query(Scholarship).count(), 0)
            self.assertEqual(db.query(User).count(), 0)
            seed.seed_database(db)
            self.assertEqual(db.query(Application).count(), 1)

    def test_unavailable_database_is_not_healthy(self):
        with patch.object(main.engine, "connect", side_effect=OperationalError("private", {}, Exception())):
            with self.assertRaises(HTTPException) as failure:
                main.health_check()
        self.assertEqual(failure.exception.status_code, 503)
        self.assertNotIn("private", failure.exception.detail)

    def test_second_precision_edit_cannot_reuse_version(self):
        self.populate()
        with self.session() as db:
            row = db.get(Application, 1)
            row.updated_at = row.updated_at.replace(microsecond=0)
            db.commit()
            previous = row.updated_at.isoformat()
            edit = ApplicationUpdateRequest(status=row.status, notes="first", expected_updated_at=previous)
            with patch.object(self.engine.dialect, "name", "mysql"):
                saved = applications._apply_edit(db, row, db.get(Scholarship, 1), edit)
                self.assertGreater(saved["updated_at"], previous)
                edit.notes = "stale"
                with self.assertRaises(HTTPException) as stale:
                    applications._apply_edit(db, row, db.get(Scholarship, 1), edit)
                self.assertEqual(stale.exception.status_code, 409)


class StartupTests(unittest.IsolatedAsyncioTestCase):
    async def test_normal_startup_does_not_reseed_empty_catalog(self):
        engine, _ = database._create_engine("development", "sqlite://")
        self.addCleanup(engine.dispose)
        sessions = sessionmaker(engine)
        with patch.object(main, "engine", engine), patch.object(main, "SessionLocal", sessions), \
                patch.object(main, "DEMO_MODE", False):
            for _ in range(2):
                async with main.lifespan(main.app):
                    with sessions() as db:
                        self.assertEqual(db.query(Scholarship).count(), 0)
                    self.assertEqual(main.health_check()["status"], "ok")
