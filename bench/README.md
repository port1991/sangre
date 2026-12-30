# Benchmarks

```sh
blood build sangre.main -o bin/sangre
node bench/bench.mjs --runs 3 --parallel 10
```

Needs Node.js 18 or newer, a C compiler (for the small `rusage.c` helper) and Google Chrome. Set `CHROME` or `SANGRE` to use other binaries.

For Sangre-only measurements, use the built-in [`sangre bench`](../docs/bench-cli.md) command.

| Workload | v0.1 time | v0.2 time | Chrome time | v0.1 peak RSS | v0.2 peak RSS | Chrome peak RSS |
|---|---:|---:|---:|---:|---:|---:|
| Cold start to page text (median page) | 91 ms | 95 ms | 1710 ms | 6.5 MB | 7.6 MB | 1435 MB |
| Cold start to rendered page (median page) | 390 ms | 477 ms | 1863 ms | 13.9 MB | 13.2 MB | 1464.3 MB |
| One warm session reading 10 pages in a row | 1231 ms | 1151 ms | 8852 ms | 33.8 MB | 34.9 MB | 2600.1 MB |
| 10 parallel sessions, one page each | 365 ms | 396 ms | 8134 ms | 87.2 MB | 98.7 MB | 14630.3 MB |

**Method.** Ten public pages ([bench/pages.txt](pages.txt)), 3 runs of every measurement, median reported. Chrome is Google Chrome 157.0.8103.78 in `--headless=new` mode with a fresh throwaway profile under `/tmp`, driven over the DevTools protocol. The v0.1 numbers come from the same benchmark run for the 0.1 release ([bench/results-v0.1.json](results-v0.1.json)). Chrome was measured again alongside v0.2.

- *Cold start to page text*: `sangre text URL` from process start to exit, against launching Chrome, navigating, waiting for `DOMContentLoaded` and reading `document.body.innerText`.
- *Cold start to rendered page*: `sangre layout URL` (fetch HTML and stylesheets, parse, style, lay out and paint a 1200x820 frame; in v0.2 this also loads web fonts and the images in the first viewport), against launching Chrome, waiting for the `load` event and capturing a screenshot.
- *Warm session*: one running `sangre mcp` process, and one running Chrome, each visiting the ten pages in order.
- *Parallel sessions*: ten independent `sangre mcp` processes against ten independent Chrome processes, all started at once and kept alive until the last one finishes.

**Memory.** Sangre's single-process peak RSS comes from `wait4`. Chrome's is the sum of RSS over its whole process tree, sampled every 25 ms. Summed RSS counts shared pages more than once, so [bench/results.json](results.json) also records PSS. Chrome's PSS is about 323 MB for one cold page and 2523.3 MB for ten parallel sessions.

**Hardware.** 8 vCPU Intel Xeon (KVM), 16 GB RAM, Debian GNU/Linux 13 (trixie), kernel 6.12.

**Read this fairly.** Sangre does much less work than Chrome. It runs no JavaScript, loads only the images in the first viewport and supports only a subset of CSS. These numbers show what a lightweight browser costs, not that Sangre is a faster replacement for Chrome. Timings include live network latency and machine load, which varied between runs: Chrome's cold text time was 886 ms in the v0.1 run and 1710 ms in this one.

## Per page

| Page | v0.1 text (ms) | v0.2 text (ms) | Chrome text (ms) | v0.1 render (ms) | v0.2 render (ms) | Chrome render (ms) | v0.1 render RSS (MB) | v0.2 render RSS (MB) | Chrome render RSS (MB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| example.com | 84 | 45 | 1216 | 90 | 96 | 1277 | 12.8 | 10.8 | 1403.2 |
| Wikipedia: Web browser | 43 | 65 | 1533 | 210 | 473 | 1492 | 16.6 | 16 | 1486.7 |
| Wikipedia: HTTP | 48 | 74 | 1710 | 226 | 477 | 1675 | 19.7 | 19.9 | 1491.9 |
| Python tutorial | 77 | 95 | 1810 | 380 | 450 | 1618 | 13.9 | 12.6 | 1439.3 |
| Hacker News | 308 | 351 | 1753 | 652 | 650 | 1863 | 13 | 11.2 | 1411.4 |
| RFC 9110 | 177 | 210 | 4038 | 513 | 374 | 3265 | 36.2 | 42.1 | 1514.6 |
| MDN: HTML | 93 | 122 | 2200 | 689 | 1585 | 2487 | 13.9 | 13.2 | 1464.3 |
| W3C: HTML + CSS | 91 | 95 | 1609 | 191 | 707 | 2554 | 12.8 | 11.3 | 1438.2 |
| Effective Go | 133 | 155 | 1574 | 390 | 475 | 2969 | 15.7 | 15.6 | 1475.7 |
| Rust book | 52 | 48 | 1166 | 402 | 609 | 1590 | 12.8 | 12.2 | 1438.6 |

## Cost of images and web fonts

Measured with `sangre bench bench/pages.txt --runs 3 --parallel 2`, once with media and once with `--no-media`. Raw output is in [media-on.json](media-on.json) and [media-off.json](media-off.json).

| Page | Images | Web fonts | Peak RSS without media (MB) | Peak RSS with media (MB) | Render without media (ms) | Render with media (ms) |
|---|---:|---:|---:|---:|---:|---:|
| example.com | 0 | 0 | 11.0 | 11.0 | 90 | 82 |
| Wikipedia: Web browser | 2 | 0 | 16.1 | 20.1 | 299 | 533 |
| Wikipedia: HTTP | 2 | 0 | 20.0 | 20.4 | 379 | 656 |
| Python tutorial | 0 | 1 | 12.7 | 12.9 | 485 | 536 |
| Hacker News | 0 | 0 | 11.4 | 11.5 | 671 | 908 |
| RFC 9110 | 0 | 0 | 42.9 | 43.0 | 380 | 476 |
| MDN: HTML | 0 | 2 | 12.8 | 13.7 | 1316 | 1639 |
| W3C: HTML + CSS | 1 | 2 | 11.6 | 11.6 | 282 | 731 |
| Effective Go | 0 | 1 | 15.6 | 16.1 | 382 | 461 |
| Rust book | 0 | 3 | 11.6 | 12.5 | 511 | 609 |

Decoded images are capped at 16 MB per page, and images longer than 1200 pixels on a side are scaled down.
