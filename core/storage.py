"""SQLite persistence and query helpers for frame-by-frame indexing."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any


DEFAULT_DB = Path(__file__).resolve().parents[1] / "data" / "perimeterpulse.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS frames (
    frame_id TEXT PRIMARY KEY,
    timestamp TEXT NOT NULL,
    description TEXT NOT NULL,
    track_id TEXT,
    zone TEXT,
    lat REAL,
    lon REAL,
    altitude_m REAL,
    speed_mps REAL,
    heading REAL,
    source TEXT,
    object_type TEXT,
    object_label TEXT,
    action TEXT,
    confidence REAL,
    raw_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_frames_timestamp ON frames(timestamp);
CREATE INDEX IF NOT EXISTS idx_frames_object ON frames(object_type, object_label);
CREATE INDEX IF NOT EXISTS idx_frames_zone ON frames(zone);
CREATE TABLE IF NOT EXISTS alerts (
    alert_id TEXT PRIMARY KEY,
    alert_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    first_seen TEXT NOT NULL,
    last_seen TEXT NOT NULL,
    evidence_frame_ids TEXT NOT NULL,
    evidence_count INTEGER NOT NULL,
    confidence REAL NOT NULL,
    recommendation TEXT NOT NULL,
    raw_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_alerts_severity ON alerts(severity);
"""


def connect(db_path: str | Path = DEFAULT_DB) -> sqlite3.Connection:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def replace_dataset(
    frames: list[dict[str, Any]],
    observations: list[dict[str, Any]],
    alerts: list[dict[str, Any]],
    db_path: str | Path = DEFAULT_DB,
) -> None:
    conn = connect(db_path)
    try:
        conn.execute("DELETE FROM frames")
        conn.execute("DELETE FROM alerts")
        for row in observations:
            conn.execute(
                """INSERT OR REPLACE INTO frames (
                    frame_id,timestamp,description,track_id,zone,lat,lon,
                    altitude_m,speed_mps,heading,source,object_type,object_label,
                    action,confidence,raw_json
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    row.get("frame_id"), row.get("timestamp"), row.get("description"),
                    row.get("track_id"), row.get("zone"), row.get("lat"), row.get("lon"),
                    row.get("altitude_m"), row.get("speed_mps"), row.get("heading"),
                    row.get("source"), row.get("object_type"), row.get("object_label"),
                    row.get("action"), row.get("confidence"), json.dumps(row),
                ),
            )
        for alert in alerts:
            conn.execute(
                """INSERT OR REPLACE INTO alerts (
                    alert_id,alert_type,severity,title,message,first_seen,last_seen,
                    evidence_frame_ids,evidence_count,confidence,recommendation,raw_json
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    alert["alert_id"], alert["alert_type"], alert["severity"],
                    alert["title"], alert["message"], alert["first_seen"],
                    alert["last_seen"], json.dumps(alert["evidence_frame_ids"]),
                    alert["evidence_count"], alert["confidence"],
                    alert["recommendation"], json.dumps(alert),
                ),
            )
        conn.commit()
    finally:
        conn.close()


def read_frames(db_path: str | Path = DEFAULT_DB) -> list[dict[str, Any]]:
    conn = connect(db_path)
    try:
        rows = conn.execute("SELECT raw_json FROM frames ORDER BY timestamp").fetchall()
        return [json.loads(row["raw_json"]) for row in rows]
    finally:
        conn.close()


def read_alerts(db_path: str | Path = DEFAULT_DB) -> list[dict[str, Any]]:
    conn = connect(db_path)
    try:
        rows = conn.execute("SELECT raw_json FROM alerts ORDER BY first_seen").fetchall()
        return [json.loads(row["raw_json"]) for row in rows]
    finally:
        conn.close()


def search_frames(
    *, object_query: str = "All", zone_query: str = "All", text_query: str = "",
    start: str | None = None, end: str | None = None,
    db_path: str | Path = DEFAULT_DB,
) -> list[dict[str, Any]]:
    """Search the indexed frames with optional time, object, zone and text filters."""
    clauses: list[str] = []
    params: list[Any] = []
    if object_query != "All":
        clauses.append("object_type = ?")
        params.append(object_query.lower())
    if zone_query != "All":
        clauses.append("LOWER(zone) = LOWER(?)")
        params.append(zone_query)
    if text_query.strip():
        clauses.append("(LOWER(description) LIKE ? OR LOWER(object_label) LIKE ? OR LOWER(track_id) LIKE ?)")
        token = f"%{text_query.strip().lower()}%"
        params.extend([token, token, token])
    if start:
        clauses.append("timestamp >= ?")
        params.append(start)
    if end:
        clauses.append("timestamp <= ?")
        params.append(end)
    sql = "SELECT raw_json FROM frames"
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY timestamp"
    conn = connect(db_path)
    try:
        rows = conn.execute(sql, params).fetchall()
        return [json.loads(row["raw_json"]) for row in rows]
    finally:
        conn.close()
