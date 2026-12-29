# Benchmarks

```sh
blood build sangre.main -o bin/sangre
node bench/bench.mjs --runs 3 --parallel 10
```

Needs Node.js 18 or newer, a C compiler (for the small `rusage.c` helper) and Google Chrome. Set `CHROME` or `SANGRE` to use other binaries.

| Workload | Sangre time | Chrome time | Sangre peak RSS | Chrome peak RSS |
|---|---:|---:|---:|---:|
| Cold start to page text (median page) | 91 ms | 886 ms | 6.5 MB | 1439.9 MB |
| Cold start to rendered page (median page) | 390 ms | 2558 ms | 13.9 MB | 1451.7 MB |
| One warm session reading 10 pages in a row | 1231 ms | 8751 ms | 33.8 MB | 2578.1 MB |
| 10 parallel sessions, one page each | 365 ms | 6685 ms | 87.2 MB | 14512.3 MB |

**Method.** Ten public pages ([bench/pages.txt](pages.txt)), 3 runs of every measurement, median reported. Chrome is Google Chrome 157 in `--headless=new` mode with a fresh throwaway profile under `/tmp`, driven over the DevTools protocol.

- *Cold start to page text*: `sangre text URL` from process start to exit, against launching Chrome, navigating, waiting for `DOMContentLoaded` and reading `document.body.innerText`.
- *Cold start to rendered page*: `sangre layout URL` (fetch HTML and stylesheets, parse, style, lay out and paint a 1200x820 frame), against launching Chrome, waiting for the `load` event and capturing a screenshot.
- *Warm session*: one running `sangre mcp` process, and one running Chrome, each visiting the ten pages in order.
- *Parallel sessions*: ten independent `sangre mcp` processes against ten independent Chrome processes, all started at once and kept alive until the last one finishes.

**Memory.** Sangre's single-process peak RSS comes from `wait4`. Chrome's is the sum of RSS over its whole process tree, sampled every 25 ms. Summed RSS counts shared pages more than once, so [bench/results.json](results.json) also records PSS. Chrome's PSS is about 429.1 MB for one cold page and 2508.2 MB for ten parallel sessions.

**Hardware.** 8 vCPU Intel Xeon (KVM), 16 GB RAM, Debian GNU/Linux 13 (trixie), kernel 6.12.

**Read this fairly.** Sangre does much less work than Chrome. It runs no JavaScript, loads no images or web fonts, and supports only a subset of CSS. These numbers show what a text-first browser costs, not that Sangre is a faster replacement for Chrome. Timings include live network latency, which varied between runs.

## Per page

| Page | Sangre text (ms) | Chrome text (ms) | Sangre render (ms) | Chrome render (ms) | Sangre render RSS (MB) | Chrome render RSS (MB) |
|---|---:|---:|---:|---:|---:|---:|
| example.com | 84 | 705 | 90 | 873 | 12.8 | 1404.1 |
| Wikipedia: Web browser | 43 | 763 | 210 | 986 | 16.6 | 1481.6 |
| Wikipedia: HTTP | 48 | 886 | 226 | 3816 | 19.7 | 1512.9 |
| Python tutorial | 77 | 917 | 380 | 2102 | 13.9 | 1416.1 |
| Hacker News | 308 | 1086 | 652 | 2172 | 13 | 1404.5 |
| RFC 9110 | 177 | 1642 | 513 | 3990 | 36.2 | 1531 |
| MDN: HTML | 93 | 815 | 689 | 2558 | 13.9 | 1451.7 |
| W3C: HTML + CSS | 91 | 650 | 191 | 3122 | 12.8 | 1431.1 |
| Effective Go | 133 | 887 | 390 | 2568 | 15.7 | 1467.4 |
| Rust book | 52 | 640 | 402 | 1698 | 12.8 | 1431.5 |
