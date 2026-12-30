import http.client
import io
import unittest
import urllib.error
from unittest import mock
import web

class WebTest(unittest.TestCase):
    def test_dropped_connection_is_tried_again(self):
        broken = mock.MagicMock()
        broken.__enter__.return_value.read.side_effect = http.client.IncompleteRead(b"")
        with mock.patch("urllib.request.urlopen", side_effect=[broken, io.BytesIO(b"ok")]):
            self.assertEqual(web.read("https://x", wait=0), b"ok")

    def test_gives_up_with_an_error_callers_handle(self):
        with mock.patch("urllib.request.urlopen", side_effect=http.client.IncompleteRead(b"")):
            self.assertRaises(OSError, web.read, "https://x", 2, 0)

    def test_a_refusal_is_not_retried(self):
        refusal = urllib.error.HTTPError("https://x", 403, "no", {}, None)
        with mock.patch("urllib.request.urlopen", side_effect=refusal) as urlopen:
            self.assertRaises(urllib.error.HTTPError, web.read, "https://x", 3, 0)
        self.assertEqual(urlopen.call_count, 1)
