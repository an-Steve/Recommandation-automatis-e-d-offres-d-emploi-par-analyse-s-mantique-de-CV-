import unittest
from pathlib import Path
from unittest.mock import patch

import requests
from streamlit.testing.v1 import AppTest


class TestCVUpload(unittest.TestCase):
    def setUp(self):
        self.get_patch = patch("requests.get")
        self.post_patch = patch("requests.post")
        self.get = self.get_patch.start()
        self.post = self.post_patch.start()
        self.addCleanup(self.get_patch.stop)
        self.addCleanup(self.post_patch.stop)
        self.get.return_value.json.return_value = {"ollama": {"connected": True}}
        app_path = Path(__file__).resolve().parent.parent / "src" / "ui" / "app_streamlit.py"
        self.app = AppTest.from_file(str(app_path), default_timeout=20).run()
        self.app.file_uploader[0].upload("cv.txt", b"CV de test").run()

    def test_cv_upload_waits_longer_than_observed_parsing_time(self):
        def respond(url, **kwargs):
            response = unittest.mock.Mock()
            response.ok = True
            if url.endswith("/candidates/upload"):
                self.assertGreater(kwargs["timeout"], 80)
                response.json.return_value = {
                    "id": "cand_test", "full_name": "Test", "cv_preview": "CV de test"
                }
            else:
                response.json.return_value = {"results": []}
            return response

        self.post.side_effect = respond
        self.app.button[0].click().run()
        self.assertFalse(self.app.exception)
        self.assertEqual(self.app.session_state["cv"]["id"], "cand_test")

    def test_cv_timeout_warns_that_upload_may_have_finished(self):
        self.post.side_effect = requests.exceptions.ReadTimeout()
        self.app.button[0].click().run()
        self.assertFalse(self.app.exception)
        self.assertEqual(len(self.app.error), 1)
        self.assertIn("enregistré", self.app.error[0].value)


if __name__ == "__main__":
    unittest.main()
