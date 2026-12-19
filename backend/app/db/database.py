import logging
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import settings

logger = logging.getLogger("scholarai.db")
Base = declarative_base()


def _create_resilient_engine():
    db_url = settings.DATABASE_URL
    if db_url.startswith("mysql"):
        try:
            url_obj = make_url(db_url)
            db_name = url_obj.database
            # Ensure target MySQL database exists if server is reachable
            if db_name:
                server_url = url_obj.set(database=None)
                temp_engine = create_engine(
                    server_url,
                    connect_args={"connect_timeout": 3},
                    pool_pre_ping=True,
                )
                with temp_engine.connect() as conn:
                    conn.execute(
                        text(
                            f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
                            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                        )
                    )
                    conn.commit()
                temp_engine.dispose()

            mysql_engine = create_engine(
                db_url,
                connect_args={"connect_timeout": 3},
                pool_pre_ping=True,
                pool_recycle=1800,
            )
            with mysql_engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info("Connected to MySQL database successfully.")
            return mysql_engine, "mysql"
        except Exception as exc:
            logger.warning(
                "MySQL not reachable (%s). Falling back to SQLite (%s).",
                exc,
                settings.SQLITE_FALLBACK_URL,
            )

    sqlite_engine = create_engine(
        settings.SQLITE_FALLBACK_URL,
        connect_args={"check_same_thread": False},
    )
    return sqlite_engine, "sqlite"


engine, ACTIVE_DB_BACKEND = _create_resilient_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
