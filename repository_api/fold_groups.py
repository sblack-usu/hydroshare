"""One-time SQLite upgrade for the pre-consolidation standalone demo only."""

import hashlib
from pathlib import Path
import sqlite3
from uuid import uuid4

ACCESS = "hs_access_control_groupaccess"
OLD = "hs_access_control_grouppolicy"
FIELDS = dict(
    description="",
    purpose="",
    discoverable=0,
    public=0,
    shareable=1,
    auto_approve=0,
    requires_explanation=0,
)


def tables(db):
    return {
        row[0]
        for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }


def verify(db):
    if (
        db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]
        or db.execute("PRAGMA foreign_key_check").fetchone()
    ):
        raise ValueError("Database integrity or foreign key check failed")


def fingerprint(db):
    """Logical policy values plus every unrelated row. Never log row contents."""
    names = tables(db)
    h = hashlib.sha256()
    for table in sorted(names - {OLD, ACCESS, "sqlite_sequence"}):
        quoted = table.replace('"', '""')
        for row in db.execute(f'SELECT * FROM "{quoted}" ORDER BY rowid'):
            h.update(repr((table, row)).encode())
    if OLD in names:
        fields = ",".join(f"COALESCE(p.{k},{v!r})" for k, v in FIELDS.items())
        source = f"{ACCESS} a LEFT JOIN {OLD} p ON a.group_id=p.group_id"
    else:
        fields = ",".join(FIELDS)
        source = ACCESS + " a"
    for row in db.execute(
        f"SELECT a.id,a.group_id,a.active,{fields} FROM {source} ORDER BY a.id"
    ):
        h.update(repr(row).encode())
    return h.hexdigest()


def upgrade(path):
    if not path.is_file():
        return
    db = sqlite3.connect(path, isolation_level=None)
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        if OLD not in tables(db):
            return
        verify(db)
        if {r[1] for r in db.execute(f"PRAGMA table_info({OLD})")} != {
            "id",
            "group_id",
            *FIELDS,
        }:
            raise ValueError("Unknown group policy schema")
        if db.execute(
            f"SELECT 1 FROM {OLD} WHERE group_id NOT IN (SELECT group_id FROM {ACCESS})"
        ).fetchone():
            raise ValueError("Group policy without corresponding access row")
        before = fingerprint(db)
        backup = path.with_name(f"before-group-fold-{uuid4().hex}.sqlite3")
        backup.touch(mode=0o600, exist_ok=False)
        source = sqlite3.connect(path)
        target = sqlite3.connect(backup)
        try:
            source.backup(target)
            verify(target)
            if fingerprint(target) != before:
                raise ValueError("Unverified backup")
        finally:
            source.close()
            target.close()
        for k, v in FIELDS.items():
            kind = "text" if isinstance(v, str) else "bool"
            db.execute(
                f"ALTER TABLE {ACCESS} ADD COLUMN {k} {kind} NOT NULL DEFAULT {v!r}"
            )
        cols = ",".join(FIELDS)
        db.execute(
            f"UPDATE {ACCESS} SET ({cols})=(SELECT {cols} FROM {OLD} p WHERE p.group_id={ACCESS}.group_id) "
            f"WHERE group_id IN (SELECT group_id FROM {OLD})"
        )
        different = " OR ".join(f"a.{k} IS NOT p.{k}" for k in FIELDS)
        if db.execute(
            f"SELECT 1 FROM {ACCESS} a JOIN {OLD} p USING(group_id) WHERE {different}"
        ).fetchone():
            raise ValueError("Group policy copy mismatch")
        db.execute(f"DROP TABLE {OLD}")
        verify(db)
        if fingerprint(db) != before:
            raise ValueError("Logical database checksum changed")
        db.commit()
        print("GroupAccess verified", before, "backup", backup)
        return backup
    finally:
        db.close()  # Rolls back uncommitted DDL too.


if __name__ == "__main__":
    upgrade(Path("/db/repository.sqlite3"))
