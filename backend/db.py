"""Apply additive SQLite schema revisions under an exclusive writer transaction."""
import sqlite3
from contextlib import closing
from pathlib import Path

REVISION = 2


def migrate(path: Path) -> int:
    """Create the database on first use. Preserve existing rows and reject future revisions."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        revision = db.execute("PRAGMA user_version").fetchone()[0]
        if revision > REVISION:
            raise RuntimeError("Database requires a newer service")
        if revision == 0:
            db.execute("CREATE TABLE schema_history (revision INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)")
            db.execute("INSERT INTO schema_history VALUES (1, CURRENT_TIMESTAMP)")
            db.execute("PRAGMA user_version=1")
        if revision < 2:
            from backend.research_schema import apply
            apply(db)
            db.execute("INSERT INTO schema_history VALUES (2, CURRENT_TIMESTAMP)")
            db.execute("PRAGMA user_version=2")
        return REVISION
