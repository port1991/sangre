#!/usr/bin/env python3
"""Runs real-site JavaScript interaction checks against Sangre over MCP (--js)."""
import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SITES = os.path.join(HERE, "sites.json")


class Mcp:
    def __init__(self, cmd):
        self.p = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        self.n = 0

    def rpc(self, method, params=None):
        self.n += 1
        req = {"jsonrpc": "2.0", "id": self.n, "method": method, "params": params or {}}
        self.p.stdin.write(json.dumps(req) + "\n")
        self.p.stdin.flush()
        line = self.p.stdout.readline()
        if not line:
            err = self.p.stderr.read()
            raise RuntimeError(f"MCP process exited unexpectedly: {err.strip()}")
        msg = json.loads(line)
        if "error" in msg:
            raise RuntimeError(f"JSON-RPC error: {msg['error']}")
        return msg["result"]

    def call(self, name, **args):
        r = self.rpc("tools/call", {"name": name, "arguments": args})
        text = r["content"][0]["text"] if r.get("content") else ""
        return (not r.get("isError", False)), text

    def close(self):
        try:
            self.p.stdin.close()
        except Exception:
            pass
        try:
            self.p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.p.kill()
            self.p.wait(timeout=5)


def run_site(binary, site, mode="vm", timeout_s=45):
    t0 = time.monotonic()
    cmd = [binary, "mcp", "--js"]
    if mode == "tree":
        cmd += ["--js-mode", "tree"]
    if site.get("allow_private"):
        cmd.append("--allow-private")

    result = {
        "id": site["id"],
        "category": site["category"],
        "url": site["url"],
        "description": site["description"],
        "passed": False,
        "failed_step": None,
        "error": "",
        "console": [],
        "steps": [],
        "duration_ms": 0,
    }

    m = Mcp(cmd)
    try:
        m.rpc("initialize", {"protocolVersion": "2025-06-18"})
        ok, out = m.call("open", url=site["url"])
        result["steps"].append({"op": "open", "ok": ok, "out": out[:200]})
        if not ok:
            result["failed_step"] = 0
            result["error"] = f"open failed: {out}"
            return result

        for idx, step in enumerate(site["steps"], 1):
            if time.monotonic() - t0 > timeout_s:
                result["failed_step"] = idx
                result["error"] = f"site timeout after {timeout_s}s"
                return result

            op = step["op"]
            step_ok = False
            step_out = ""

            if op == "click":
                args = {}
                for k in ("selector", "text", "index"):
                    if k in step:
                        args[k] = step[k]
                step_ok, step_out = m.call("click", **args)
            elif op == "fill":
                args = {"value": step["value"]}
                for k in ("form", "field", "selector"):
                    if k in step:
                        args[k] = step[k]
                step_ok, step_out = m.call("fill", **args)
            elif op == "key":
                args = {"key": step["key"]}
                if "selector" in step:
                    args["selector"] = step["selector"]
                step_ok, step_out = m.call("key", **args)
            elif op == "submit":
                step_ok, step_out = m.call("submit", form=step.get("form", 0))
            elif op == "expect_exists":
                step_ok, step_out = m.call("select", selector=step["selector"])
                if not step_ok:
                    step_out = f"expected {step['selector']} to exist, got: {step_out}"
            elif op == "expect_absent":
                found, got = m.call("select", selector=step["selector"])
                step_ok = not found
                step_out = "absent" if step_ok else f"expected {step['selector']} absent, matched: {got[:120]}"
            elif op == "expect_text":
                found, got = m.call("select", selector=step["selector"])
                if not found:
                    step_ok = False
                    step_out = f"selector {step['selector']} not found: {got}"
                elif "equals" in step:
                    step_ok = got.strip() == step["equals"]
                    step_out = got[:160]
                elif "contains" in step:
                    step_ok = step["contains"] in got
                    step_out = got[:160]
                else:
                    step_ok = True
                    step_out = got[:160]
            elif op == "expect_read":
                found, got = m.call("read", max_chars=20000)
                step_ok = found and (step["contains"] in got)
                step_out = got[:160] if not step_ok else f"matched {step['contains']!r}"
            else:
                step_ok = False
                step_out = f"unknown op {op}"

            result["steps"].append({"op": op, "step": step, "ok": step_ok, "out": step_out[:200]})
            if not step_ok:
                result["failed_step"] = idx
                result["error"] = f"step {idx} ({op}): {step_out[:200]}"
                break
        else:
            result["passed"] = True

        try:
            cok, cout = m.call("console")
            if cok and cout.strip():
                result["console"] = cout.strip().splitlines()
        except Exception:
            pass
    except Exception as e:
        result["error"] = str(e)
    finally:
        m.close()
        result["duration_ms"] = int((time.monotonic() - t0) * 1000)

    return result


def main():
    ap = argparse.ArgumentParser(description="Run Sangre interactive JS site suite")
    ap.add_argument("binary", nargs="?", default="bin/sangre")
    ap.add_argument("--sites", default=DEFAULT_SITES)
    ap.add_argument("--site", action="append", help="Run only matching site id(s)")
    ap.add_argument("--mode", choices=["vm", "tree"], default="vm")
    ap.add_argument("--out", help="Write full JSON results to path")
    ap.add_argument("--timeout", type=int, default=45)
    args = ap.parse_args()

    sites = json.loads(open(args.sites).read())
    if args.site:
        wanted = set(args.site)
        sites = [s for s in sites if s["id"] in wanted]

    results = []
    passed = 0
    for s in sites:
        r = run_site(args.binary, s, mode=args.mode, timeout_s=args.timeout)
        results.append(r)
        if r["passed"]:
            passed += 1
        tag = "PASS" if r["passed"] else "FAIL"
        errs = len([l for l in r["console"] if "[error]" in l])
        detail = "" if r["passed"] else f" — {r['error'][:100]}"
        print(f"[{tag}] {r['id']:24s} ({r['category']:9s}) {r['duration_ms']:5d}ms errs={errs}{detail}", flush=True)

    print(f"\nPassed: {passed}/{len(results)}")
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w") as f:
            json.dump({"binary": args.binary, "mode": args.mode, "passed": passed, "total": len(results), "results": results}, f, indent=2)


if __name__ == "__main__":
    main()
