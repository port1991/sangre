<p align="center"><img src="assets/sangre-logo.jpg" alt="Sangre logo" width="320"></p>

# Sangre

[![CI](https://github.com/port1991/sangre/actions/workflows/ci.yml/badge.svg)](https://github.com/port1991/sangre/actions/workflows/ci.yml)

A lightweight web browser for people and agents, built with Blood, by zatoshi.dev

> Sangre is an independent project by zatoshi.dev, built with the Blood programming language. It is not affiliated with or endorsed by the Blood project.

Sangre has its own HTML parser, CSS engine, layout engine and software renderer, all written in [Blood](https://github.com/anomalyco/blood). It opens a desktop window for browsing and also runs headless as a command-line tool and an MCP server, so AI agents can read and navigate the web without starting a full browser.

## Sangre vs headless Chrome

| Workload | v0.2 time | v0.3 time | Chrome time | v0.2 peak RSS | v0.3 peak RSS | Chrome peak RSS |
|---|---:|---:|---:|---:|---:|---:|
| Cold start to page text (median page) | 81 ms | 107 ms | 656 ms | 7.6 MB | 7.9 MB | 1428.5 MB |
| Cold start to rendered page (median page) | 494 ms | 499 ms | 792 ms | 13.1 MB | 14.9 MB | 1446.7 MB |
| One warm session reading 10 pages in a row | 1134 ms | 1305 ms | 3017 ms | 34.9 MB | 35 MB | 2644.8 MB |
| 10 parallel sessions, one page each | 322 ms | 354 ms | 3697 ms | 98.1 MB | 100 MB | 14545.9 MB |

**Method.** Ten public pages ([bench/pages.txt](bench/pages.txt)), 3 runs of every measurement, median reported. Chrome is Google Chrome 157.0.8103.78 in `--headless=new` mode with a fresh throwaway profile under `/tmp`, driven over the DevTools protocol. v0.3 and Chrome were measured together ([bench/results.json](bench/results.json)). v0.2 was measured again on the same machine right after ([bench/results-v0.2-rerun.json](bench/results-v0.2-rerun.json)).

- *Cold start to page text*: `sangre text URL` from process start to exit, against launching Chrome, navigating, waiting for `DOMContentLoaded` and reading `document.body.innerText`.
- *Cold start to rendered page*: `sangre layout URL` (fetch HTML and stylesheets, parse, style, lay out and paint a 1200x820 frame, including web fonts and the images in the first viewport), against launching Chrome, waiting for the `load` event and capturing a screenshot.
- *Warm session*: one running `sangre mcp` process, and one running Chrome, each visiting the ten pages in order.
- *Parallel sessions*: ten independent `sangre mcp` processes against ten independent Chrome processes, all started at once and kept alive until the last one finishes.

**Memory.** Sangre's single-process peak RSS comes from `wait4`. Chrome's is the sum of RSS over its whole process tree, sampled every 25 ms. Summed RSS counts shared pages more than once, so [bench/results.json](bench/results.json) also records PSS. Chrome's PSS is about 435 MB for one cold page and 2555.1 MB for ten parallel sessions.

**Cost of v0.3.** Rendering uses about 2 MB more on the median page and about 9 MB more on RFC 9110, where v0.3 now loads the imported stylesheets and their web fonts. Hacker News and RFC 9110 render more slowly, and v0.3 fetches images or fonts on those pages that v0.2 skipped. MDN and the Rust book render faster, in line with stylesheets and images now loading in parallel. Cold text start is about 25 ms slower. A second v0.3 run taken right after the v0.2 rerun measured 512 ms to render, 1021 ms for the warm session and 331 ms for the parallel sessions, so the session timings are within run-to-run variation.

**Hardware.** 8 vCPU Intel Xeon (KVM), 16 GB RAM, Debian GNU/Linux 13 (trixie), kernel 6.12.

**Read this fairly.** Sangre does much less work than Chrome. It runs no JavaScript, loads only the images in the first viewport and supports only a subset of CSS. These numbers show what a lightweight browser costs, not that Sangre is a faster replacement for Chrome. Timings include live network latency and machine load, which varied between runs: Chrome's cold text time was 1710 ms in the v0.2 release run and 656 ms in this one.

**Images and web fonts.** Turning them on added at most 1.3 MB of peak RSS on these pages. Decoded images are capped at 16 MB per page.

Per-page numbers are in [bench/README.md](bench/README.md).

## Rendering accuracy

| Measure | v0.2 | v0.3 |
|---|---:|---:|
| Real sites matching Chrome | 11 of 48 | 18 of 48 |
| Median pixels differing from Chrome | 24.7% | 13.8% |
| CSS 2.1 reference tests | 10 of 72 | 69 of 72 |

A site matches when at most 10% of its pixels differ from a Chrome screenshot of the same page at 1200x820. A reference test passes when the test page and its reference render identically. Most remaining site differences come from JavaScript-driven content, unsupported CSS and font metrics.

## Before and after

**PostgreSQL: a gradient over a background image**

| v0.2 | v0.3 |
|---|---|
| ![v0.2 postgresql](docs/screenshots/v0.3/postgresql-before.png) | ![v0.3 postgresql](docs/screenshots/v0.3/postgresql-after.png) |

**rust-lang.org: SVG logo and layout**

| v0.2 | v0.3 |
|---|---|
| ![v0.2 rust-lang](docs/screenshots/v0.3/rust-lang-before.png) | ![v0.3 rust-lang](docs/screenshots/v0.3/rust-lang-after.png) |

**TypeScript**

| v0.2 | v0.3 |
|---|---|
| ![v0.2 typescript](docs/screenshots/v0.3/typescript-before.png) | ![v0.3 typescript](docs/screenshots/v0.3/typescript-after.png) |

**GitHub: cascade layers**

| v0.2 | v0.3 |
|---|---|
| ![v0.2 github](docs/screenshots/v0.3/github-before.png) | ![v0.3 github](docs/screenshots/v0.3/github-after.png) |

**SQLite**

| v0.2 | v0.3 |
|---|---|
| ![v0.2 sqlite](docs/screenshots/v0.3/sqlite-before.png) | ![v0.3 sqlite](docs/screenshots/v0.3/sqlite-after.png) |

**curl**

| v0.2 | v0.3 |
|---|---|
| ![v0.2 curl](docs/screenshots/v0.3/curl-before.png) | ![v0.3 curl](docs/screenshots/v0.3/curl-after.png) |

**kernel.org**

| v0.2 | v0.3 |
|---|---|
| ![v0.2 kernel](docs/screenshots/v0.3/kernel-before.png) | ![v0.3 kernel](docs/screenshots/v0.3/kernel-after.png) |

Earlier comparisons are in [docs/screenshots/v0.1](docs/screenshots/v0.1) and [docs/screenshots/v0.2](docs/screenshots/v0.2).

## Screenshots

![Sangre start page](docs/screenshots/start.png)

![Python documentation in Sangre](docs/screenshots/python-docs.png)

![Wikipedia article in Sangre](docs/screenshots/wikipedia.png)

![Reader mode](docs/screenshots/reader.png)

![Hacker News in Sangre](docs/screenshots/hacker-news.png)

![example.com in Sangre](docs/screenshots/example.png)

## Features

- Tabs, an address bar, back and forward, reload, bookmarks and history
- DuckDuckGo search from the address bar and the start page
- Reader mode that keeps the main article and drops navigation
- HTML parser that copes with real-world markup: unclosed tags, entities, raw script and style blocks
- CSS subset: selectors, specificity and cascade, `@layer`, nesting, `!important`, custom properties, `@media`, `@import`, colors, fonts, margins, padding, borders, widths, `max-width`, `box-sizing`, tables, floats, flexbox, grid, generated `::before` and `::after` text, and relative, absolute, fixed and sticky positioning
- Background images and linear and radial gradients
- Inline SVG and SVG images
- PNG, JPEG, GIF, WebP, BMP and SVG images, loaded lazily near the viewport
- Cookies and sessions, saved per profile
- TrueType text rendering with Latin, Greek, Cyrillic and symbol coverage, and TTF, WOFF and WOFF2 web fonts
- Form input and submission in the window and through the agent tools
- Headless CLI, an interactive agent session and a stdio MCP server
- `sangre bench`, a stable JSON measurement command
- Separate sessions per agent, each with its own cookies, with timeouts, a page size cap, a redirect cap and http/https only

## Install

Install Blood 0.0.26:

```sh
curl -fsSL https://blood-lang.org/install.sh | sh
```

Then build Sangre:

```sh
git clone https://github.com/port1991/sangre
cd sangre
blood pkg fetch
blood build sangre.main -o bin/sangre
```

## Usage

### Browser window

```sh
bin/sangre
bin/sangre https://en.wikipedia.org/wiki/Web_browser
```

| Keys | Action |
|---|---|
| Ctrl+L | Focus the address bar |
| Ctrl+T / Ctrl+W | New tab / close tab |
| Ctrl+Tab | Next tab |
| Ctrl+D | Bookmark this page |
| Ctrl+B / Ctrl+H | Bookmarks / history |
| Ctrl+E | Reader mode |
| Ctrl+R or F5 | Reload |
| Alt+Left / Alt+Right | Back / forward |
| Ctrl+Q | Quit |

Bookmarks and history are saved in `~/.local/share/sangre/profile.json` and persistent cookies in `cookies.json` beside it, or in `$SANGRE_HOME` if set.

The window is a native X11 client written in Blood. It talks to the X server over its Unix socket and draws into its own framebuffer, so it needs no GUI toolkit or GPU driver. It runs on X11 and on XWayland.

### Command line

```console
$ bin/sangre text https://example.com/
Example Domain
https://example.com/

This domain is for use in documentation examples without needing permission. This is not a service; avoid relying on it for testing and monitoring purposes.

$ bin/sangre layout https://en.wikipedia.org/wiki/Web_browser
{"url":"https://en.wikipedia.org/wiki/Web_browser","status":200,"nodes":7669,"items":2786,"height":9418,"fetch_ms":137,"layout_ms":857,"paint_ms":12}
```

Other commands: `sangre links URL`, `sangre forms URL`, `sangre search QUERY`, `sangre screenshot URL out.png`. Add `--reader` to `text` or `screenshot` for reader mode, or `--no-media` to skip images and web fonts.

`sangre bench urls.txt --runs 3 --parallel 4 --mode render` measures a list of pages and prints JSON. See [docs/bench-cli.md](docs/bench-cli.md).

### Agent session

`sangre agent` reads one command per line: `open URL`, `read`, `links [filter]`, `click N|text`, `forms`, `fill FORM FIELD VALUE`, `submit FORM`, `back`, `forward`, `search QUERY`, `quit`.

```console
$ printf 'open https://docs.python.org/3/tutorial/introduction.html\nclick 3\nquit\n' | bin/sangre agent
ok
url: https://docs.python.org/3/tutorial/introduction.html
status: 200
title: 3. An Informal Introduction to Python — Python 3.15.3 documentation
links: 62
forms: 3
.
ok
url: https://docs.python.org/3/tutorial/controlflow.html
status: 200
title: 4. More Control Flow Tools — Python 3.15.3 documentation
links: 90
forms: 3
.
```

### MCP server

```json
{
  "mcpServers": {
    "sangre": { "command": "/path/to/sangre/bin/sangre", "args": ["mcp"] }
  }
}
```

Tools: `open`, `read`, `links`, `click`, `forms`, `fill`, `submit`, `back`, `forward`, `search`, `list_sessions`, `close_session`. Every tool takes an optional `session` id, so each agent keeps its own history. Up to 16 sessions can be open at once. Each session has its own in-memory cookie jar. Add `--profile NAME` to `mcp` or `agent` to keep persistent cookies in a named profile.

### JavaScript

`--js` runs page scripts with [sangre-js](https://github.com/port1991/sangre-js). It is off by default, and without it Sangre behaves as before. The flag works with the window, the command line, `agent`, `mcp` and `bench`.

```console
$ printf 'open http://127.0.0.1:8000/click-counter.html\nclick #inc\nselect #count\nconsole\nquit\n' | bin/sangre agent --js --allow-private
```

With `--js`, `click` accepts a CSS selector, and `select SELECTOR` and `console` are available in `agent` and `mcp`. `sangre console URL` prints a page's console output and script errors. The engine runs scripts on its bytecode VM by default and supports `eval`, destructuring, and default and rest parameters. For debugging, add `--js-mode tree` to use the tree-walker, or `--js-mode vm` to use the VM explicitly. This flag does not turn JavaScript on by itself. The engine collects unreachable JavaScript objects, and Sangre frees detached nodes when the page settles.

![Click counter after the acceptance sequence](docs/screenshots/js/click-counter.png)

### Limits

| Option | Default |
|---|---|
| `--timeout MS` | 15000 |
| `--max-bytes N` | 4194304 |
| `--max-redirects N` | 8 |
| `--allow-private` | off; local and private hosts are blocked |

Only `http` and `https` URLs are fetched, and every redirect is checked again.

## Tests

```sh
blood check
blood lint
blood test
```

The unit tests cover parsing, CSS, layout, images, cookies, fonts, painting, networking policy, sessions, the MCP protocol, the bench command and the window's controls. Network tests use a stubbed HTTP client.

The MCP end-to-end test drives the real server with the official Python MCP SDK against public pages:

```sh
uv run --with mcp tools/mcp_e2e.py bin/sangre
```

The bench smoke test runs `sangre bench` against a local server:

```sh
python3 tools/bench_smoke.py bin/sangre
```

The JavaScript end-to-end test drives the click counter page through the MCP and agent bridges:

```sh
python3 tools/js_e2e.py bin/sangre
```

## Known limitations

- JavaScript is off unless `--js` is given. With `--js`, sangre-js supports only part of the language and the DOM, so most real sites' scripts stop with errors. Module scripts are skipped, and `fetch` is limited to same-origin GET and POST. The garbage collector keeps a detached node alive if that node has event listeners, even when JavaScript can no longer reach it.
- AVIF images are not drawn. Animated GIFs show only the first frame. A page loads at most 64 images.
- SVG support covers paths, basic shapes, fill, stroke, transforms and `<use>`. SVG text, filters, masks and clip paths are not drawn.
- At most two background layers are drawn per element.
- CSS support is a subset. Masks, shadows, filters, rotation and scaling transforms and animations are missing, and `overflow` clipping is approximate, so complex layouts can be misaligned.
- `::before` and `::after` only draw inline text. Positioned or block pseudo-elements are skipped, and icon fonts show as blank space.
- Flexbox, grid and table layout use simplified sizing rules. Collapsed table borders and some margin collapsing cases are approximate.
- `<iframe>` and `<object>` content is not embedded.
- Some servers that only offer TLS 1.2 fail the TLS handshake.
- Cookies work for plain HTML form logins. Logins that need JavaScript do not. SameSite uses an approximate site check rather than the full public suffix list.
- The bundled fonts cover Latin, Greek, Cyrillic and common symbols. CJK, Arabic, Indic scripts and emoji show as placeholders, and there is no text shaping or kerning.
- Web fonts must use TrueType outlines. CFF-based OpenType fonts are skipped, at most four web fonts load per page, and variable fonts use their default weight.
- Dropdown menus cannot be changed in the window. There is no clipboard support.
- Stylesheets and images load in parallel, but the window still waits while a page is fetched.
- The desktop window needs X11 or XWayland on Linux. The CLI and MCP server do not.
- DuckDuckGo sometimes answers automated searches with a bot challenge.

## Roadmap

- **JavaScript:** wider language and DOM support in [sangre-js](https://github.com/port1991/sangre-js), available now behind `--js`. See the [JavaScript engine plan](docs/js-engine-plan.md) and the [DOM binding interface](docs/dom-binding-interface.md).
- **v2:** hand JavaScript-heavy sites off to Chrome, so those pages work while the rest stay in Sangre.
- More complete grid, positioning, pseudo-element and overflow handling
- Shadows, masks and more transforms
- Wider font coverage and text shaping
- Native windows on more platforms

Changes in each release are listed in [CHANGELOG.md](CHANGELOG.md).

## License

MIT. See [LICENSE](LICENSE). The bundled sans-serif fonts are subsets of Liberation Sans ([assets/LIBERATION-LICENSE](assets/LIBERATION-LICENSE)) and the monospace font is a subset of DejaVu Sans Mono ([assets/DEJAVU-LICENSE](assets/DEJAVU-LICENSE)).

Image resizing helpers in [pixlathe.blood](pixlathe.blood) are vendored from [pixlathe](https://github.com/port1991/pixlathe) (MIT). Image decoding and Brotli decompression use Blood's `image` and `brotli` packages.
