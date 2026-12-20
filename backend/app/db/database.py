import atexit
import logging

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import APP_MODE, settings

logger = logging.getLogger("scholarai.db")
Base = declarative_base()


def _ensure_development_database(url):
    # Retain local MySQL bootstrapping without requiring production CREATE privileges.
    server = create_engine(url.set(database=""), connect_args={"connect_timeout": 3})
    try:
        name = server.dialect.identifier_preparer.quote_identifier(url.database)
        with server.begin() as conn:
            conn.exec_driver_sql(
                f"CREATE DATABASE IF NOT EXISTS {name} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
    finally:
        server.dispose()


def _sqlite_foreign_keys(connection, _):
    # SQLite ignores changes to foreign_keys inside an open transaction.
    previous = getattr(connection, "autocommit", None)
    if previous is not None:
        connection.autocommit = True
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        if connection.execute("PRAGMA foreign_keys").fetchone() != (1,):
            raise RuntimeError("SQLite foreign key enforcement is unavailable.")
    finally:
        if previous is not None:
            connection.autocommit = previous


def _create_engine(mode, db_url):
    if mode not in {"production", "development", "demo"}:
        raise RuntimeError("Invalid SCHOLARAI_MODE. Choose production, development or demo.")
    if not db_url:
        raise RuntimeError(f"DATABASE_URL is required in {mode} mode. No database fallback is enabled.")
    try:
        url = make_url(db_url)
    except (ArgumentError, ValueError, TypeError, KeyError) as exc:
        raise RuntimeError(f"Invalid DATABASE_URL in {mode} mode ({type(exc).__name__}).") from None
    backend = url.get_backend_name()
    if mode == "production" and backend != "mysql":
        raise RuntimeError("Production requires a MySQL DATABASE_URL. SQLite fallback is disabled.")
    if mode == "demo" and backend != "sqlite":
        raise RuntimeError("Demo mode requires isolated SQLite storage.")
    if backend not in {"mysql", "sqlite"}:
        raise RuntimeError("Unsupported DATABASE_URL. Use MySQL or explicit development SQLite.")
    if backend == "mysql" and not url.database:
        raise RuntimeError("MySQL DATABASE_URL must include a database name.")

    candidate = None
    try:
        if backend == "mysql":
            if mode == "development":
                _ensure_development_database(url)
            candidate = create_engine(
                url, connect_args={"connect_timeout": 3, "init_command": "SET SESSION foreign_key_checks=1"},
                pool_pre_ping=True, pool_recycle=1800, pool_timeout=5,
            )
        else:
            options = {"connect_args": {"check_same_thread": False}}
            if url.database in (None, "", ":memory:"):
                options["poolclass"] = StaticPool
            candidate = create_engine(url, **options)
            event.listen(candidate, "connect", _sqlite_foreign_keys)

        with candidate.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        if candidate is not None:
            candidate.dispose()
        # Connection exceptions may contain credentials. Report only the error class.
        raise RuntimeError(
            f"Database startup failed in {mode} mode: cannot connect to {backend} "
            f"({type(exc).__name__}). Check DATABASE_URL, server availability, database "
            "name and permissions. No fallback was attempted."
        ) from None

    logger.info("Connected to %s in %s mode.", backend, mode)
    return candidate, backend


engine, ACTIVE_DB_BACKEND = _create_engine(APP_MODE, settings.DATABASE_URL)
# Close the startup pool before temporary demo storage is removed.
atexit.register(engine.dispose)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
