"""Non-destructive startup checks and idempotent index upgrades."""
from sqlalchemy import UniqueConstraint, inspect, select
from sqlalchemy.exc import SQLAlchemyError

from app.db.database import Base
from app.db.models import application_identity, history_indexes


def _index_present(engine, index):
    columns = list(index.columns.keys())
    for existing in inspect(engine).get_indexes(index.table.name):
        matches = (existing["column_names"] == columns
                   and bool(existing["unique"]) == index.unique
                   and existing.get("dialect_options", {}).get("sqlite_where") is None)
        if existing["name"] == index.name and not matches:
            raise RuntimeError(f"Database index {index.name} has an incompatible definition.")
        if matches:
            return True
    return False


def ensure_index(engine, index):
    if _index_present(engine, index):
        return
    try:
        index.create(engine)
    except SQLAlchemyError:
        # A second process may have installed the same index concurrently.
        if not _index_present(engine, index):
            raise RuntimeError(
                f"Cannot install database index {index.name}. Check for duplicates and DDL permissions."
            ) from None


def _validate_tables(conn):
    schema = inspect(conn)
    for table in Base.metadata.sorted_tables:
        name = table.name
        missing = set(table.columns.keys()) - {c["name"] for c in schema.get_columns(name)}
        if missing:
            raise RuntimeError(f"Database migration required. Missing columns in {name}: {sorted(missing)}")
        if schema.get_pk_constraint(name)["constrained_columns"] != list(table.primary_key.columns.keys()):
            raise RuntimeError(f"Database migration required. Incorrect primary key on {name}.")

        unique = {tuple(c["column_names"]) for c in schema.get_unique_constraints(name)}
        unique.update(tuple(i["column_names"]) for i in schema.get_indexes(name)
                      if i["unique"] and i.get("dialect_options", {}).get("sqlite_where") is None)
        required = [c for c in table.constraints if isinstance(c, UniqueConstraint)]
        required.extend(i for i in table.indexes if i.unique and i is not application_identity)
        for constraint in required:
            if tuple(constraint.columns.keys()) not in unique:
                raise RuntimeError(f"Database migration required. Missing unique constraint on {name}.")

        keys = schema.get_foreign_keys(name)
        for fk in table.foreign_keys:
            child, parent = fk.parent, fk.column
            if not any(key["constrained_columns"] == [child.name]
                       and key["referred_table"] == parent.table.name
                       and key["referred_columns"] == [parent.name] for key in keys):
                raise RuntimeError(f"Database migration required. Missing foreign key on {child}.")
            if conn.dialect.name == "mysql":
                # Enabling foreign_key_checks does not validate pre-existing rows.
                orphan = select(child).where(child.is_not(None), ~select(parent).where(parent == child).exists())
                if conn.execute(orphan.limit(1)).first():
                    raise RuntimeError(f"Orphaned records in {child}. Repair before starting.")


def initialize_schema(engine):
    Base.metadata.create_all(engine)
    with engine.connect() as conn:
        if conn.dialect.name == "sqlite":
            if conn.exec_driver_sql("PRAGMA foreign_keys").scalar() != 1:
                raise RuntimeError("SQLite foreign key enforcement is disabled.")
            violation = conn.exec_driver_sql("PRAGMA foreign_key_check").first()
            if violation:
                raise RuntimeError(f"Orphaned records in {violation[0]}. Repair before starting.")
        elif conn.exec_driver_sql("SELECT @@SESSION.foreign_key_checks").scalar() != 1:
            raise RuntimeError("MySQL foreign key enforcement is disabled.")
        _validate_tables(conn)

    # create_all skips indexes on tables that already existed.
    for index in (application_identity, *history_indexes):
        ensure_index(engine, index)
