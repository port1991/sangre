<p align="center"><img src="assets/sangre-logo.jpg" alt="Sangre logo" width="320"></p>

# Sangre

[![CI](https://github.com/port1991/sangre/actions/workflows/ci.yml/badge.svg)](https://github.com/port1991/sangre/actions/workflows/ci.yml)

A lightweight web browser for people and agents, built with Blood, by zatoshi.dev

> Sangre is an independent project by zatoshi.dev, built with the Blood programming language. It is not affiliated with or endorsed by the Blood project.

Sangre has its own HTML parser, CSS engine, layout engine and software renderer, all written in [Blood](https://github.com/anomalyco/blood). It opens a desktop window for browsing and also runs headless as a command-line tool and an MCP server, so AI agents can read and navigate the web without starting a full browser.

## Sangre vs headless Chrome

| Workload | v0.1 time | v0.2 time | Chrome time | v0.1 peak RSS | v0.2 peak RSS | Chrome peak RSS |
|---|---:|---:|---:|---:|---:|---:|
| Cold start to page text (median page) | 91 ms | 95 ms | 1710 ms | 6.5 MB | 7.6 MB | 1435 MB |
| Cold start to rendered page (median page) | 390 ms | 477 ms | 1863 ms | 13.9 MB | 13.2 MB | 1464.3 MB |
| One warm session reading 10 pages in a row | 1231 ms | 1151 ms | 8852 ms | 33.8 MB | 34.9 MB | 2600.1 MB |
| 10 parallel sessions, one page each | 365 ms | 396 ms | 8134 ms | 87.2 MB | 98.7 MB | 14630.3 MB |

**Method.** Ten public pages ([bench/pages.txt](bench/pages.txt)), 3 runs of every measurement, median reported. Chrome is Google Chrome 157.0.8103.78 in `--headless=new` mode with a fresh throwaway profile under `/tmp`, driven over the DevTools protocol. The v0.1 numbers come from the same benchmark run for the 0.1 release ([bench/results-v0.1.json](bench/results-v0.1.json)). Chrome was measured again alongside v0.2.

- *Cold start to page text*: `sangre text URL` from process start to exit, against launching Chrome, navigating, waiting for `DOMContentLoaded` and reading `document.body.innerText`.
- *Cold start to rendered page*: `sangre layout URL` (fetch HTML and stylesheets, parse, style, lay out and paint a 1200x820 frame; in v0.2 this also loads web fonts and the images in the first viewport), against launching Chrome, waiting for the `load` event and capturing a screenshot.
- *Warm session*: one running `sangre mcp` process, and one running Chrome, each visiting the ten pages in order.
- *Parallel sessions*: ten independent `sangre mcp` processes against ten independent Chrome processes, all started at once and kept alive until the last one finishes.

**Memory.** Sangre's single-process peak RSS comes from `wait4`. Chrome's is the sum of RSS over its whole process tree, sampled every 25 ms. Summed RSS counts shared pages more than once, so [bench/results.json](bench/results.json) also records PSS. Chrome's PSS is about 323 MB for one cold page and 2523.3 MB for ten parallel sessions.

**Hardware.** 8 vCPU Intel Xeon (KVM), 16 GB RAM, Debian GNU/Linux 13 (trixie), kernel 6.12.

**Read this fairly.** Sangre does much less work than Chrome. It runs no JavaScript, loads only the images in the first viewport and supports only a subset of CSS. These numbers show what a lightweight browser costs, not that Sangre is a faster replacement for Chrome. Timings include live network latency and machine load, which varied between runs: Chrome's cold text time was 886 ms in the v0.1 run and 1710 ms in this one.

**Images and web fonts.** Turning them on added at most 3.9 MB of peak RSS on these pages. Decoded images are capped at 16 MB per page.

Per-page numbers are in [bench/README.md](bench/README.md).

## Before and after

**Wikipedia main page: images and a grid layout**

| v0.1 | v0.2 |
|---|---|
| ![v0.1 wikipedia-main](docs/screenshots/v0.1/wikipedia-main.png) | ![v0.2 wikipedia-main](docs/screenshots/v0.2/wikipedia-main.png) |

**Spanish Wikipedia: grid layout and accented text**

| v0.1 | v0.2 |
|---|---|
| ![v0.1 es-wikipedia](docs/screenshots/v0.1/es-wikipedia.png) | ![v0.2 es-wikipedia](docs/screenshots/v0.2/es-wikipedia.png) |

**MDN: flexbox, grid and the Inter web font**

| v0.1 | v0.2 |
|---|---|
| ![v0.1 mdn](docs/screenshots/v0.1/mdn.png) | ![v0.2 mdn](docs/screenshots/v0.2/mdn.png) |

**Login form: after submitting, v0.2 keeps the session cookie**

| v0.1 | v0.2 |
|---|---|
| ![v0.1 login](docs/screenshots/v0.1/login.png) | ![v0.2 login](docs/screenshots/v0.2/login.png) |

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
- CSS subset: selectors, specificity and cascade, `!important`, custom properties, `@media`, `@import`, colors, fonts, margins, padding, borders, widths, `max-width`, `box-sizing`, tables, floats, flexbox, basic grid and relative, absolute and fixed positioning
- PNG, JPEG, GIF, WebP and BMP images, loaded lazily near the viewport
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

## Known limitations

- No JavaScript. Sites that build their content with scripts will look empty or incomplete.
- SVG, AVIF and CSS background images are not drawn. Animated GIFs show only the first frame. A page loads at most 64 images.
- CSS support is a subset. Grid has no explicit row sizing, pseudo-elements, transforms, masks, gradients, shadows, rounded corners and animations are missing, and `overflow` clipping is approximate, so complex layouts can be misaligned.
- Flexbox and grid items are laid out with simplified sizing rules. Sticky elements scroll with the page.
- Cookies work for plain HTML form logins. Logins that need JavaScript do not. SameSite uses an approximate site check rather than the full public suffix list.
- The bundled fonts cover Latin, Greek, Cyrillic and common symbols. CJK, Arabic, Indic scripts and emoji show as placeholders, and there is no text shaping or kerning.
- Web fonts must use TrueType outlines. CFF-based OpenType fonts are skipped, at most four web fonts load per page, and variable fonts use their default weight.
- Dropdown menus cannot be changed in the window. There is no clipboard support.
- Pages, images and fonts load synchronously, so the window waits while they are fetched.
- The desktop window needs X11 or XWayland on Linux. The CLI and MCP server do not.
- DuckDuckGo sometimes answers automated searches with a bot challenge.

## Roadmap

- **JavaScript:** a from-scratch engine in [sangre-js](https://github.com/port1991/sangre-js). See the [JavaScript engine plan](docs/js-engine-plan.md) and the [DOM binding interface](docs/dom-binding-interface.md).
- **v2:** hand JavaScript-heavy sites off to Chrome, so those pages work while the rest stay in Sangre.
- SVG and background images
- More complete grid, positioning and overflow handling
- Wider font coverage and text shaping
- Native windows on more platforms

Changes in each release are listed in [CHANGELOG.md](CHANGELOG.md).

## License

MIT. See [LICENSE](LICENSE). The bundled fonts are subsets of the DejaVu fonts; see [assets/DEJAVU-LICENSE](assets/DEJAVU-LICENSE).

Image resizing helpers in [pixlathe.blood](pixlathe.blood) are vendored from [pixlathe](https://github.com/port1991/pixlathe) (MIT). Image decoding and Brotli decompression use Blood's `image` and `brotli` packages.
