import unittest
from unittest.mock import Mock, patch
import app

class VoteAppTests(unittest.TestCase):
    def setUp(self):
        self.client = app.app.test_client()

    @patch("app.requests.post")
    def test_valid_vote_is_forwarded(self, post):
        post.return_value = Mock(status_code=202)
        with patch.object(app, "PROCESSOR", "http://processor.test"):
            response = self.client.post("/vote", data={"option": "cats"})
        self.assertEqual(response.status_code, 303)
        post.assert_called_once_with("http://processor.test/votes", json={"option": "cats"}, timeout=3)

    @patch("app.requests.post")
    def test_unknown_option_is_rejected(self, post):
        response = self.client.post("/vote", data={"option": "parrots"})
        self.assertEqual(response.status_code, 400)
        post.assert_not_called()

if __name__ == "__main__":
    unittest.main()
