"""Preview saved dashboard and station edits in a browser. No third-party packages."""
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOST = "127.0.0.1"


class Preview(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get("Host") != f"{HOST}:{self.server.server_port}":
            self.send_error(403)
            return
        path = self.path.split("?", 1)[0]
        if path == "/":
            page = (ROOT / "dashboard.html").read_text(encoding="utf-8")
            data = page.replace('data-preview="off"', 'data-preview="on"', 1).encode()
            content_type = "text/html"
        elif path == "/stations.json":
            data = (ROOT / "stations.json").read_bytes()
            content_type = "application/json"
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    with ThreadingHTTPServer((HOST, 0), Preview) as server:
        url = f"http://{HOST}:{server.server_port}/"
        print(f"Open {url} to preview. Press Ctrl+C to stop.", flush=True)
        webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
