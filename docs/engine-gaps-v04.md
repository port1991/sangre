# sangre-js Engine Gaps (v0.4.0 Real-Site Evaluation)

This report lists the remaining engine-side DOM, Web API, and syntax gaps observed while running Sangre v0.4.0 (`--js`, pinned to `sangre-js` `cbd60a65`) against the 31 real public interactive sites in [`tools/interact/sites.json`](../tools/interact/sites.json) and real-world benchmark pages.

- **Interactive suite:** **27 / 31 sites passing** (up from 14 / 31 baseline at `17b07b71`, 16 / 31 after browser-side fixes, and 27 / 31 after `sangre-js` `cbd60a65`).
- **Remaining failures:** **4 / 31 sites** (`rust-book-nav`, `mdn-can-store`, `todomvc-es5`, `herokuapp-add-remove`).

Gaps are ranked by real-site impact, with minimal repros for each.

---

## 1. Optional Chaining Syntax (`?.`)
- **Blocks 1 interactive site + 4 scripts on Effective Go:** `rust-book-nav` (`Uncaught SyntaxError: optional chaining is not supported yet at 65:43`), plus `site.js`, `searchBox.js`, `godocs.js`, and `copypaste.js` on `https://go.dev/doc/effective_go`.
- **Minimal repro:**
```js
const obj = { a: { b: 42 } };
console.log(obj?.a?.b, obj?.missing?.b); // expected: 42 undefined
```

## 2. `XMLHttpRequest` and `DOMParser`
- **Blocks 2 interactive sites:** `todomvc-es5` (`Uncaught ReferenceError: XMLHttpRequest is not defined`, `Uncaught ReferenceError: DOMParser is not defined`), and contributes to jQuery 1.x initialization failures on `herokuapp-add-remove`.
- **Host note:** `XMLHttpRequest` reuses the existing `Host.fetch` / `Host.abort` / `FetchDone` interface (with `Request.headers`, `Request.credentials`, and `Set-Cookie` support already wired in Sangre v0.4.0) and requires no new Host methods.
- **Minimal repro:**
```js
const xhr = new XMLHttpRequest();
xhr.open("GET", "/data.json");
xhr.onload = () => console.log(xhr.status, xhr.responseText);
xhr.send();

const doc = new DOMParser().parseFromString("<p>hi</p>", "text/html");
console.log(doc.body.textContent); // expected: "hi"
```

## 3. `Response.prototype.blob()` and `URL.createObjectURL()`
- **Blocks 1 interactive site:** `mdn-can-store` (`fetch("products.json")` and `response.json()` both succeed; the page then fetches each product image with `response.blob()` and `URL.createObjectURL(blob)`, failing with `Fetch problem: undefined is not a function`).
- **Minimal repro:**
```js
fetch("/image.png")
  .then(r => r.blob())
  .then(b => console.log(typeof URL.createObjectURL(b)));
```

## 4. Legacy jQuery 1.x DOM / Feature-Detection Compatibility
- **Blocks 1 interactive site:** `herokuapp-add-remove` (loads jQuery 1.x + Foundation before inline page scripts; fails during jQuery init with `TypeError: undefined is not a function` / `ReferenceError: jQuery is not defined`).
- **Minimal repro:**
```js
const frag = document.createDocumentFragment();
console.log(typeof document.documentElement.compareDocumentPosition, !!frag);
```

## 5. ES Modules (`<script type="module">`, `import` / `export`)
- **Affects major real sites (not blocking v0.4.0):** Sites such as `https://github.com/` and `https://lobste.rs/` ship exclusively `<script type="module">` scripts, which Sangre currently skips because ES module loading/linking is not yet supported.
- **Minimal repro:**
```html
<script type="module">
  import { greet } from "./greet.js";
  document.body.textContent = greet("world");
</script>
```

## 6. `Element.prototype.focus()`, `blur()`, and `scrollIntoView()`
- **Non-fatal errors on 2 passing sites:** `mdn-shopping-list` and `mdn-number-guess` (and used by ARIA focus-management widgets).
- **Minimal repro:**
```html
<input id="q">
<script>document.getElementById("q").focus();</script>
```

## 7. `fetch()` `credentials` Option Wiring (Engine Side)
- **Note:** Sangre's `Host.fetch` honors `Request.credentials` (`.Omit`, `.SameOrigin`, `.Include`) and applies `Set-Cookie` to the cookie jar, but `sangre-js` `cbd60a65` does not yet forward the JS `fetch(url, { credentials: "omit" })` option into `Request.credentials`.

---

## Reproducing

Run the full 31-site interactive suite against a local Sangre build:

```sh
python3 tools/interact/run.py bin/sangre
```
