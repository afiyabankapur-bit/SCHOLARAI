"""Run database initialization in fresh interpreters without the application's .env or data."""
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest


class DatabaseStartupTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        shutil.copytree(Path(__file__).parent / "app", self.root / "app",
                        ignore=shutil.ignore_patterns("__pycache__"))

    def start(self, mode, url, script="import app.db.database", error=None):
        env = os.environ.copy()
        for name, value in (("SCHOLARAI_MODE", mode), ("DATABASE_URL", url)):
            if value is None:
                env.pop(name, None)
            else:
                env[name] = value
        result = subprocess.run([sys.executable, "-B", "-c", script], cwd=self.root,
                                env=env, capture_output=True, text=True, timeout=30)
        self.assertFalse((self.root / "scholarai.db").exists(), "Unexpected fallback file")
        if error:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, result.stderr)
            self.assertNotIn("private-password", result.stderr)
        else:
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_missing_url(self):
        for mode in (None, "development"):
            with self.subTest(mode=mode):
                self.start(mode, None, error="DATABASE_URL is required")

    def test_production_rejects_sqlite_even_by_default(self):
        for mode in (None, "production"):
            with self.subTest(mode=mode):
                self.start(mode, "sqlite:///forbidden.db", error="Production requires a MySQL")
                self.assertFalse((self.root / "forbidden.db").exists())

    def test_invalid_configuration(self):
        for mode, url, error in [
            ("typo", "sqlite://", "Invalid SCHOLARAI_MODE"),
            ("production", "not-a-url", "Invalid DATABASE_URL"),
            ("production", "mysql+pymysql://localhost", "must include a database name"),
            ("development", "postgresql://localhost/test", "Unsupported DATABASE_URL"),
        ]:
            with self.subTest(mode=mode, url=url):
                self.start(mode, url, error=error)

    def test_unavailable_mysql_stops_application(self):
        # Reserve a local port without listening. No external database is contacted.
        with socket.socket() as unused:
            unused.bind(("127.0.0.1", 0))
            url = f"mysql+pymysql://test:private-password@127.0.0.1:{unused.getsockname()[1]}/test"
            for mode in ("production", "development"):
                with self.subTest(mode=mode):
                    self.start(mode, url, "import app.main",
                               error=f"Database startup failed in {mode} mode: cannot connect to mysql (OperationalError)")

    def test_production_checks_only_configured_mysql(self):
        self.start("production", "mysql+pymysql://localhost/test", """
from unittest.mock import patch
with patch("sqlalchemy.create_engine") as factory:
    from app.db.database import ACTIVE_DB_BACKEND
    assert ACTIVE_DB_BACKEND == "mysql"
    factory.assert_called_once()
    assert factory.call_args.args[0].database == "test"
    conn = factory.return_value.connect.return_value.__enter__.return_value
    conn.execute.assert_called_once()
    assert str(conn.execute.call_args.args[0]) == "SELECT 1"
""")

    def test_development_honors_explicit_path(self):
        self.start("development", "sqlite:///chosen.db", """
from app.db.database import ACTIVE_DB_BACKEND, engine
assert ACTIVE_DB_BACKEND == "sqlite"
engine.dispose()
""")
        self.assertTrue((self.root / "chosen.db").is_file())

    def test_demo_ignores_configured_url(self):
        self.start("demo", "sqlite:///forbidden.db", """
from pathlib import Path
from app.db.database import ACTIVE_DB_BACKEND, engine
from app.core.config import DATA_DIR
assert ACTIVE_DB_BACKEND == "sqlite"
assert Path(engine.url.database).parent == DATA_DIR != Path.cwd()
engine.dispose()
""")
        self.assertFalse((self.root / "forbidden.db").exists())
