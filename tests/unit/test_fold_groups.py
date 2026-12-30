import sqlite3
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from repository_api import fold_groups as fold


class Fold(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "fixture.db"
        self.db = sqlite3.connect(self.path)
        self.addCleanup(self.db.close)
        self.db.executescript(f"""
            CREATE TABLE {fold.ACCESS} (id INTEGER PRIMARY KEY,group_id INTEGER UNIQUE,active BOOL);
            INSERT INTO {fold.ACCESS} VALUES(7,13,1),(8,15,0);
            CREATE TABLE {fold.OLD} (id INTEGER PRIMARY KEY,group_id INTEGER UNIQUE,
              description TEXT,purpose TEXT,discoverable BOOL,public BOOL,shareable BOOL,
              auto_approve BOOL,requires_explanation BOOL);
            INSERT INTO {fold.OLD} VALUES(3,13,'Delta','water',1,0,0,1,1);
            CREATE TABLE grants (id INTEGER PRIMARY KEY, user_id INTEGER, group_id INTEGER);
            INSERT INTO grants VALUES(1,2,13);
        """)

    def test_preserve_restore(self):
        before = fold.fingerprint(self.db)
        backup = fold.upgrade(self.path)
        self.assertIsNone(fold.upgrade(self.path))
        self.assertEqual(fold.fingerprint(self.db), before)
        self.assertNotIn(fold.OLD, fold.tables(self.db))
        self.assertEqual(
            self.db.execute(f"SELECT * FROM {fold.ACCESS} ORDER BY id").fetchall(),
            [
                (7, 13, 1, "Delta", "water", 1, 0, 0, 1, 1),
                (8, 15, 0, "", "", 0, 0, 1, 0, 0),
            ],
        )
        saved = sqlite3.connect(backup)
        saved.backup(self.db)
        saved.close()
        self.assertIn(fold.OLD, fold.tables(self.db))
        self.assertEqual(fold.fingerprint(self.db), before)

    def test_rollback_after_drop(self):
        before = fold.fingerprint(self.db)
        with patch.object(
            fold, "verify", side_effect=[None, None, ValueError("injected")]
        ):
            with self.assertRaisesRegex(ValueError, "injected"):
                fold.upgrade(self.path)
        self.assertIn(fold.OLD, fold.tables(self.db))
        self.assertEqual(fold.fingerprint(self.db), before)
        self.assertEqual(
            len(self.db.execute(f"PRAGMA table_info({fold.ACCESS})").fetchall()), 3
        )

    def test_orphan_refused(self):
        self.db.execute(f"UPDATE {fold.OLD} SET group_id=99")
        self.db.commit()
        with self.assertRaisesRegex(ValueError, "without corresponding"):
            fold.upgrade(self.path)
        self.assertIn(fold.OLD, fold.tables(self.db))


if __name__ == "__main__":
    unittest.main()
