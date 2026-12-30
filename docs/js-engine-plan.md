# JavaScript engine plan

This is a plan. Sangre 0.2 runs no JavaScript.

The engine is being built in its own repo,
[port1991/sangre-js](https://github.com/port1991/sangre-js). Its internal design
is in [docs/DESIGN.md](https://github.com/port1991/sangre-js/blob/main/docs/DESIGN.md)
there. The boundary between the two projects is defined in
[dom-binding-interface.md](dom-binding-interface.md).

## Goals

- Run the small scripts that make ordinary pages usable: menus, tabs, form
  validation, simple content updates.
- Keep Sangre light. Pages without scripts pay nothing, and every script runs
  under a memory and step budget.
- Stay safe. Scripts only reach the page through the binding interface.

## Engine

The engine is written from scratch in Blood.

- **Lexer.** Tokens for identifiers, numbers, strings, template literals,
  regular expressions, punctuation and comments, with automatic semicolon
  insertion.
- **Parser.** A recursive descent parser that builds an AST stored in an arena.
- **Execution.** A tree-walking interpreter first. A bytecode compiler and
  interpreter can replace it later if measurements show it is needed.
- **Values.** Numbers, strings, booleans, null, undefined and objects. Objects
  live in arenas and are referred to by integer handles.
- **Garbage collection.** Mark and sweep over the arenas. The first stage may
  keep everything until the page is closed, under a hard memory cap.

### Language subset

| Stage | Features |
|---|---|
| 1 | `var`, `let`, `const`, functions, closures, arrow functions, objects, arrays, `if`, loops, `switch`, `try`/`catch`/`throw`, operators, template literals |
| 2 | Classes, destructuring, spread, `Map`, `Set`, promises, `async`/`await`, regular expressions |
| 3 | Modules, generators, symbols, iterators |

The standard library starts with `Object`, `Array`, `String`, `Number`,
`Math`, `JSON`, `Date`, `Error` and `console`.

## DOM binding

The full API is in [dom-binding-interface.md](dom-binding-interface.md). In short:

- Sangre owns every DOM node. The engine holds `NodeId` handles with a
  generation counter and keeps one wrapper per node.
- Sangre implements a `Host` trait for tree queries, mutation, attributes,
  style reads, layout metrics, timers and fetch.
- The engine exposes one realm per page with `eval`, `run_microtasks`,
  `run_task`, `dispatch_event`, memory limits and a collection hook.

### Browser APIs

| Stage | APIs |
|---|---|
| 1 | `window`, `document`, `getElementById`, `querySelector`, `querySelectorAll`, `createElement`, `appendChild`, `remove`, `textContent`, `innerHTML`, attributes, `classList`, `style`, `addEventListener`, `setTimeout`, `setInterval`, `console` |
| 2 | `fetch`, `localStorage`, `sessionStorage`, `location`, `document.cookie`, `getComputedStyle`, `getBoundingClientRect`, `offsetWidth`, `requestAnimationFrame` |
| 3 | `MutationObserver`, `IntersectionObserver`, `history`, `URL`, `URLSearchParams`, `FormData` |

### Event loop

Sangre drives the loop. It dispatches input events, queues due timers and
finished requests, runs one task at a time, and drains microtasks after each
task. Headless and MCP runs stop when the queue is idle or a time budget ends.

### Layout invalidation

Mutations mark nodes dirty. Style and layout run once per frame. Reading a
layout property such as `offsetWidth` forces a synchronous layout pass.

## Milestones

1. **Engine core.** Lexer, parser and interpreter pass a chosen test262 subset.
2. **Binding.** Sangre adds `sangre.dom` and implements `Host`. Inline scripts
   can change text and attributes.
3. **Events and timers.** Clicks, keys and timers work in the window.
4. **External scripts and budgets.** `<script src>`, `defer`, memory and step
   limits, and a switch to turn JavaScript off.
5. **Network.** Promises and `fetch` under Sangre's network policy.
6. **Agent support.** MCP sessions can opt in to running scripts with a budget.

## v2: hand-off to Chrome over CDP

Some sites need far more JavaScript than a small engine will support. In v2,
Sangre can hand those pages to Chrome through the Chrome DevTools Protocol.

- **When.** The user asks for it, a per-site setting says so, or Sangre sees
  that a page is mostly an empty app shell or that its scripts failed.
- **How.** Sangre starts a headless Chrome with its own profile and connects
  over `--remote-debugging-pipe`. `Page.navigate` loads the URL.
- **Display.** `Page.startScreencast` streams frames that Sangre draws in the
  tab. Input is forwarded with `Input.dispatchMouseEvent` and
  `Input.dispatchKeyEvent`.
- **Agents.** MCP tools read text and links with `Runtime.evaluate` and act
  through the same input events.
- **Isolation.** Chrome gets a separate profile. Sangre's cookies are not
  copied into it unless the user turns that on.
- **Cost.** Chrome only runs while a handed-off tab is open and is stopped when
  the last one closes.
