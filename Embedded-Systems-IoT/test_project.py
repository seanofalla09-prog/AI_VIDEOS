"""Run with python -m unittest -v. No sensor, API key or network needed."""
import contextlib
import importlib
import io
import os
import sys
import unittest
from types import SimpleNamespace as NS
from unittest.mock import MagicMock, patch

import requests

import serve

with patch.dict(sys.modules, {"board": NS(D18=18), "adafruit_dht": MagicMock()}):
    monitor = importlib.import_module("monitor")

SENSOR = NS(temperature=31, humidity=70)
ROW = dict(field1="28", field2="82", latitude="14.6760",
           longitude="121.0437", created_at="2026-01-01T00:00:00Z")


class StationTests(unittest.TestCase):
    def setUp(self):
        monitor.WRITE_API_KEY = "EXAMPLE_ONLY"
        monitor.STATION = "A"
        self.out = io.StringIO()
        self.enterContext(contextlib.redirect_stdout(self.out))

    @patch.object(monitor.requests, "post")
    def test_post_values_and_location(self, post):
        post.return_value = NS(status_code=200, text="152\n")
        monitor.send_reading(SENSOR)
        post.assert_called_once_with("https://api.thingspeak.com/update",
            data=dict(api_key="EXAMPLE_ONLY", field1=31, field2=70,
                      lat=14.5995, long=120.9842), timeout=8, allow_redirects=False)
        self.assertIn("Uploaded | entry 152", self.out.getvalue())
        self.assertNotIn("EXAMPLE_ONLY", self.out.getvalue())

    @patch.object(monitor.requests, "post")
    def test_rejected_updates(self, post):
        for code, value in [(200, "0"), (403, "7"), (200, "bad")]:
            post.return_value = NS(status_code=code, text=value)
            monitor.send_reading(SENSOR)
        self.assertEqual(self.out.getvalue().count("unconfirmed"), 3)
        self.assertNotIn("Uploaded", self.out.getvalue())

    @patch.object(monitor.requests, "post")
    def test_missing_or_invalid_readings(self, post):
        for t, h in [(None, 5), (90, 0), (31, 102), (float("nan"), 70)]:
            with self.assertRaises(ValueError):
                monitor.send_reading(NS(temperature=t, humidity=h))
        post.assert_not_called()

    @patch.object(monitor, "time")
    @patch.object(monitor, "send_reading")
    def test_timing_failures_and_cleanup(self, send, clock):
        clock.monotonic.side_effect = [0, 1, 20, 28, 40, 61, 81]
        send.side_effect = [RuntimeError("checksum"), requests.Timeout(), None,
                            KeyboardInterrupt()]
        monitor.main()
        self.assertEqual([c.args[0] for c in clock.sleep.call_args_list], [2, 19, 12, 20])
        monitor.adafruit_dht.DHT22.return_value.exit.assert_called_once()
        self.assertIn("Reading skipped", self.out.getvalue())
        self.assertIn("Network error", self.out.getvalue())

    def test_bad_config(self):
        monitor.WRITE_API_KEY = ""
        with self.assertRaises(SystemExit):
            monitor.main()
        with patch.dict(os.environ, {"CHANNEL_A":"1", "READ_KEY_A":"a",
                                    "CHANNEL_B":"1", "READ_KEY_B":"b"}, clear=True):
            with self.assertRaises(SystemExit):
                serve.channels()

    @patch("serve.requests.get")
    def test_private_channel_parsing(self, get):
        get.return_value.status_code = 200
        get.return_value.json.return_value = ROW
        d = serve.read_one(("B", ("123", "READ_ONLY")))
        self.assertEqual(get.call_args.args[0],
                         "https://api.thingspeak.com/channels/123/feeds/last.json")
        self.assertEqual(get.call_args.kwargs["params"],
                         {"location":"true", "api_key":"READ_ONLY"})
        self.assertEqual((d["id"], d["t"], d["h"], d["lat"], d["lon"]),
                         ("B", 28, 82, 14.676, 121.0437))
        self.assertNotIn("READ_ONLY", repr(d))

    @patch("serve.requests.get")
    def test_invalid_feed_and_timeout(self, get):
        get.return_value.status_code = 200
        for entry in [None, {}, -1, dict(ROW, latitude=None), dict(ROW, field2="NaN")]:
            get.return_value.json.return_value = entry
            self.assertIn("error", serve.read_one(("A", ("123", "k"))))
        get.side_effect = requests.Timeout()
        self.assertIn("error", serve.read_one(("A", ("123", "k"))))


if __name__ == "__main__":
    unittest.main()
