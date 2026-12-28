import sqlite3
import tempfile
import unittest
from pathlib import Path

import tools


class ReadOnlyQueryTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "test_store.db"
        self.original_db_file = tools.DB_FILE
        tools.DB_FILE = self.database_path

        connection = sqlite3.connect(self.database_path)
        connection.executescript(
            """
            CREATE TABLE products (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                price INTEGER NOT NULL
            );
            INSERT INTO products (name, price)
            VALUES ('Keyboard', 1000), ('Mouse', 500);
            """
        )
        connection.commit()
        connection.close()

    def tearDown(self):
        tools.DB_FILE = self.original_db_file
        self.temp_dir.cleanup()

    def test_select_returns_column_names_and_rows(self):
        result = tools.run_query("SELECT name, price FROM products ORDER BY price DESC")
        self.assertIn("Columns: name | price", result)
        self.assertIn("Keyboard | 1000", result)
        self.assertIn("Mouse | 500", result)

    def test_cte_select_is_allowed(self):
        result = tools.run_query(
            "WITH cheap_products AS (SELECT name FROM products WHERE price < 800) "
            "SELECT name FROM cheap_products"
        )
        self.assertIn("Mouse", result)

    def test_update_is_rejected(self):
        result = tools.run_query("UPDATE products SET price = 0")
        self.assertIn("only SELECT queries", result)

    def test_delete_inside_cte_is_blocked(self):
        result = tools.run_query(
            "WITH removed AS (DELETE FROM products RETURNING id) SELECT * FROM removed"
        )
        self.assertTrue("not permitted" in result.lower() or "sql error" in result.lower())

    def test_multiple_statements_are_rejected(self):
        result = tools.run_query("SELECT * FROM products; DROP TABLE products;")
        self.assertTrue(
            "sql error" in result.lower()
            or "database error" in result.lower()
            or "one statement" in result.lower()
        )

    def test_schema_inspection_lists_tables(self):
        result = tools.get_schema()
        self.assertIn("Table: products", result)
        self.assertIn("price INTEGER NOT NULL", result)

    def test_nonexistent_database_returns_clear_error(self):
        tools.DB_FILE = Path(self.temp_dir.name) / "missing.db"
        result = tools.run_query("SELECT 1")
        self.assertIn("Database not found", result)


if __name__ == "__main__":
    unittest.main()
