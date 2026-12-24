"""Opt-in local SQLite history; stores counts, not raw logs."""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

def record(path, mode, report):
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE IF NOT EXISTS runs (id INTEGER PRIMARY KEY, timestamp TEXT, mode TEXT, findings INTEGER, hypotheses INTEGER)")
        db.execute("INSERT INTO runs(timestamp,mode,findings,hypotheses) VALUES (?,?,?,?)", (datetime.now(timezone.utc).isoformat(), mode, len(report["baseline"]["findings"]), len(report.get("ai_hypotheses",[]))))

def recent(path, limit=50):
    if not Path(path).exists():
        return []
    with sqlite3.connect(path) as db:
        db.row_factory = sqlite3.Row
        return [dict(row) for row in db.execute("SELECT * FROM runs ORDER BY id DESC LIMIT ?", (max(1,min(limit,100)),))]
