<p align="center"><img src="assets/sangre-logo.jpg" alt="Sangre logo" width="320"></p>

# Sangre

[![CI](https://github.com/port1991/sangre/actions/workflows/ci.yml/badge.svg)](https://github.com/port1991/sangre/actions/workflows/ci.yml)

A lightweight web browser for people and agents, built with Blood, by zatoshi.dev

> Sangre is an independent project by zatoshi.dev, built with the Blood programming language. It is not affiliated with or endorsed by the Blood project.

Sangre has its own HTML parser, CSS engine, layout engine and software renderer, all written in [Blood](https://github.com/anomalyco/blood). It opens a desktop window for browsing and also runs headless as a command-line tool and an MCP server, so AI agents can read and navigate the web without starting a full browser.

## Sangre vs headless Chrome

| Workload | Sangre time | Chrome time | Sangre peak RSS | Chrome peak RSS |
|---|---:|---:|---:|---:|
| Cold start to page text (median page) | 91 ms | 886 ms | 6.5 MB | 1439.9 MB |
| Cold start to rendered page (median page) | 390 ms | 2558 ms | 13.9 MB | 1451.7 MB |
| One warm session reading 10 pages in a row | 1231 ms | 8751 ms | 33.8 MB | 2578.1 MB |
| 10 parallel sessions, one page each | 365 ms | 6685 ms | 87.2 MB | 14512.3 MB |

**Method.** Ten public pages ([bench/pages.txt](bench/pages.txt)), 3 runs of every measurement, median reported. Chrome is Google Chrome 157 in `--headless=new` mode with a fresh throwaway profile under `/tmp`, driven over the DevTools protocol.

- *Cold start to page text*: `sangre text URL` from process start to exit, against launching Chrome, navigating, waiting for `DOMContentLoaded` and reading `document.body.innerText`.
- *Cold start to rendered page*: `sangre layout URL` (fetch HTML and stylesheets, parse, style, lay out and paint a 1200x820 frame), against launching Chrome, waiting for the `load` event and capturing a screenshot.
- *Warm session*: one running `sangre mcp` process, and one running Chrome, each visiting the ten pages in order.
- *Parallel sessions*: ten independent `sangre mcp` processes against ten independent Chrome processes, all started at once and kept alive until the last one finishes.

**Memory.** Sangre's single-process peak RSS comes from `wait4`. Chrome's is the sum of RSS over its whole process tree, sampled every 25 ms. Summed RSS counts shared pages more than once, so [bench/results.json](bench/results.json) also records PSS. Chrome's PSS is about 429.1 MB for one cold page and 2508.2 MB for ten parallel sessions.

**Hardware.** 8 vCPU Intel Xeon (KVM), 16 GB RAM, Debian GNU/Linux 13 (trixie), kernel 6.12.

**Read this fairly.** Sangre does much less work than Chrome. It runs no JavaScript, loads no images or web fonts, and supports only a subset of CSS. These numbers show what a text-first browser costs, not that Sangre is a faster replacement for Chrome. Timings include live network latency, which varied between runs.

Per-page numbers are in [bench/README.md](bench/README.md).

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
- CSS subset: selectors, specificity and cascade, `!important`, custom properties, `@media`, `@import`, colors, fonts, margins, padding, borders, widths, tables, floats and basic flexbox
- Form input and submission in the window and through the agent tools
- Headless CLI, an interactive agent session and a stdio MCP server
- Separate sessions per agent, with timeouts, a page size cap, a redirect cap and http/https only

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

Bookmarks and history are saved in `~/.local/share/sangre/profile.json`, or in `$SANGRE_HOME` if set.

The window is a native X11 client written in Blood. It talks to the X server over its Unix socket and draws into its own framebuffer, so it needs no GUI toolkit or GPU driver. It runs on X11 and on XWayland.

### Command line

```console
$ bin/sangre text https://example.com/
Example Domain
https://example.com/

This domain is for use in documentation examples without needing permission. This is not a service; avoid relying on it for testing and monitoring purposes.

$ bin/sangre layout https://en.wikipedia.org/wiki/Web_browser
{"url":"https://en.wikipedia.org/wiki/Web_browser","status":200,"nodes":7669,"items":2761,"height":8798,"fetch_ms":133,"layout_ms":83,"paint_ms":3}
```

Other commands: `sangre links URL`, `sangre forms URL`, `sangre search QUERY`, `sangre screenshot URL out.png`. Add `--reader` to `text` or `screenshot` for reader mode.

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

Tools: `open`, `read`, `links`, `click`, `forms`, `fill`, `submit`, `back`, `forward`, `search`, `list_sessions`, `close_session`. Every tool takes an optional `session` id, so each agent keeps its own history. Up to 16 sessions can be open at once.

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

The unit tests cover parsing, CSS, layout, painting, networking policy, sessions, the MCP protocol and the window's controls. Network tests use a stubbed HTTP client.

The MCP end-to-end test drives the real server with the official Python MCP SDK against public pages:

```sh
uv run --with mcp tools/mcp_e2e.py bin/sangre
```

## Known limitations

- No JavaScript. Sites that build their content with scripts will look empty or incomplete.
- Images are not decoded. Sangre shows their alt text instead.
- CSS support is a subset. Grid, absolute positioning, pseudo-elements, transforms and animations are missing or simplified, so complex layouts can be stacked or misaligned.
- No cookies, so logins do not persist.
- Only Latin characters and a few symbols are drawn. Other scripts show as placeholders.
- Dropdown menus cannot be changed in the window. There is no clipboard support.
- Pages load synchronously, so the window waits while a page is fetched.
- The desktop window needs X11 or XWayland on Linux. The CLI and MCP server do not.
- DuckDuckGo sometimes answers automated searches with a bot challenge.

## Roadmap

- **v2:** hand JavaScript-heavy sites off to Chrome, so those pages work while the rest stay in Sangre.
- Image decoding
- Cookies and per-session cookie jars
- Better grid and positioning support
- Wider font coverage
- Native windows on more platforms

## License

MIT. See [LICENSE](LICENSE). The embedded glyphs come from the DejaVu fonts; see [assets/DEJAVU-LICENSE](assets/DEJAVU-LICENSE).
