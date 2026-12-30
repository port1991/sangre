"""Drives the click counter page through the Sangre agent bridge with --js."""
import functools, http.server, json, os, subprocess, sys, threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = os.path.join(ROOT, "tests", "pages")
CLICKS = ["inc", "inc", "inc", "plus10", "inc", "inc", "reset", "inc"]


def expected():
    rows = []
    for line in open(os.path.join(PAGES, "click-counter.expected.md")):
        cells = [c.strip().strip("`") for c in line.strip().split("|")]
        if len(cells) >= 7 and cells[1].isdigit():
            rows.append((cells[3], cells[4], cells[5]))
    return rows


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Mcp:
    def __init__(self, cmd):
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.n = 0

    def rpc(self, method, params=None):
        self.n += 1
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params or {}}) + "\n")
        self.p.stdin.flush()
        return json.loads(self.p.stdout.readline())["result"]

    def call(self, name, **args):
        r = self.rpc("tools/call", {"name": name, "arguments": args})
        return not r["isError"], r["content"][0]["text"]

    def close(self):
        self.p.stdin.close()
        self.p.wait(timeout=10)


def main():
    binary = sys.argv[1] if len(sys.argv) > 1 else "bin/sangre"
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=PAGES))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/click-counter.html"
    rows = expected()
    assert len(rows) == 9

    m = Mcp([binary, "mcp", "--js", "--allow-private"])
    m.rpc("initialize", {"protocolVersion": "2025-06-18"})
    names = [t["name"] for t in m.rpc("tools/list")["tools"]]
    assert "console" in names and "select" in names
    ok, _ = m.call("open", url=url)
    assert ok
    read = lambda: (m.call("select", selector="#count")[1], m.call("select", selector="#total")[1])
    assert read() == rows[0][:2]
    print(f"0 load: {rows[0][0]}/{rows[0][1]}")
    for i, c in enumerate(CLICKS, 1):
        ok, out = m.call("click", selector="#" + c)
        assert ok, out
        prevented = out.strip().split("default_prevented: ")[-1]
        got = read() + (prevented,)
        assert got == rows[i], (i, got, rows[i])
        print(f"{i} {c}: {got[0]}/{got[1]} default_prevented={prevented}")
    ok, out = m.call("console")
    assert ok and out == "", out
    m.close()

    lines = [f"open {url}"] + [f"click #{c}" for c in CLICKS] + ["select #count", "select #total", "quit"]
    r = subprocess.run([binary, "agent", "--js", "--allow-private"], input="\n".join(lines) + "\n", capture_output=True, text=True, timeout=60)
    blocks = [b.strip() for b in r.stdout.split("\n.\n") if b.strip()]
    assert blocks[-2] == "ok\n1" and blocks[-1] == "ok\n8", blocks[-2:]

    off = Mcp([binary, "mcp", "--allow-private"])
    off.rpc("initialize", {"protocolVersion": "2025-06-18"})
    assert "console" not in [t["name"] for t in off.rpc("tools/list")["tools"]]
    off.call("open", url=url)
    ok, out = off.call("click", text="#inc")
    assert not ok and out == "no matching link", out
    off.close()
    srv.shutdown()
    print("JS e2e passed")


if __name__ == "__main__":
    main()
