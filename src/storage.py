"""SQLite persistence for investigation records and audit-style metadata."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional


DB_PATH = Path("data/oos_investigations.db")


SCHEMA = """
CREATE TABLE IF NOT EXISTS investigations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    investigation_id TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    record_version INTEGER NOT NULL,
    record_status TEXT NOT NULL,
    product_name TEXT NOT NULL,
    batch_no TEXT NOT NULL,
    test_name TEXT NOT NULL,
    method_id TEXT NOT NULL,
    analyst TEXT NOT NULL,
    instrument TEXT NOT NULL,
    observed_result REAL NOT NULL,
    lower_limit REAL NOT NULL,
    upper_limit REAL NOT NULL,
    unit TEXT NOT NULL,
    result_status TEXT NOT NULL,
    result_direction TEXT NOT NULL,
    trend_status TEXT NOT NULL,
    risk_level TEXT NOT NULL,
    risk_score INTEGER NOT NULL,
    risk_band TEXT NOT NULL,
    probable_root_cause TEXT NOT NULL,
    phase1_conclusion TEXT NOT NULL,
    retest_decision TEXT NOT NULL,
    prepared_by TEXT NOT NULL,
    qa_reviewer TEXT NOT NULL,
    qa_decision TEXT NOT NULL,
    responses_json TEXT NOT NULL,
    evidence_json TEXT NOT NULL,
    trend_json TEXT NOT NULL,
    attached_files_json TEXT NOT NULL DEFAULT '{}',
    e_signature_json TEXT NOT NULL DEFAULT '{}',
    capa_json TEXT NOT NULL DEFAULT '{}',
    current_user TEXT NOT NULL DEFAULT '',
    user_role TEXT NOT NULL DEFAULT '',
    report_markdown TEXT NOT NULL
);
"""


AUDIT_SCHEMA = """
CREATE TABLE IF NOT EXISTS audit_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    investigation_id TEXT NOT NULL,
    event_time TEXT NOT NULL,
    actor TEXT NOT NULL,
    role TEXT NOT NULL,
    action TEXT NOT NULL,
    reason TEXT NOT NULL,
    old_value TEXT NOT NULL,
    new_value TEXT NOT NULL
);
"""


CAPA_SCHEMA = """
CREATE TABLE IF NOT EXISTS capa_actions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    capa_id TEXT NOT NULL UNIQUE,
    investigation_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    owner TEXT NOT NULL,
    due_date TEXT NOT NULL,
    status TEXT NOT NULL,
    root_cause TEXT NOT NULL,
    corrective_action TEXT NOT NULL,
    preventive_action TEXT NOT NULL
);
"""


def init_db(db_path: Path = DB_PATH) -> Path:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute(SCHEMA)
        conn.execute(AUDIT_SCHEMA)
        conn.execute(CAPA_SCHEMA)
        _migrate_investigations(conn)
        conn.commit()
    return db_path


def next_investigation_id(db_path: Path = DB_PATH, prefix: str = "OOS") -> str:
    init_db(db_path)
    year = datetime.now().year
    pattern = f"{prefix}-{year}-%"
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT investigation_id FROM investigations WHERE investigation_id LIKE ? ORDER BY id DESC LIMIT 1",
            (pattern,),
        ).fetchone()
    if not row:
        return f"{prefix}-{year}-0001"

    try:
        next_number = int(str(row[0]).split("-")[-1]) + 1
    except ValueError:
        next_number = 1
    return f"{prefix}-{year}-{next_number:04d}"


def save_investigation(record: Dict[str, Any], db_path: Path = DB_PATH) -> str:
    init_db(db_path)
    now = _now()
    investigation_id = record.get("investigation_id") or next_investigation_id(db_path)
    stored = {
        **record,
        "investigation_id": investigation_id,
        "created_at": record.get("created_at") or now,
        "updated_at": now,
        "record_version": int(record.get("record_version") or 1),
        "record_status": record.get("record_status") or "Draft",
        "responses_json": _json(record.get("responses_json", record.get("responses", {}))),
        "evidence_json": _json(record.get("evidence_json", record.get("evidence", {}))),
        "trend_json": _json(record.get("trend_json", record.get("trend", {}))),
        "attached_files_json": _json(record.get("attached_files_json", record.get("attached_files", {}))),
        "e_signature_json": _json(record.get("e_signature_json", record.get("e_signature", {}))),
        "capa_json": _json(record.get("capa_json", record.get("capa", {}))),
    }
    columns = [
        "investigation_id",
        "created_at",
        "updated_at",
        "record_version",
        "record_status",
        "product_name",
        "batch_no",
        "test_name",
        "method_id",
        "analyst",
        "instrument",
        "observed_result",
        "lower_limit",
        "upper_limit",
        "unit",
        "result_status",
        "result_direction",
        "trend_status",
        "risk_level",
        "risk_score",
        "risk_band",
        "probable_root_cause",
        "phase1_conclusion",
        "retest_decision",
        "prepared_by",
        "qa_reviewer",
        "qa_decision",
        "responses_json",
        "evidence_json",
        "trend_json",
        "attached_files_json",
        "e_signature_json",
        "capa_json",
        "current_user",
        "user_role",
        "report_markdown",
    ]
    placeholders = ", ".join("?" for _ in columns)
    sql = f"INSERT INTO investigations ({', '.join(columns)}) VALUES ({placeholders})"
    values = [stored[column] if column in stored else _default_for(column) for column in columns]
    with sqlite3.connect(db_path) as conn:
        conn.execute(sql, values)
        conn.commit()
    return investigation_id


def list_investigations(limit: int = 100, db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    init_db(db_path)
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT investigation_id, created_at, record_status, product_name, batch_no, test_name,
                   result_status, trend_status, risk_score, risk_band, qa_decision, user_role
            FROM investigations
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def get_investigation(investigation_id: str, db_path: Path = DB_PATH) -> Optional[Dict[str, Any]]:
    init_db(db_path)
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT * FROM investigations WHERE investigation_id = ?",
            (investigation_id,),
        ).fetchone()
    if not row:
        return None
    record = dict(row)
    for key in ("responses_json", "evidence_json", "trend_json", "attached_files_json", "e_signature_json", "capa_json"):
        record[key] = json.loads(record[key] or "{}")
    return record


def dashboard_stats(db_path: Path = DB_PATH) -> Dict[str, int]:
    init_db(db_path)
    with sqlite3.connect(db_path) as conn:
        total = conn.execute("SELECT COUNT(*) FROM investigations").fetchone()[0]
        oos = conn.execute(
            "SELECT COUNT(*) FROM investigations WHERE result_status LIKE 'OOS%'"
        ).fetchone()[0]
        oot = conn.execute(
            "SELECT COUNT(*) FROM investigations WHERE trend_status = 'Possible OOT'"
        ).fetchone()[0]
        high_risk = conn.execute(
            "SELECT COUNT(*) FROM investigations WHERE risk_band IN ('High', 'Critical')"
        ).fetchone()[0]
        signed = conn.execute(
            "SELECT COUNT(*) FROM investigations WHERE e_signature_json LIKE '%\"signed\": true%'"
        ).fetchone()[0]
        capa_open = conn.execute(
            "SELECT COUNT(*) FROM capa_actions WHERE status NOT IN ('Closed', 'Cancelled')"
        ).fetchone()[0]
    return {"total": total, "oos": oos, "oot": oot, "high_risk": high_risk, "signed": signed, "capa_open": capa_open}


def save_audit_event(
    investigation_id: str,
    actor: str,
    role: str,
    action: str,
    reason: str = "",
    old_value: str = "",
    new_value: str = "",
    db_path: Path = DB_PATH,
) -> None:
    init_db(db_path)
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO audit_events (
                investigation_id, event_time, actor, role, action, reason, old_value, new_value
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (investigation_id, _now(), actor, role, action, reason, old_value, new_value),
        )
        conn.commit()


def list_audit_events(investigation_id: Optional[str] = None, limit: int = 200, db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    init_db(db_path)
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        if investigation_id:
            rows = conn.execute(
                """
                SELECT * FROM audit_events
                WHERE investigation_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (investigation_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM audit_events ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
    return [dict(row) for row in rows]


def next_capa_id(db_path: Path = DB_PATH) -> str:
    init_db(db_path)
    year = datetime.now().year
    pattern = f"CAPA-{year}-%"
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT capa_id FROM capa_actions WHERE capa_id LIKE ? ORDER BY id DESC LIMIT 1",
            (pattern,),
        ).fetchone()
    if not row:
        return f"CAPA-{year}-0001"
    try:
        next_number = int(str(row[0]).split("-")[-1]) + 1
    except ValueError:
        next_number = 1
    return f"CAPA-{year}-{next_number:04d}"


def save_capa_action(record: Dict[str, Any], db_path: Path = DB_PATH) -> str:
    init_db(db_path)
    capa_id = record.get("capa_id") or next_capa_id(db_path)
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO capa_actions (
                capa_id, investigation_id, created_at, owner, due_date, status,
                root_cause, corrective_action, preventive_action
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                capa_id,
                record.get("investigation_id", ""),
                record.get("created_at") or _now(),
                record.get("owner", ""),
                record.get("due_date", ""),
                record.get("status", "Open"),
                record.get("root_cause", ""),
                record.get("corrective_action", ""),
                record.get("preventive_action", ""),
            ),
        )
        conn.commit()
    return capa_id


def list_capa_actions(investigation_id: Optional[str] = None, limit: int = 200, db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    init_db(db_path)
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        if investigation_id:
            rows = conn.execute(
                "SELECT * FROM capa_actions WHERE investigation_id = ? ORDER BY id DESC LIMIT ?",
                (investigation_id, limit),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM capa_actions ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(row) for row in rows]


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _json(value: Any) -> str:
    if isinstance(value, str):
        return value
    return json.dumps(value, sort_keys=True)


def _default_for(column: str) -> Any:
    defaults = {
        "product_name": "",
        "batch_no": "",
        "test_name": "",
        "method_id": "",
        "analyst": "",
        "instrument": "",
        "observed_result": 0.0,
        "lower_limit": 0.0,
        "upper_limit": 0.0,
        "unit": "%",
        "result_status": "",
        "result_direction": "",
        "trend_status": "Not assessed",
        "risk_level": "",
        "risk_score": 0,
        "risk_band": "Low",
        "probable_root_cause": "",
        "phase1_conclusion": "",
        "retest_decision": "",
        "prepared_by": "",
        "qa_reviewer": "",
        "qa_decision": "Pending QA review",
        "responses_json": "{}",
        "evidence_json": "{}",
        "trend_json": "{}",
        "attached_files_json": "{}",
        "e_signature_json": "{}",
        "capa_json": "{}",
        "current_user": "",
        "user_role": "",
        "report_markdown": "",
    }
    return defaults[column]


def summarize_for_table(records: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [
        {
            "Investigation ID": record["investigation_id"],
            "Date": record["created_at"],
            "Status": record["record_status"],
            "Product": record["product_name"],
            "Batch": record["batch_no"],
            "Test": record["test_name"],
            "Result": record["result_status"],
            "Trend": record["trend_status"],
            "Risk": f"{record['risk_score']} ({record['risk_band']})",
            "QA": record["qa_decision"],
            "Role": record.get("user_role", ""),
        }
        for record in records
    ]


def _migrate_investigations(conn: sqlite3.Connection) -> None:
    columns = {row[1] for row in conn.execute("PRAGMA table_info(investigations)").fetchall()}
    additions = {
        "attached_files_json": "TEXT NOT NULL DEFAULT '{}'",
        "e_signature_json": "TEXT NOT NULL DEFAULT '{}'",
        "capa_json": "TEXT NOT NULL DEFAULT '{}'",
        "current_user": "TEXT NOT NULL DEFAULT ''",
        "user_role": "TEXT NOT NULL DEFAULT ''",
    }
    for column, definition in additions.items():
        if column not in columns:
            conn.execute(f"ALTER TABLE investigations ADD COLUMN {column} {definition}")
