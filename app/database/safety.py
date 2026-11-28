"""Keeping the user's progress safe: recovery from a damaged file and rolling daily backups."""
from __future__ import annotations

import sqlite3
from datetime import date, datetime
from pathlib import Path

from .connection import Database

BACKUP_PREFIX = "pashtotype-"
KEEP_BACKUPS = 3


def open_database(path) -> tuple[Database, str | None]:
    """Open the database. If the file is damaged it is set aside (never deleted) and a fresh database is created.
    Returns (database, path of the set-aside file or None)."""
    path = Path(path)
    db = None
    try:
        db = Database(path)
        if db.query("PRAGMA integrity_check")[0][0] == "ok":
            return db, None
    except sqlite3.DatabaseError:
        pass
    if db is not None:                       # opened but damaged: release the file first (Windows cannot move an open file)
        try:
            db.close()
        except sqlite3.Error:
            pass
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    moved = path.with_name(f"{path.name}.damaged-{stamp}")
    path.replace(moved)
    for suffix in ("-wal", "-shm"):                                   # leftovers of the damaged file
        extra = Path(str(path) + suffix)
        if extra.exists():
            extra.replace(Path(str(moved) + suffix))
    return Database(path), str(moved)


def backup_database(db: Database, folder, today: date | None = None, keep: int = KEEP_BACKUPS) -> Path | None:
    """At most one backup per day, the newest `keep` are kept. Returns the new backup, or None if today's already exists."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{BACKUP_PREFIX}{(today or date.today()):%Y%m%d}.db"
    if target.exists():
        return None
    dest = sqlite3.connect(str(target))
    try:
        db.conn.backup(dest)                                          # consistent copy even while the app is running
    finally:
        dest.close()
    for old in sorted(folder.glob(f"{BACKUP_PREFIX}*.db"))[:-keep]:
        old.unlink()
    return target
