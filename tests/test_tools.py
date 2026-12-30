import unittest
from unittest.mock import MagicMock, patch

import tools


class QueryValidationTests(unittest.TestCase):
    def test_select_is_allowed(self):
        self.assertIsNone(tools._validate_read_only_query("SELECT TOP 5 * FROM dbo.orders"))

    def test_cte_select_is_allowed(self):
        query = "WITH recent AS (SELECT * FROM dbo.orders) SELECT TOP 10 * FROM recent"
        self.assertIsNone(tools._validate_read_only_query(query))

    def test_empty_query_is_rejected(self):
        self.assertIn("Empty", tools._validate_read_only_query(" "))

    def test_insert_is_rejected(self):
        result = tools._validate_read_only_query("INSERT INTO dbo.orders DEFAULT VALUES")
        self.assertIn("Only read-only", result)

    def test_multiple_statements_are_rejected(self):
        result = tools._validate_read_only_query("SELECT 1; DROP TABLE dbo.orders;")
        self.assertIn("Exactly one", result)

    def test_select_into_is_rejected(self):
        result = tools._validate_read_only_query("SELECT * INTO dbo.copy_orders FROM dbo.orders")
        self.assertIn("SELECT INTO", result)

    def test_oversized_query_is_rejected(self):
        result = tools._validate_read_only_query("SELECT 1 -- " + "x" * tools.MAX_QUERY_LENGTH)
        self.assertIn("character limit", result)


class QueryExecutionTests(unittest.TestCase):
    @patch("tools.get_engine")
    def test_query_returns_rows(self, get_engine):
        connection = MagicMock()
        result = MagicMock()
        result.returns_rows = True
        result.mappings.return_value.fetchmany.return_value = [{"order_count": 3}]
        get_engine.return_value.connect.return_value.__enter__.return_value = connection
        connection.execute.return_value = result

        output = tools.run_query("SELECT COUNT(*) AS order_count FROM dbo.orders")
        self.assertIn("order_count", output)
        self.assertIn("3", output)

    @patch("tools.get_engine", side_effect=RuntimeError("connection unavailable"))
    def test_connection_error_is_returned_cleanly(self, _get_engine):
        output = tools.run_query("SELECT 1")
        self.assertIn("SQL Server query error", output)


if __name__ == "__main__":
    unittest.main()
