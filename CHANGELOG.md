# Changelog

## 0.2.0 - 2026-12-29

### Added

- PNG, JPEG, GIF (first frame), WebP and BMP images, sized from HTML attributes
  and CSS, loaded lazily near the viewport and capped at 16 MB of decoded
  pixels per page.
- Cookies with domain, path, Secure, HttpOnly, expiry and SameSite handling.
  Persistent cookies are saved per browser profile.
- `--profile NAME` lets agent commands keep cookies in a named profile.
- Flexbox grow, shrink, basis, reverse directions, wrapping, `justify-content`,
  `align-items`, `align-self`, `order` and gaps.
- Basic CSS Grid: `grid-template-columns`, `repeat()`, `minmax()`, `fr`,
  `grid-template-areas`, `grid-area`, `grid-column` and named lines.
- `position: relative`, `absolute` and `fixed`, with `z-index`.
- A TrueType rasterizer and bundled DejaVu subsets covering Latin, Greek,
  Cyrillic and common symbols.
- Web fonts in TTF, WOFF and WOFF2 formats.
- `sangre bench`, a stable JSON measurement command.
- `--no-media` to render without images and web fonts.
- A JavaScript engine plan and a DOM binding interface proposal.

### Changed

- Up to 24 stylesheets are loaded per page.
- `calc()`, `min()`, `max()` and `clamp()` accept nested expressions, and media
  queries accept `calc()`, `or` and `not`.
- `display: contents` and sticky positioning are handled more closely.

## 0.1.0 - 2026-12-29

- First release: HTML parser, CSS subset, layout, software renderer, X11
  window, CLI and MCP server.
