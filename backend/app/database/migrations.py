"""Idempotent lightweight schema upgrade helper for existing SQLite / PostgreSQL databases."""

from typing import Dict, List, Tuple

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

# Table -> list of (column_name, sql_definition_sqlite_pg_compatible)
REQUIRED_COLUMNS: Dict[str, List[Tuple[str, str]]] = {
    "users": [
        ("token_version", "INTEGER DEFAULT 0 NOT NULL"),
        ("notify_high_risk", "BOOLEAN DEFAULT 1 NOT NULL"),
        ("notify_report_updates", "BOOLEAN DEFAULT 1 NOT NULL"),
        ("preferred_language", "VARCHAR(10) DEFAULT 'en' NOT NULL"),
        ("last_login_at", "DATETIME"),
        ("is_demo", "BOOLEAN DEFAULT 0 NOT NULL"),
    ],
    "transactions": [
        ("transaction_type", "VARCHAR(50) DEFAULT 'P2P'"),
        ("payment_description", "VARCHAR(500)"),
        ("is_demo", "BOOLEAN DEFAULT 0 NOT NULL"),
    ],
    "upi_identifiers": [
        ("is_demo", "BOOLEAN DEFAULT 0 NOT NULL"),
    ],
    "fraud_reports": [
        ("reported_url", "VARCHAR(1000)"),
        ("scam_message", "TEXT"),
        ("evidence_stored_name", "VARCHAR(255)"),
        ("evidence_content_type", "VARCHAR(100)"),
        ("evidence_size", "INTEGER"),
        ("duplicate_of_id", "INTEGER"),
        ("fingerprint", "VARCHAR(64)"),
        ("verification_status", "VARCHAR(50) DEFAULT 'UNVERIFIED'"),
        ("admin_notes", "TEXT"),
        ("reviewed_by", "INTEGER"),
        ("reviewed_at", "DATETIME"),
        ("is_demo", "BOOLEAN DEFAULT 0 NOT NULL"),
        ("updated_at", "DATETIME"),
    ],
    "risk_assessments": [
        ("explanation", "TEXT"),
        ("model_version", "VARCHAR(60) DEFAULT 'rule-v2.0'"),
        ("analysis_mode", "VARCHAR(40) DEFAULT 'HYBRID_ML'"),
        ("is_demo", "BOOLEAN DEFAULT 0 NOT NULL"),
    ],
}


def run_schema_upgrades(engine: Engine) -> None:
    """Add any newly introduced columns to pre-existing tables without dropping data."""
    dialect = engine.dialect.name
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())

    with engine.begin() as conn:
        for table_name, columns in REQUIRED_COLUMNS.items():
            if table_name not in existing_tables:
                continue
            existing_cols = {col["name"] for col in inspector.get_columns(table_name)}
            for col_name, col_def in columns:
                if col_name in existing_cols:
                    continue
                ddl_def = col_def
                if dialect == "postgresql":
                    ddl_def = (
                        ddl_def.replace("BOOLEAN DEFAULT 1", "BOOLEAN DEFAULT TRUE")
                        .replace("BOOLEAN DEFAULT 0", "BOOLEAN DEFAULT FALSE")
                        .replace("DATETIME", "TIMESTAMP")
                    )
                try:
                    conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {ddl_def}"))
                    print(f"[DB Migration] Added column {table_name}.{col_name}")
                except Exception as exc:
                    print(f"[DB Migration] Note adding {table_name}.{col_name}: {exc}")

        # Tag pre-existing seeded synthetic rows so analytics can cleanly distinguish demo vs live records
        if "transactions" in existing_tables:
            try:
                conn.execute(
                    text("UPDATE transactions SET is_demo = 1 WHERE transaction_ref LIKE 'UPI-SIM-%'")
                )
            except Exception:
                pass
        if "users" in existing_tables:
            try:
                conn.execute(
                    text(
                        "UPDATE users SET is_demo = 1 WHERE email LIKE '%.demo'"
                    )
                )
            except Exception:
                pass
        if "upi_identifiers" in existing_tables:
            try:
                conn.execute(
                    text("UPDATE upi_identifiers SET is_demo = 1 WHERE notes LIKE '%SYNTHETIC DEMO%'")
                )
            except Exception:
                pass
