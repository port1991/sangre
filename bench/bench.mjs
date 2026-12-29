// Benchmark Sangre against headless Chrome.
// Usage: node bench/bench.mjs [--runs 3] [--parallel 10] [--out bench/results.json]
import { spawn, execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { performance } from "node:perf_hooks";

const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const RUNS = +arg("--runs", 3);
const PAR = +arg("--parallel", 10);
const OUT = arg("--out", path.join(root, "bench/results.json"));
const SANGRE = process.env.SANGRE || path.join(root, "bin/sangre");
const CHROME = process.env.CHROME || "google-chrome";
const pages = fs.readFileSync(path.join(root, "bench/pages.txt"), "utf8").trim().split("\n");
const TIMEOUT = 30000;

// ---- memory sampling over process trees ----
function children(pid, acc = []) {
  acc.push(pid);
  let tasks = [];
  try { tasks = fs.readdirSync("/proc/" + pid + "/task"); } catch { return acc; }
  for (const t of tasks) {
    let kids = "";
    try { kids = fs.readFileSync("/proc/" + pid + "/task/" + t + "/children", "utf8").trim(); } catch {}
    if (kids) for (const k of kids.split(" ")) children(+k, acc);
  }
  return acc;
}
function mem(pids) {
  let rss = 0, pss = 0;
  for (const rootPid of pids) for (const p of children(rootPid)) {
    try {
      const s = fs.readFileSync("/proc/" + p + "/smaps_rollup", "utf8");
      rss += +/Rss:\s+(\d+)/.exec(s)[1];
      pss += +/\nPss:\s+(\d+)/.exec(s)[1];
    } catch {}
  }
  return { rss, pss };
}
function sampler() {
  const pids = new Set();
  let peakRss = 0, peakPss = 0;
  const tick = () => { const m = mem(pids); peakRss = Math.max(peakRss, m.rss); peakPss = Math.max(peakPss, m.pss); };
  const h = setInterval(tick, 25);
  return { add: (p) => pids.add(p), tick, stop: () => { clearInterval(h); return { rss_mb: +(peakRss / 1024).toFixed(1), pss_mb: +(peakPss / 1024).toFixed(1) }; } };
}

// ---- Sangre ----
// wait4 gives the exact peak RSS of a short-lived process.
const helperDir = fs.mkdtempSync(path.join(os.tmpdir(), "sangre-bench-helper-"));
const RUSAGE = path.join(helperDir, "rusage");
execFileSync("cc", ["-O2", "-o", RUSAGE, path.join(root, "bench/rusage.c")]);
function sangreRun(cmd, url) {
  return new Promise((res) => {
    const c = spawn(RUSAGE, [SANGRE, cmd, url, "--timeout", String(TIMEOUT)], { stdio: ["ignore", "pipe", "inherit"] });
    let out = "";
    c.stdout.on("data", (d) => (out += d));
    c.on("close", () => {
      const [code, kb, ms] = out.trim().split(" ").map(Number);
      res({ ms, ok: code === 0, rss_mb: +(kb / 1024).toFixed(1), pss_mb: +(kb / 1024).toFixed(1) });
    });
  });
}

// Sangre MCP session kept alive (one process, one session).
async function sangreSession(url, smp) {
  const t0 = performance.now();
  const c = spawn(SANGRE, ["mcp", "--timeout", String(TIMEOUT)], { stdio: ["pipe", "pipe", "ignore"] });
  smp.add(c.pid);
  let buf = "";
  const waiters = new Map();
  c.stdout.on("data", (d) => {
    buf += d;
    let i;
    while ((i = buf.indexOf("\n")) >= 0) {
      const line = buf.slice(0, i); buf = buf.slice(i + 1);
      const m = JSON.parse(line);
      waiters.get(m.id)?.(m);
    }
  });
  let id = 0;
  const rpc = (method, params) => new Promise((r) => { const n = ++id; waiters.set(n, r); c.stdin.write(JSON.stringify({ jsonrpc: "2.0", id: n, method, params }) + "\n"); });
  await rpc("initialize", { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "bench", version: "1" } });
  const o = await rpc("tools/call", { name: "open", arguments: { url } });
  const r = await rpc("tools/call", { name: "read", arguments: { max_chars: 200000 } });
  const ms = performance.now() - t0;
  return { ms, ok: !o.result.isError && !r.result.isError, chars: r.result.content[0].text.length, close: () => c.kill() };
}

// ---- Chrome over CDP pipe ----
async function chromeStart(smp) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "sangre-bench-chrome-"));
  const c = spawn(CHROME, ["--headless=new", "--remote-debugging-pipe", "--user-data-dir=" + dir, "--no-first-run", "--no-default-browser-check", "--disable-background-networking", "--disable-extensions", "--disable-sync", "--window-size=1200,820", "about:blank"], { stdio: ["ignore", "ignore", "ignore", "pipe", "pipe"] });
  smp.add(c.pid);
  let buf = "", id = 0;
  const waiters = new Map(), events = [];
  c.stdio[4].on("data", (d) => {
    buf += d;
    let i;
    while ((i = buf.indexOf("\0")) >= 0) {
      const m = JSON.parse(buf.slice(0, i)); buf = buf.slice(i + 1);
      if (m.id && waiters.has(m.id)) { waiters.get(m.id)(m); waiters.delete(m.id); }
      else if (m.method) for (const e of events) e(m);
    }
  });
  const send = (method, params = {}, sessionId) => new Promise((r, j) => {
    const n = ++id;
    waiters.set(n, (m) => (m.error ? j(new Error(m.error.message)) : r(m.result)));
    c.stdio[3].write(JSON.stringify({ id: n, method, params, sessionId }) + "\0");
  });
  const wait = (method, sid) => new Promise((r) => {
    const f = (m) => { if (m.method === method && m.sessionId === sid) { events.splice(events.indexOf(f), 1); r(m); } };
    events.push(f);
  });
  const { targetId } = await send("Target.createTarget", { url: "about:blank" });
  const { sessionId } = await send("Target.attachToTarget", { targetId, flatten: true });
  await send("Page.enable", {}, sessionId);
  const close = async () => {
    const done = new Promise((r) => c.once("exit", r));
    c.kill("SIGKILL");
    await done;
    await new Promise((r) => setTimeout(r, 100));
    fs.rmSync(dir, { recursive: true, force: true, maxRetries: 5 });
  };
  return { send: (m, p) => send(m, p, sessionId), wait: (m) => wait(m, sessionId), close };
}
const withTimeout = (p) => Promise.race([p, new Promise((_, j) => setTimeout(() => j(new Error("timeout")), TIMEOUT).unref())]);

async function chromeText(b, url) {
  const dcl = b.wait("Page.domContentEventFired");
  await b.send("Page.navigate", { url });
  await withTimeout(dcl);
  const r = await b.send("Runtime.evaluate", { expression: "document.body ? document.body.innerText.length : 0", returnByValue: true });
  return r.result.value;
}
async function chromeRender(b, url) {
  const load = b.wait("Page.loadEventFired");
  await b.send("Page.navigate", { url });
  await withTimeout(load);
  await b.send("Page.captureScreenshot", { format: "png" });
}

async function chromeCold(kind, url, smp) {
  const t0 = performance.now();
  const b = await chromeStart(smp);
  let ok = true, chars = 0;
  try {
    if (kind === "text") chars = await chromeText(b, url); else await chromeRender(b, url);
  } catch { ok = false; }
  const ms = performance.now() - t0;
  smp.tick();
  return { ms, ok, chars, close: b.close };
}

const median = (a) => { const s = [...a].sort((x, y) => x - y); return s.length ? s[Math.floor(s.length / 2)] : NaN; };
const r0 = (x) => Math.round(x);

async function single(engine, kind, url) {
  if (engine === "sangre") return sangreRun(kind === "text" ? "text" : "layout", url);
  const smp = sampler();
  const r = await chromeCold(kind, url, smp);
  const m = smp.stop();
  if (r.close) await r.close();
  return { ms: r.ms, ok: r.ok, ...m };
}

async function warm(engine) {
  // One long-lived process visiting every page in order.
  const smp = sampler();
  const times = [];
  let ok = 0;
  if (engine === "sangre") {
    const c = spawn(SANGRE, ["mcp", "--timeout", String(TIMEOUT)], { stdio: ["pipe", "pipe", "ignore"] });
    smp.add(c.pid);
    let buf = "", id = 0; const w = new Map();
    c.stdout.on("data", (d) => { buf += d; let i; while ((i = buf.indexOf("\n")) >= 0) { const m = JSON.parse(buf.slice(0, i)); buf = buf.slice(i + 1); w.get(m.id)(m); } });
    const rpc = (method, params) => new Promise((r) => { const n = ++id; w.set(n, r); c.stdin.write(JSON.stringify({ jsonrpc: "2.0", id: n, method, params }) + "\n"); });
    await rpc("initialize", { protocolVersion: "2025-06-18" });
    for (const url of pages) {
      const t0 = performance.now();
      const o = await rpc("tools/call", { name: "open", arguments: { url } });
      await rpc("tools/call", { name: "read", arguments: { max_chars: 200000 } });
      if (!o.result.isError) ok++;
      times.push(performance.now() - t0);
    }
    smp.tick();
    const m = smp.stop(); c.kill();
    return { total_ms: r0(times.reduce((a, b) => a + b, 0)), median_ms: r0(median(times)), ok, ...m };
  }
  const b = await chromeStart(smp);
  for (const url of pages) {
    const t0 = performance.now();
    try { await chromeText(b, url); ok++; } catch {}
    times.push(performance.now() - t0);
  }
  smp.tick();
  const m = smp.stop(); await b.close();
  return { total_ms: r0(times.reduce((a, b) => a + b, 0)), median_ms: r0(median(times)), ok, ...m };
}

async function parallel(engine) {
  const smp = sampler();
  const t0 = performance.now();
  const jobs = [];
  for (let i = 0; i < PAR; i++) {
    const url = pages[i % pages.length];
    jobs.push(engine === "sangre" ? sangreSession(url, smp) : chromeCold("text", url, smp));
  }
  const rs = await Promise.all(jobs);
  const wall = performance.now() - t0;
  smp.tick();
  const m = smp.stop();
  await Promise.all(rs.map((r) => r.close()));
  return { wall_ms: r0(wall), ok: rs.filter((r) => r.ok).length, ...m };
}

const results = { runs: RUNS, parallel_sessions: PAR, pages, single: {}, warm: {}, parallel: {} };
for (const kind of ["text", "render"]) {
  results.single[kind] = {};
  for (const url of pages) {
    const row = {};
    for (const engine of ["sangre", "chrome"]) {
      const xs = [];
      for (let i = 0; i < RUNS; i++) xs.push(await single(engine, kind, url));
      row[engine] = { ms: r0(median(xs.map((x) => x.ms))), rss_mb: median(xs.map((x) => x.rss_mb)), pss_mb: median(xs.map((x) => x.pss_mb)), ok: xs.filter((x) => x.ok).length };
    }
    results.single[kind][url] = row;
    console.error(kind, url, JSON.stringify(row));
  }
}
for (const engine of ["sangre", "chrome"]) {
  const w = [], p = [];
  for (let i = 0; i < RUNS; i++) w.push(await warm(engine));
  for (let i = 0; i < RUNS; i++) p.push(await parallel(engine));
  const med = (xs) => Object.fromEntries(Object.keys(xs[0]).map((k) => [k, median(xs.map((x) => x[k]))]));
  results.warm[engine] = med(w);
  results.parallel[engine] = med(p);
  console.error(engine, JSON.stringify(results.warm[engine]), JSON.stringify(results.parallel[engine]));
}
fs.writeFileSync(OUT, JSON.stringify(results, null, 2) + "\n");
fs.rmSync(helperDir, { recursive: true, force: true });
process.exit(0);
