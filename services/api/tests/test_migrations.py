import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from dondream_api import migrations

DATABASE = Path(__file__).resolve().parents[3] / "database"


class MigrationFileRuleTests(unittest.TestCase):
    def test_new_migration_must_have_one_statement(self):
        with self.assertRaisesRegex(RuntimeError, "003_two.sql"):
            migrations.statements("003_two.sql", "CREATE TABLE a (id INT);\nCREATE TABLE b (id INT);")

    def test_empty_or_comment_only_migration_is_rejected(self):
        for sql in ("", "  \n", "-- note only\n", ";;\n"):
            with self.subTest(sql=sql), self.assertRaisesRegex(RuntimeError, "exactly one statement"):
                migrations.statements("003_empty.sql", sql)

    def test_single_statement_and_comments_are_allowed(self):
        for sql in ("-- add column\nALTER TABLE a ADD COLUMN x INT, ADD COLUMN y INT;\n",
                    "ALTER TABLE a ADD COLUMN x INT",
                    "ALTER TABLE a ADD COLUMN x INT;;\n"):
            with self.subTest(sql=sql):
                self.assertEqual(len(migrations.statements("003_one.sql", sql)), 1)

    def test_repository_migrations_satisfy_rule(self):
        counts = {path.name: len(migrations.statements(path.name, path.read_text(encoding="utf-8")))
                  for path in sorted((DATABASE / "migrations").glob("*.sql"))}
        self.assertEqual(counts.pop("001_init.sql"), 4)
        self.assertTrue(counts)
        self.assertEqual(set(counts.values()), {1})

    def test_invalid_file_is_rejected_before_database_connection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "database"
            shutil.copytree(DATABASE, root)
            (root / "migrations" / "003_two.sql").write_text("CREATE TABLE a (id INT);CREATE TABLE b (id INT);")
            with patch.dict("os.environ", {"DATABASE_ROOT": str(root)}), \
                    patch.object(migrations, "connection") as connection, \
                    self.assertRaisesRegex(RuntimeError, "exactly one statement"):
                migrations.bootstrap_database()
            connection.assert_not_called()


if __name__ == "__main__":
    unittest.main()
