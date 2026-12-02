import os
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost/test")
import unittest
from unittest.mock import patch
import app

class ResultAppTests(unittest.TestCase):
    @patch("app.psycopg.connect")
    def test_results_are_read_from_database(self, connect):
        connection = connect.return_value.__enter__.return_value
        connection.execute.return_value.fetchall.return_value = [("cats", 3), ("dogs", 2)]
        response = app.app.test_client().get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Cats: 3", response.data)
        self.assertIn(b"Dogs: 2", response.data)

if __name__ == "__main__":
    unittest.main()
