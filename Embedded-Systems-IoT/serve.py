"""Local dashboard for one to three private ThingSpeak channels.

No sample data are returned in live mode. Only channel IDs and Read API
Keys belong here. Set CHANNEL_A and READ_KEY_A in the environment, etc.
"""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import requests

PAGE = Path(__file__).with_name("dashboard.html")
HOST = "127.0.0.1"
PORT = 8765


def channels():
    cfg = {}
    for name in "ABC":
        number = os.getenv("CHANNEL_" + name, "").strip()
        key = os.getenv("READ_KEY_" + name, "").strip()
        if not (number or key):
            continue
        if not (number.isascii() and number.isdecimal() and int(number) > 0):
            raise SystemExit(f"Provide a numeric CHANNEL_{name}.")
        if not key:
            raise SystemExit(f"Set READ_KEY_{name} for the private channel.")
        if any(int(number) == int(old[0]) for old in cfg.values()):
            raise SystemExit("Use a different channel ID for each station.")
        cfg[name] = (number, key)
    if not cfg:
        raise SystemExit("Set CHANNEL_A and READ_KEY_A first. For the demo open dashboard.html.")
    return cfg


def read_one(item):
    name, (number, key) = item
    url = f"https://api.thingspeak.com/channels/{number}/feeds/last.json"
    try:
        r = requests.get(url, params={"location": "true", "api_key": key},
                         timeout=7, allow_redirects=False)
        if r.status_code != 200:
            return {"id": name, "error": f"HTTP {r.status_code}"}
        feed = r.json()
        if not isinstance(feed, dict):
            raise ValueError("Unavailable channel")
        t, h, lat, lon = (float(feed[f]) for f in
                          ("field1", "field2", "latitude", "longitude"))
        if not (-40 <= t <= 80 and 0 <= h <= 100 and
                -90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("Invalid values")
        dt = datetime.fromisoformat(feed["created_at"].replace("Z", "+00:00"))
        if dt.tzinfo is None:
            raise ValueError("Missing time zone")
        return {"id": name, "t": t, "h": h, "lat": lat, "lon": lon,
                "time": dt.astimezone(timezone.utc).isoformat()}
    except requests.RequestException:
        return {"id": name, "error": "Read failed"}
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
        return {"id": name, "error": "Check feed, key and location"}


class Dashboard(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get("Host") not in (f"{HOST}:{PORT}", f"localhost:{PORT}"):
            self.send_error(403)
            return
        if self.path == "/":
            body = PAGE.read_bytes()
            kind = "text/html"
        elif self.path == "/data":
            with ThreadPoolExecutor(max_workers=3) as pool:
                rows = list(pool.map(read_one, self.server.cfg.items()))
            body = json.dumps(rows, allow_nan=False).encode()
            kind = "application/json"
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass  # Never log request URLs or keys.


if __name__ == "__main__":
    config = channels()
    with HTTPServer((HOST, PORT), Dashboard) as server:
        server.cfg = config
        print(f"View http://{HOST}:{PORT}/ on this computer. Ctrl+C stops the server.")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
