import os
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost/test")
import unittest
from unittest.mock import patch
import worker

class WorkerTests(unittest.TestCase):
    def test_invalid_vote_is_rejected(self):
        with self.assertRaises(ValueError):
            worker.process_vote('{"option":"parrots"}')

    @patch("worker.psycopg.connect")
    def test_valid_vote_increments_database_count(self, connect):
        worker.process_vote('{"option":"cats"}')
        connect.return_value.__enter__.return_value.execute.assert_called_once()

if __name__ == "__main__":
    unittest.main()
