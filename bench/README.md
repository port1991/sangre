# Benchmarks

```sh
blood build sangre.main -o bin/sangre
node bench/bench.mjs --runs 3 --parallel 10
```

Needs Node.js 18 or newer, a C compiler (for the small `rusage.c` helper) and Google Chrome. Set `CHROME` or `SANGRE` to use other binaries.

For Sangre-only measurements, use the built-in [`sangre bench`](../docs/bench-cli.md) command.

| Workload | v0.2 time | v0.3 time | Chrome time | v0.2 peak RSS | v0.3 peak RSS | Chrome peak RSS |
|---|---:|---:|---:|---:|---:|---:|
| Cold start to page text (median page) | 81 ms | 107 ms | 656 ms | 7.6 MB | 7.9 MB | 1428.5 MB |
| Cold start to rendered page (median page) | 494 ms | 499 ms | 792 ms | 13.1 MB | 14.9 MB | 1446.7 MB |
| One warm session reading 10 pages in a row | 1134 ms | 1305 ms | 3017 ms | 34.9 MB | 35 MB | 2644.8 MB |
| 10 parallel sessions, one page each | 322 ms | 354 ms | 3697 ms | 98.1 MB | 100 MB | 14545.9 MB |

**Method.** Ten public pages ([bench/pages.txt](pages.txt)), 3 runs of every measurement, median reported. Chrome is Google Chrome 157.0.8103.78 in `--headless=new` mode with a fresh throwaway profile under `/tmp`, driven over the DevTools protocol. v0.3 and Chrome were measured together ([bench/results.json](results.json)). v0.2 was measured again on the same machine right after ([bench/results-v0.2-rerun.json](results-v0.2-rerun.json)).

- *Cold start to page text*: `sangre text URL` from process start to exit, against launching Chrome, navigating, waiting for `DOMContentLoaded` and reading `document.body.innerText`.
- *Cold start to rendered page*: `sangre layout URL` (fetch HTML and stylesheets, parse, style, lay out and paint a 1200x820 frame, including web fonts and the images in the first viewport), against launching Chrome, waiting for the `load` event and capturing a screenshot.
- *Warm session*: one running `sangre mcp` process, and one running Chrome, each visiting the ten pages in order.
- *Parallel sessions*: ten independent `sangre mcp` processes against ten independent Chrome processes, all started at once and kept alive until the last one finishes.

**Memory.** Sangre's single-process peak RSS comes from `wait4`. Chrome's is the sum of RSS over its whole process tree, sampled every 25 ms. Summed RSS counts shared pages more than once, so [bench/results.json](results.json) also records PSS. Chrome's PSS is about 435 MB for one cold page and 2555.1 MB for ten parallel sessions.

**Cost of v0.3.** Rendering uses about 2 MB more on the median page and about 9 MB more on RFC 9110, where v0.3 now loads the imported stylesheets and their web fonts. Hacker News and RFC 9110 render more slowly, and v0.3 fetches images or fonts on those pages that v0.2 skipped. MDN and the Rust book render faster, in line with stylesheets and images now loading in parallel. Cold text start is about 25 ms slower. A second v0.3 run taken right after the v0.2 rerun measured 512 ms to render, 1021 ms for the warm session and 331 ms for the parallel sessions, so the session timings are within run-to-run variation.

**Hardware.** 8 vCPU Intel Xeon (KVM), 16 GB RAM, Debian GNU/Linux 13 (trixie), kernel 6.12.

**Read this fairly.** Sangre does much less work than Chrome. It runs no JavaScript, loads only the images in the first viewport and supports only a subset of CSS. These numbers show what a lightweight browser costs, not that Sangre is a faster replacement for Chrome. Timings include live network latency and machine load, which varied between runs: Chrome's cold text time was 1710 ms in the v0.2 release run and 656 ms in this one.

## Per page

| Page | v0.2 text (ms) | v0.3 text (ms) | Chrome text (ms) | v0.2 render (ms) | v0.3 render (ms) | Chrome render (ms) | v0.2 render RSS (MB) | v0.3 render RSS (MB) | Chrome render RSS (MB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| example.com | 75 | 70 | 445 | 90 | 79 | 560 | 10.8 | 10.6 | 1401.5 |
| Wikipedia: Web browser | 39 | 43 | 571 | 319 | 312 | 778 | 16 | 19.7 | 1468.9 |
| Wikipedia: HTTP | 40 | 47 | 623 | 389 | 399 | 805 | 20.2 | 25.1 | 1473.9 |
| Python tutorial | 141 | 131 | 748 | 713 | 563 | 777 | 12.7 | 15.7 | 1433.6 |
| Hacker News | 310 | 311 | 919 | 630 | 979 | 1041 | 11.4 | 12.4 | 1406.5 |
| RFC 9110 | 172 | 200 | 1256 | 278 | 503 | 1403 | 42.5 | 51.6 | 1562.1 |
| MDN: HTML | 86 | 126 | 692 | 2397 | 770 | 695 | 13.4 | 14.1 | 1459 |
| W3C: HTML + CSS | 60 | 88 | 473 | 621 | 726 | 1316 | 11.5 | 12.2 | 1433.8 |
| Effective Go | 146 | 144 | 688 | 424 | 494 | 946 | 15.7 | 17.2 | 1468.1 |
| Rust book | 36 | 35 | 544 | 563 | 232 | 640 | 12.3 | 13.5 | 1434.3 |

## Cost of images and web fonts

Measured with `sangre bench bench/pages.txt --runs 3 --parallel 2`, once with media and once with `--no-media`. Raw output is in [media-on.json](media-on.json) and [media-off.json](media-off.json).

| Page | Images | Web fonts | Peak RSS without media (MB) | Peak RSS with media (MB) | Render without media (ms) | Render with media (ms) |
|---|---:|---:|---:|---:|---:|---:|
| example.com | 0 | 0 | 10.7 | 10.7 | 75 | 82 |
| Wikipedia: Web browser | 4 | 0 | 18.8 | 20.1 | 174 | 300 |
| Wikipedia: HTTP | 4 | 0 | 24.3 | 25.2 | 222 | 390 |
| Python tutorial | 1 | 1 | 13.1 | 13.4 | 368 | 745 |
| Hacker News | 2 | 0 | 12.2 | 12.7 | 627 | 884 |
| RFC 9110 | 0 | 2 | 52.2 | 52.5 | 342 | 470 |
| MDN: HTML | 0 | 2 | 14.3 | 15.1 | 476 | 739 |
| W3C: HTML + CSS | 4 | 2 | 11.7 | 12.7 | 298 | 719 |
| Effective Go | 1 | 1 | 16.7 | 15.9 | 282 | 499 |
| Rust book | 0 | 3 | 13.1 | 14.1 | 119 | 243 |

Decoded images are capped at 16 MB per page, and images longer than 1200 pixels on a side are scaled down.

## Cost of JavaScript

Measured on Dec 31, 2026 with sangre-js `17b07b71`, using `sangre bench bench/pages.txt --runs 3 --parallel 2`, once without and once with `--js`. The click counter page was served locally and measured with 5 runs. Raw output is in [js-off.json](js-off.json), [js-on.json](js-on.json), [js-click-off.json](js-click-off.json) and [js-click-on.json](js-click-on.json).

| Page | Render without JS (ms) | Render with --js (ms) | Peak RSS without JS (MB) | Peak RSS with --js (MB) |
|---|---:|---:|---:|---:|
| example.com | 75 | 154 | 12.0 | 12.8 |
| Wikipedia: Web browser | 297 | 357 | 21.3 | 21.6 |
| Wikipedia: HTTP | 394 | 449 | 26.3 | 27.2 |
| Python tutorial | 356 | 434 | 14.5 | 16.6 |
| Hacker News | 927 | 1256 | 13.7 | 13.8 |
| RFC 9110 | 436 | 618 | 53.2 | 53.7 |
| MDN: HTML | 504 | 420 | 16.2 | 16.9 |
| W3C: HTML + CSS | 607 | 600 | 13.8 | 13.7 |
| Effective Go | 425 | 857 | 17.0 | 28.1 |
| Rust book | 213 | 349 | 15.2 | 26.6 |
| Median of the ten pages | 410 | 442 | 15.7 | 19.2 |
| Click counter (local) | 4 | 4 | 10.7 | 12.1 |

Most scripts on these sites stop early because sangre-js does not support all of JavaScript yet, so these numbers understate what a complete engine would cost.

**Comparison with the previous engine pin** (both measured Dec 31, 2026):

| Workload | Render, sangre-js `2974ccf` (ms) | Render, sangre-js `17b07b71` (ms) | Peak RSS, `2974ccf` (MB) | Peak RSS, `17b07b71` (MB) |
|---|---:|---:|---:|---:|
| Median of the ten pages, without JS | 408 | 410 | 15.4 | 15.7 |
| Median of the ten pages, with --js | 498 | 442 | 19.0 | 19.2 |
| Effective Go, with --js | 636 | 857 | 22.4 | 28.1 |
| Rust book, with --js | 313 | 349 | 31.9 | 26.6 |
| Click counter, without JS | 4 | 4 | 10.7 | 10.7 |
| Click counter, with --js | 5 | 4 | 12.4 | 12.1 |

Effective Go uses more peak memory with the new engine in both VM and tree mode. Network conditions vary between runs.
