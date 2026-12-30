"""Smoke test for `sangre bench` against a local HTTP server.

Run with: python3 tools/bench_smoke.py [path/to/sangre]
"""
import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading


class Page(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/missing":
            self.send_response(404)
            self.send_header("content-type", "text/html")
            self.end_headers()
            self.wfile.write(b"<p>missing</p>")
            return
        body = "<title>Bench</title><h1>Hola, señor</h1><p>Local bench page.</p>".encode()
        self.send_response(200)
        self.send_header("content-type", "text/html; charset=utf-8")
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def main():
    binary = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "bin/sangre")
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Page)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as fh:
        fh.write(f"# smoke\n{base}/\n\n{base}/missing\n")
        path = fh.name
    try:
        for mode in ("text", "render"):
            out = subprocess.run([binary, "bench", path, "--runs", "2", "--parallel", "2", "--mode", mode, "--allow-private"],
                                 capture_output=True, text=True, check=True).stdout
            rep = json.loads(out)
            assert rep["schema"] == 1 and rep["browser"] == "sangre" and rep["version"]
            assert rep["hardware"]["os"] and rep["options"]["mode"] == mode
            good, bad = rep["results"]
            assert good["ok_runs"] == 2 and len(good["samples"]) == 2, good
            assert good["time_to_text_ms"] is not None and good["bytes_fetched"] > 0
            assert (good["time_to_render_ms"] is not None) == (mode == "render")
            if rep["hardware"]["os"] == "linux":
                assert good["peak_rss_kb"] > 0
            assert bad["ok_runs"] == 0 and bad["errors"] == ["HTTP 404", "HTTP 404"], bad
            print(f"ok {mode}")
        r = subprocess.run([binary, "bench", path, "--mode", "nope"], capture_output=True)
        assert r.returncode == 2
    finally:
        os.unlink(path)
        srv.shutdown()


if __name__ == "__main__":
    main()
