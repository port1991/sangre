# Changelog

## Unreleased

### Added

- `--js` runs page JavaScript with sangre-js. It is off by default.
- `sangre console URL`, and the `console` and `select` agent tools and
  selector clicks when `--js` is on.
- sangre-js at `17b07b71`. It runs scripts on a bytecode VM by default and adds
  `eval`, destructuring, default and rest parameters, and garbage collection of
  unreachable objects and detached DOM nodes.
- `--js-mode tree|vm`, a debug flag that selects the JavaScript execution mode.

### Changed

- The 60,000,000-step page budget counts the exact steps of every engine entry
  through `Realm.steps_used()`.
- Sangre frees detached nodes from `Realm.take_released()` after automatic
  collections, keeping any node or subtree that JavaScript still references.

## 0.3.0 - 2026-12-29

### Added

- CSS background images with `background-size`, `background-position` and
  `background-repeat`, and linear and radial gradients.
- An SVG rasterizer for inline `<svg>` and SVG images: paths, basic shapes,
  fill and stroke, `viewBox`, `preserveAspectRatio`, transforms, `<use>` and
  `<symbol>`.
- Sticky positioning that follows the scroll position inside the parent box.
- Explicit grid rows: `grid-template-rows`, `grid-row`, `grid-auto-rows`,
  `grid-auto-flow: column` and row spans.
- Meta refresh and `Refresh` header redirects, up to five hops.
- CSS nesting, `:nth-of-type`, `:nth-last-child`, `:checked`, `:disabled`,
  `:enabled`, `:empty` and `:any-link`.
- `oklch()`, `oklab()` and `color-mix()` colors.
- `translate` transforms, `aspect-ratio`, per-side borders and `border-radius`.
- `::before` and `::after` text, including `counter()`, `attr()` and CSS
  escapes, with `counter-reset`, `counter-increment` and `counter-set`.
- `@layer` cascade layers.
- `border-spacing`, `border-collapse`, `table-layout`, `word-spacing`,
  `vertical-align`, `direction`, `object-fit: contain` and line clamping.
- A second background layer, so a gradient can sit over an image.

### Changed

- `rem` follows the root font size, and custom properties are scoped to the
  elements that declare them.
- Floats without a width use their content width, and floats inside inline
  elements are honored.
- Inline blocks and inline flex containers with block children stay on the line.
- Nested `@import` rules load up to four levels deep, with up to 64 stylesheets
  per page.
- Flex items honor `min-width` and auto margins, and tables share width using
  minimum content sizes.
- The bundled sans-serif font is now a Liberation Sans subset with Arial-like
  metrics. Text uses fractional advances and the font's own baseline.
- Default link color, list indentation and table cell padding match common
  browser defaults.
- Stylesheets and images load in parallel, and images outside the horizontal
  viewport wait until they are needed.
- Margins collapse between a parent and its first child and through empty
  blocks.
- CSS tables, row groups and collapsed borders are laid out, and percentage
  widths on floats and form controls resolve against the container.
- Positioned elements inside a fixed or absolutely positioned stacking context
  paint above it.
- Images are scaled down when the image memory budget runs low instead of
  being dropped.
- `pre-wrap` and `break-spaces` wrap lines, and list markers sit outside the
  list item.
- Icon fonts reserve one glyph of space per icon.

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
