# sangre bench

`sangre bench` measures how long Sangre takes to load a list of pages and how
much memory it uses, and prints one JSON document to stdout. It is meant for
automated scoreboards.

## Usage

```sh
sangre bench URLS [--runs N] [--parallel N] [--mode text|render]
```

`URLS` is a text file with one URL per line. Blank lines and lines starting
with `#` are skipped. URLs are used as written, so include the scheme.

| Flag | Default | Meaning |
|---|---|---|
| `--runs N` | 1 | Measurements per URL, 1 to 100 |
| `--parallel N` | 1 | Measurements running at the same time, 1 to 64 |
| `--mode MODE` | `render` | `text` or `render` |
| `--width N` | 1200 | Viewport width in `render` mode |
| `--height N` | 820 | Viewport height in `render` mode |
| `--timeout MS` | 15000 | Per-request timeout |
| `--max-bytes N` | 4194304 | Maximum response size |
| `--max-redirects N` | 8 | Redirect limit |
| `--allow-private` | off | Allow local and private hosts |
| `--no-media` | off | Skip images and web fonts in `render` mode |
| `--js` | off | Run page scripts; their time counts toward `time_to_text_ms` |

Each measurement runs in a fresh worker process with an empty cookie jar, so
every sample is a cold load. Runs are interleaved: every URL is measured once,
then every URL again, and so on.

- `text` fetches the HTML, parses it and extracts the readable text.
- `render` also fetches stylesheets, web fonts and the images in the first
  viewport, then lays out and paints one frame.

Exit codes: 0 when a report was printed, even if some pages failed; 1 when the
URL file cannot be read or workers cannot start; 2 for bad arguments or an
empty URL list.

## Output (schema 1)

```json
{
  "schema": 1,
  "browser": "sangre",
  "version": "0.3.0",
  "started_at": 1798588518,
  "duration_ms": 182,
  "hardware": {
    "os": "linux",
    "arch": "x86_64",
    "kernel": "6.12.115+",
    "cpu": "Intel(R) Xeon(R) Processor",
    "cpus": 8,
    "memory_kb": 16386408
  },
  "options": {
    "runs": 2, "parallel": 2, "mode": "render",
    "width": 1200, "height": 820,
    "timeout_ms": 15000, "max_bytes": 4194304, "media": true
  },
  "results": [
    {
      "url": "https://example.com/",
      "ok_runs": 2,
      "time_to_text_ms": 84,
      "time_to_render_ms": 120,
      "wall_ms": 125,
      "peak_rss_kb": 13000,
      "bytes_fetched": 401,
      "errors": [],
      "samples": [
        {
          "ok": true,
          "status": 200,
          "final_url": "https://example.com/",
          "time_to_text_ms": 84,
          "time_to_render_ms": 120,
          "wall_ms": 125,
          "peak_rss_kb": 13000,
          "bytes_fetched": 401,
          "text_chars": 156,
          "images": 0,
          "image_bytes": 0,
          "web_fonts": 0,
          "error": ""
        }
      ]
    }
  ]
}
```

### Top level

| Field | Meaning |
|---|---|
| `schema` | Version of this output format |
| `browser` | Always `sangre` |
| `version` | Sangre version |
| `started_at` | Unix time in seconds |
| `duration_ms` | Total time of the whole benchmark |
| `hardware` | Machine description. Unknown values are `""` or `0` |
| `options` | The options that were used |
| `results` | One entry per URL, in file order |

### Per URL

| Field | Meaning |
|---|---|
| `url` | The URL from the file |
| `ok_runs` | Number of successful samples |
| `time_to_text_ms` | Median over successful samples, or `null` |
| `time_to_render_ms` | Median over successful samples, or `null` in `text` mode |
| `wall_ms` | Median worker process lifetime over successful samples, or `null` |
| `peak_rss_kb` | Highest peak RSS over all samples |
| `bytes_fetched` | Median over successful samples, or 0 |
| `errors` | One message per failed sample |
| `samples` | Every sample, in run order |

The median is the upper middle value of the sorted samples.

### Per sample

| Field | Meaning |
|---|---|
| `ok` | True when the page loaded with a status below 400 |
| `status` | HTTP status, or 0 if no response arrived |
| `final_url` | URL after redirects |
| `time_to_text_ms` | Time from the start of the measurement until the text was extracted. In `render` mode this includes loading the bundled fonts and fetching stylesheets |
| `time_to_render_ms` | Time from the same start until the frame was painted, or `null` |
| `wall_ms` | Lifetime of the worker process, including process start |
| `peak_rss_kb` | Peak resident memory of the worker process (`VmHWM` on Linux), or 0 where unavailable |
| `bytes_fetched` | Response body bytes received for the page and its subresources, before decompression |
| `text_chars` | Length in bytes of the extracted text |
| `images` | Images decoded |
| `image_bytes` | Memory held by decoded images |
| `web_fonts` | Web fonts loaded |
| `error` | Empty on success |

## Stability

- The command name, the flags above and their meanings stay the same in later
  releases.
- Fields in schema 1 are not removed, renamed or given a new meaning.
- New optional flags and new output fields may be added without changing
  `schema`. Readers should ignore fields they do not know.
- A breaking change to the output raises `schema`.

## Testing

```sh
blood test -k bench
python3 tools/bench_smoke.py bin/sangre
```
