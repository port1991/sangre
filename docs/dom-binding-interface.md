# Sangre DOM binding interface

Status: agreed with sangre-js and implemented in Sangre behind the `--js` flag,
which is off by default. Sangre pins sangre-js at commit `17b07b71`.

This file defines the boundary between the Sangre browser and its JavaScript
engine, [port1991/sangre-js](https://github.com/port1991/sangre-js). The engine's
own design is in
[docs/DESIGN.md](https://github.com/port1991/sangre-js/blob/main/docs/DESIGN.md)
of that repo. The differences from the earlier draft in that file are listed at the end.

## Ground rules

1. **Sangre owns the DOM.** Every node lives in Sangre. The engine sees only
   `NodeId` handles and plain copied data. No Blood reference into either
   side's storage crosses the boundary.
2. **The engine is a library.** Sangre depends on sangre-js. sangre-js does not
   depend on Sangre. The shared types and the `Host` trait live in sangre-js;
   Sangre implements `Host`. Engine tests use a fake `Host`.
3. **One realm per page.** Sangre creates a realm when a page is loaded and
   drops it on navigation or tab close.
4. **Host calls are synchronous and never re-enter JavaScript.** Tree queries,
   mutation, attributes and style reads finish before they return. A host call
   must not call back into the engine. The only way JavaScript runs is through
   an engine entry point that Sangre calls from its own loop.
5. **Slow work is asynchronous.** Fetch and timers return an id immediately.
   Sangre later queues a task into the engine's event loop and runs it with
   `run_task`.

### Why a trait passed per call

Blood has no trait objects. Instead of a `service`, the engine entry points
are generic over `H: Host` and take `mut host: H` on each call. The realm does
not store the host, so Sangre keeps full ownership of the page between calls,
and a host call cannot reach the realm that is currently running.

## Handles

```blood
namespace sangre_js.binding

/// Opaque, stable handle to a Sangre node.
@derive(Copy, Eq, Hash)
pub struct NodeId {
    pub index: u32
    pub generation: u32
}

/// Opaque handle to a JavaScript function held by the engine.
@derive(Copy, Eq, Hash)
pub struct CallbackId {
    pub index: u32
    pub generation: u32
}

@derive(Copy, Eq, Hash)
pub struct TimerId { pub v: u64 }

@derive(Copy, Eq, Hash)
pub struct RequestId { pub v: u64 }
```

- Sangre keeps a generation counter for each node slot. When a node is
  destroyed the counter is bumped, so an old `NodeId` for that slot no longer
  matches.
- Every `Host` operation that takes a `NodeId` checks it first and fails with
  `HostError.Stale` if it is stale. The engine turns that into a JavaScript
  exception. A stale handle never reads another node.
- The engine keeps at most one wrapper object per `NodeId` in each realm, in a
  map from `NodeId` to wrapper. Two lookups of the same node return the same
  object, so `a === b` holds.

## Errors

```blood
pub enum HostError {
    Stale { node: NodeId }
    NotFound { what: str }
    Hierarchy { why: str }
    InvalidSelector { selector: str }
    InvalidName { name: str }
    Refused { why: str }
    Limit { what: str }
}
```

The engine maps these to JavaScript `Error` objects named after DOMExceptions:

| HostError | Error name |
| --- | --- |
| `Stale` | `InvalidStateError` |
| `NotFound` | `NotFoundError` |
| `Hierarchy` | `HierarchyRequestError` |
| `InvalidSelector` | `SyntaxError` |
| `InvalidName` | `InvalidCharacterError` |
| `Refused` | `NotAllowedError` |
| `Limit` | `QuotaExceededError` |

## What Sangre exposes to the engine: `Host`

### Tree queries

```blood
@derive(Copy, Eq)
pub enum NodeKind { Document, Element, Text, Comment, Fragment }

pub trait Host {
    fn document(h: Self) -> NodeId
    fn is_alive(h: Self, n: NodeId) -> bool
    fn is_connected(h: Self, n: NodeId) -> bool fails { HostError }
    fn kind(h: Self, n: NodeId) -> NodeKind fails { HostError }
    fn tag_name(h: Self, n: NodeId) -> str fails { HostError }
    fn parent(h: Self, n: NodeId) -> Option<NodeId> fails { HostError }
    fn children(h: Self, n: NodeId) -> Vec<NodeId> fails { HostError }
    fn next_sibling(h: Self, n: NodeId) -> Option<NodeId> fails { HostError }
    fn prev_sibling(h: Self, n: NodeId) -> Option<NodeId> fails { HostError }
    fn text_content(h: Self, n: NodeId) -> str fails { HostError }
    fn by_id(h: Self, id: str) -> Option<NodeId>
    fn query(h: Self, root: NodeId, selector: str, first_only: bool) -> Vec<NodeId> fails { HostError }
    fn matches(h: Self, n: NodeId, selector: str) -> bool fails { HostError }
    fn serialize(h: Self, n: NodeId, outer: bool) -> str fails { HostError }
```

`query` and `matches` use Sangre's CSS selector engine.

### Mutation

```blood
    fn create_element(mut h: Self, tag: str) -> NodeId fails { HostError }
    fn create_text(mut h: Self, text: str) -> NodeId fails { HostError }
    fn create_fragment(mut h: Self) -> NodeId fails { HostError }
    fn clone_node(mut h: Self, n: NodeId, deep: bool) -> NodeId fails { HostError }
    /// Inserts child before `before`, or at the end when `before` is None.
    /// Moves child if it already has a parent.
    fn insert(mut h: Self, parent: NodeId, child: NodeId, before: Option<NodeId>) fails { HostError }
    /// Detaches child. The node stays alive until Sangre destroys it.
    fn remove(mut h: Self, parent: NodeId, child: NodeId) fails { HostError }
    fn set_text_content(mut h: Self, n: NodeId, text: str) fails { HostError }
    fn set_inner_html(mut h: Self, n: NodeId, html: str) fails { HostError }
```

Removing a node only detaches it. Detached subtrees stay valid so script can
put them back. `set_inner_html` reuses Sangre's HTML parser and does not run
`<script>` elements it creates.

### Attributes and form state

```blood
    fn attr(h: Self, n: NodeId, name: str) -> Option<str> fails { HostError }
    fn attrs(h: Self, n: NodeId) -> Vec<(str, str)> fails { HostError }
    fn set_attr(mut h: Self, n: NodeId, name: str, value: str) fails { HostError }
    fn remove_attr(mut h: Self, n: NodeId, name: str) fails { HostError }
    fn form_value(h: Self, n: NodeId) -> str fails { HostError }
    fn set_form_value(mut h: Self, n: NodeId, value: str) fails { HostError }
    fn checked(h: Self, n: NodeId) -> bool fails { HostError }
    fn set_checked(mut h: Self, n: NodeId, on: bool) fails { HostError }
```

### Style and layout

```blood
@derive(Copy)
pub struct Rect { pub x: f64, pub y: f64, pub w: f64, pub h: f64 }

@derive(Copy)
pub struct Metrics {
    pub rect: Rect
    pub offset_width: f64
    pub offset_height: f64
    pub offset_left: f64
    pub offset_top: f64
    pub client_width: f64
    pub client_height: f64
    pub scroll_width: f64
    pub scroll_height: f64
}

@derive(Copy, Eq)
pub enum Dirty { None, Paint, Layout, Style }

    fn inline_style(h: Self, n: NodeId, prop: str) -> str fails { HostError }
    fn set_inline_style(mut h: Self, n: NodeId, prop: str, value: str) fails { HostError }
    /// Flushes pending style work, then reads the computed value.
    fn computed_style(mut h: Self, n: NodeId, prop: str) -> str fails { HostError }
    /// Forces a synchronous style and layout pass if anything is dirty.
    fn metrics(mut h: Self, n: NodeId) -> Metrics fails { HostError }
    fn mark_dirty(mut h: Self, n: NodeId, level: Dirty) fails { HostError }
    fn viewport(h: Self) -> Rect
    fn scroll_to(mut h: Self, x: f64, y: f64)
```

Every mutation marks the affected node dirty inside Sangre. Style and layout
are computed lazily: at the next frame, or immediately when script reads
`offsetWidth`, `getBoundingClientRect`, `getComputedStyle` or a similar
property. Those reads go through `metrics` or `computed_style`, which run the
pass synchronously and return. Dirty state lives in Sangre, so the engine does
not need to report it back.

### Notes for Sangre 0.3

The signatures above are unchanged. Sangre 0.3 adds rendering features that
these calls observe:

- Inline SVG elements are ordinary `NodeKind.Element` nodes. Sangre's HTML
  parser stores tag and attribute names in lowercase, so `viewBox` is stored
  as `viewbox` and `linearGradient` as `lineargradient`. The binding reports
  the lowercase names for now.
- `computed_style` reports most of the properties added in 0.3: `background-image`,
  `background-size`, `background-position`, `background-repeat`,
  `grid-template-rows`, `grid-row`, `grid-auto-rows`, `transform`,
  `aspect-ratio`, `border-radius`, `fill` and `stroke`. Background images are
  reported with absolute URLs. `grid-template-rows` and `grid-auto-rows`
  currently fall back to the inline style.
- `metrics` for sticky and transformed elements includes their current offset.
- `computed_style` can also report `border-spacing`, `border-collapse`,
  `table-layout`, `word-spacing`, `vertical-align`, `direction` and
  `object-fit`. Each border side has its own width and color.
  `vertical-align` currently falls back to the inline style.
- `::before` and `::after` content is generated during styling and is not part
  of the DOM tree.

### Events

```blood
@derive(Copy)
pub struct ListenerOpts {
    pub capture: bool = false
    pub once: bool = false
    pub passive: bool = false
}

    /// Tells Sangre which event types have listeners, so it only dispatches
    /// events someone listens for and knows which nodes have listeners.
    fn listener_added(mut h: Self, n: NodeId, kind: str, opts: ListenerOpts) fails { HostError }
    fn listener_removed(mut h: Self, n: NodeId, kind: str, opts: ListenerOpts) fails { HostError }
```

Listener functions stay inside the engine. Sangre only records counts per
node and event type. Listeners added to `window` are stored on the document
node, so `window` and `document` share one listener list.

Inline `on*` handler attributes, such as `onclick`, are compiled lazily by the
engine when an event of that type is dispatched. The engine reads the
attribute with `Host.attr`. When deciding whether to dispatch an event, Sangre
counts a node that has an `on<type>` attribute as having a listener for that
event type, even if `listener_added` was never called for it. Sangre starts dispatch with `Realm.dispatch_event`.
`EventTarget.dispatchEvent` called from script is handled entirely inside the
engine, using `Host.parent` to walk the path.

### Timers and network

```blood
pub struct Request {
    pub url: str
    pub method: str = "GET"
    pub headers: Vec<(str, str)> = []
    pub body: Vec<u8> = []
    pub credentials: Credentials = .SameOrigin
}

@derive(Copy, Eq)
pub enum Credentials { Omit, SameOrigin, Include }

pub struct Response {
    pub url: str
    pub status: u16
    pub headers: Vec<(str, str)> = []
    pub body: Vec<u8> = []
    pub redirected: bool = false
}

pub enum FetchResult {
    Done { response: Response }
    Failed { why: str }
}

    fn set_timer(mut h: Self, cb: CallbackId, delay_ms: u64, repeat: bool) -> TimerId fails { HostError }
    fn clear_timer(mut h: Self, t: TimerId)
    fn request_frame(mut h: Self, cb: CallbackId) -> TimerId fails { HostError }
    fn fetch(mut h: Self, move req: Request) -> RequestId fails { HostError }
    fn abort(mut h: Self, r: RequestId)
    fn now_ms(h: Self) -> f64
```

`set_timer`, `request_frame` and `fetch` only record the work and return.
When a timer is due or a request finishes, Sangre queues a `Task` on the realm.

Sangre forwards safe custom `Request.headers` (stripping forbidden headers such
as `Host`, `Cookie`, `Origin`, `Referer`) and honors `Request.credentials`
(`.Omit` neither sends cookies nor stores `Set-Cookie`; `.SameOrigin` and
`.Include` send cookies from the page's jar and apply `Set-Cookie` response
headers to it). `XMLHttpRequest` uses this same `fetch` / `abort` /
`FetchDone` Host path and adds no new Host methods.

Sangre enforces network policy: http and https only, the session's
`Limits`, the private-address block, the page's cookie jar, same-origin and
CORS checks, and a cap on requests in flight. `Set-Cookie` headers are never
returned to script.

### Page services

```blood
    fn location(h: Self) -> str
    fn navigate(mut h: Self, url: str, replace: bool) fails { HostError }
    fn cookie(h: Self) -> str
    fn set_cookie(mut h: Self, value: str)
    fn storage_get(h: Self, session: bool, key: str) -> Option<str>
    fn storage_set(mut h: Self, session: bool, key: str, value: Option<str>) fails { HostError }
    fn storage_keys(h: Self, session: bool) -> Vec<str>
    fn push_history(mut h: Self, url: str, replace: bool) -> u64 fails { HostError }
    fn history_length(h: Self) -> u32
    fn history_go(mut h: Self, delta: i32)
    fn console(mut h: Self, level: Level, text: str)
}

@derive(Copy, Eq)
pub enum Level { Log, Info, Warn, Error, Debug }
```

`navigate` records the request; Sangre performs it after the current engine
call returns. `cookie` never exposes `HttpOnly` cookies.

`storage_keys(session)` returns the keys for the page's origin in stable
insertion order so the engine can implement `Storage.length` and
`Storage.key(i)` for pre-existing keys.

`push_history(url, replace)` receives an already-resolved URL, fails with
`HostError.Refused` if not same-origin, updates the address bar without
navigating, and returns the new or replaced entry id. `history_length()`
returns total visible session history length. `history_go(delta)` records an
async traversal; when back, forward, or `go` lands on an entry pushed by the
current document, Sangre calls `realm.history_traversed(mut host, entry: u64)`
to update `location` and fire `popstate`, while cross-document traversals
perform a normal navigation.

## What the engine exposes to Sangre: `Realm`

There is no `trait Engine`, because Blood 0.0.26 rejects generic methods in
traits. The engine API is a set of methods on `struct Realm`. Sangre creates a
realm with `Realm.create_realm(mut host, RealmConfig { url, limits })` and calls
it as `realm.eval(mut host, source, origin)`. In the signatures below, the
`sangre_js.binding.` prefix on shared types is left out.

```blood
@derive(Copy)
pub struct Limits {
    pub heap_bytes: u64 = 67108864
    pub steps_per_task: u64 = 50000000
    pub max_call_depth: u64 = 512
    pub max_queued_tasks: u64 = 10000
}

pub struct RealmConfig {
    pub url: str
    pub limits: Limits = Limits {}
}

/// A value copied out of the realm. It holds no heap handle.
pub enum Out {
    Undefined
    Null
    Bool { v: bool }
    Number { v: f64 }
    Str { v: str }
    Node { v: NodeId }
    Other { summary: str }
}

pub struct Exception {
    pub name: str
    pub message: str
    pub stack: str = ""
    pub line: u64 = 0
    pub column: u64 = 0
}

pub enum Completion {
    Value { v: Out }
    Thrown { e: Exception }
    /// The step or memory limit stopped execution.
    Aborted { why: str }
}

pub enum Task {
    Script { source: str, origin: str }
    Timer { id: TimerId, cb: CallbackId }
    Frame { id: TimerId, cb: CallbackId, time_ms: f64 }
    FetchDone { id: RequestId, result: FetchResult }
    Event { target: NodeId, event: Event }
}

pub struct Event {
    pub kind: str
    pub bubbles: bool = true
    pub cancelable: bool = true
    pub trusted: bool = true
    pub x: f64 = 0.0
    pub y: f64 = 0.0
    pub button: i64 = 0
    pub key: str = ""
    pub code: str = ""
    pub ctrl: bool = false
    pub shift: bool = false
    pub alt: bool = false
    pub meta: bool = false
    pub data: str = ""
}

pub struct Dispatched {
    pub default_prevented: bool = false
    pub errors: Vec<Exception> = []
    /// The step limit stopped a listener.
    pub aborted: bool = false
}

pub struct TaskRun {
    pub ran: bool
    pub errors: Vec<Exception> = []
    pub queued: u64 = 0
    /// The step limit stopped the task or a microtask it started.
    pub aborted: bool = false
}

@derive(Copy)
pub struct HeapStats {
    pub used_bytes: u64
    pub limit_bytes: u64
    pub objects: u64
    pub wrappers: u64
    pub collections: u64
}

// namespace sangre_js

/// One realm: one page's JavaScript state.
pub struct Realm { pub it: Interp = Interp.new() }

/// Creates a realm for one page and installs window, document and console.
pub fn Realm.create_realm<H: Host>(mut host: H, cfg: RealmConfig) -> Realm

/// Runs a classic script. Does not run microtasks.
pub fn Realm.eval<H: Host>(mut r: Realm, mut host: H, source: str, origin: str) -> Completion

/// Drains the microtask queue. Returns uncaught errors.
pub fn Realm.run_microtasks<H: Host>(mut r: Realm, mut host: H) -> Vec<Exception>

/// Adds a task to the realm's queue. Runs no JavaScript.
pub fn Realm.queue_task(mut r: Realm, t: Task) fails { HostError }

/// Runs at most one queued task, then drains microtasks.
pub fn Realm.run_task<H: Host>(mut r: Realm, mut host: H) -> TaskRun

/// Dispatches an event synchronously along the node's path.
pub fn Realm.dispatch_event<H: Host>(mut r: Realm, mut host: H, target: NodeId, event: Event) -> Dispatched

/// Sangre destroyed these nodes. The engine drops their wrappers and listeners.
/// Already-released nodes are ignored.
pub fn Realm.nodes_destroyed(mut r: Realm, nodes: [NodeId])

/// Sangre will not call this callback again.
pub fn Realm.release_callback(mut r: Realm, cb: CallbackId)

pub fn Realm.set_limits(mut r: Realm, limits: Limits)
pub fn Realm.heap_stats(r: Realm) -> HeapStats
/// Runs a full collection now. Returns reclaimed bytes and the detached nodes
/// whose wrappers were released by this call only.
pub fn Realm.collect<H: Host>(mut r: Realm, host: H) -> Collected

/// Returns and clears the nodes released by automatic and stress collections,
/// each once and in release order. Does not run a collection.
pub fn Realm.take_released(mut r: Realm) -> Vec<NodeId>

/// Selects the bytecode VM (.Vm, the default) or the tree-walker (.Tree).
pub fn Realm.set_exec_mode(mut r: Realm, mode: ExecMode)

/// Steps used by the most recent eval, run_task (including its microtasks),
/// dispatch_event or run_microtasks. An entry aborted by the step limit counts
/// more than steps_per_task. Returns 0 before any entry and after an empty run_task.
pub fn Realm.steps_used(r: Realm) -> u64

/// Console output collected by the realm.
pub fn Realm.output(r: Realm) -> Vec<str>

/// Whether the last engine entry was stopped by the step limit.
pub fn Realm.aborted(r: Realm) -> bool

/// The nodes the realm holds wrappers for.
pub fn Realm.wrapper_nodes(r: Realm) -> Vec<NodeId>

pub struct Collected {
    pub freed_bytes: u64
    /// Detached nodes whose wrappers were collected, one entry per node.
    pub released: Vec<NodeId> = []
}
```

`Task.Script` runs a classic script as a task. Sangre uses it to queue
scripts that other scripts inserted and scripts whose `src` has finished
loading, so no host call re-enters the engine.

sangre-js will test `TaskRun`'s `queued` and `errors` fields with a fake
`Host`.

`Completion` returns an `Out` copy rather than a raw heap handle, so Sangre
never holds a value the collector could free. If Sangre later needs to keep a
live object, a `CallbackId`-style rooted handle can be added.

## Garbage collection and node lifetime

- The engine has its own tracing collector. Sangre's memory is managed by
  Blood ownership. The engine never frees Sangre memory, and Sangre never
  frees engine memory.
- The engine roots a wrapper while its node is connected to the document or
  has listeners. Pending timers, frames and fetches root their callbacks.
- A wrapper for a detached node without listeners can be collected. The
  engine reports collected wrappers one node at a time in
  `Collected.released`, and those nodes also disappear from
  `Realm.wrapper_nodes()`. `Collected.freed_bytes` is the engine memory
  reclaimed by that collection. Deciding when a whole detached subtree is free
  stays on Sangre's side. Sangre may destroy the subtree once no node in it is
  still referenced.
- Automatic garbage collection is on by default. It runs when the heap reaches
  max(4 MiB, 2 × live memory after the previous collection), clamped to
  `heap_bytes`. The engine can collect at safepoints during an entry and checks
  at the exits of `eval`, `run_task`, `dispatch_event` and `run_microtasks`.
  If a collection ran during an entry, the engine collects once more when that
  entry exits, even if the heap is below the threshold.
- Automatic and stress collections queue released nodes for
  `Realm.take_released()`. It returns and clears them, each node once and in
  release order, without running a collection. Explicit `Realm.collect()`
  returns only the nodes released by that call.
- Sangre calls `Realm.take_released()` after every engine entry and when a page
  settles. Sangre also calls `Realm.collect()` every time a page settles, both
  on load and after events, and after a live window tick that ran tasks.
  For nodes from either source, and for newly detached subtrees, Sangre checks
  the current `Realm.wrapper_nodes()` before destroying anything, because script
  may have wrapped a released node again. If the released node or any other
  node in its detached subtree still has a wrapper or is a pending script, the
  whole subtree stays. Otherwise Sangre destroys it and calls
  `nodes_destroyed`.
- When Sangre destroys nodes, it bumps their generations and calls
  `nodes_destroyed` between engine calls. The engine removes the wrappers and
  listeners. Any JavaScript object that still holds the old id fails with
  `Stale` on use.
- A detached node with listeners stays alive, even if JavaScript can no longer
  reach it.
- Going over `heap_bytes` aborts the running task. The automatic collection
  threshold is also clamped to `heap_bytes` so a heap near the limit is
  collected at the next safepoint.

## Event loop

Sangre owns the loop. One turn looks like this:

1. Sangre handles input. For a click it finds the node under the pointer and
   calls `dispatch_event`, then `run_microtasks`. If `default_prevented` is
   false, Sangre performs the default action.
2. Sangre queues due timers and finished fetches with `queue_task`.
3. Sangre calls `run_task`, which runs one task and then its microtasks.
4. If the page is dirty, Sangre restyles, lays out and paints.

Page load: Sangre creates the realm, calls `eval` and `run_microtasks` for
each classic script in document order, then dispatches `DOMContentLoaded` and
`load`.

Headless and MCP modes run the loop until the queue is empty and no request is
in flight, or until a fixed time budget runs out. Repeating timers do not keep
that loop alive.

## The Sangre implementation

- `sangre.dom` ([dom.blood](../dom.blood)) wraps `sangre.html.Doc` with
  generations, detached subtrees and dirty tracking. `sangre.js.Host`
  ([js_host.blood](../js_host.blood)) implements `Host`, and `sangre.js.Page`
  ([js.blood](../js.blood)) drives the realm.
- Inline classic scripts run with `eval` and `run_microtasks`. External scripts
  and scripts inserted later run as `Task.Script`. `defer` and `async` scripts
  run after the other scripts. Module scripts are skipped.
- Sangre runs scripts on the bytecode VM, which is the sangre-js default.
  For debugging, `--js-mode tree` calls `Realm.set_exec_mode(.Tree)`, and
  `--js-mode vm` selects the VM. Sangre never switches modes on its own.
- Each script, event, task and microtask run gets 10,000,000 steps. JavaScript
  cannot catch a step-limit stop. Sangre reads it from `Completion.Aborted`,
  `TaskRun.aborted`, `Dispatched.aborted` and, after `run_microtasks`,
  `Realm.aborted()`. After every `eval`, `run_task`, `dispatch_event` and `run_microtasks`,
  Sangre adds `Realm.steps_used()` to the page's total. Sangre stops running
  further scripts once the total reaches 60,000,000.
- The bytecode VM charges steps per basic block. The compiler adds up the
  tree-walker cost of each block and charges that total at the end of the
  block: before calls, `super()` calls and `new`, before returns, at loop heads
  and on loop back-edges. Each charge checks the step limit. Counts are
  deterministic for a given program and mode but can differ between the VM and
  the tree-walker. An aborted VM entry can report more than
  `steps_per_task + 1`, because the charge that crosses the limit adds the
  whole block cost. The tree-walker reports `steps_per_task + 1`.
- After each engine call, Sangre checks newly detached subtrees and the
  subtrees of nodes returned by `Realm.take_released()`. It uses
  `Realm.wrapper_nodes()` to keep subtrees that are still referenced, and calls
  `nodes_destroyed` for the ones it destroys.
- `console.log` reaches `Host.console` and is also kept by `Realm.output()`.
  Sangre adds script errors to the same log.
- `fetch` is limited to same-origin `GET` and `POST`.
- Headless mode runs pending work on a virtual clock for up to one second.

## Answers to the questions in sangre-js docs/DESIGN.md

1. **Where mutation helpers live.** In a new `sangre.dom` module that wraps
   `sangre.html.Doc` with generations, dirty tracking and detached subtrees.
2. **Service or plain calls.** A `Host` trait passed as `mut host: H` to each
   generic entry point, as described above.
3. **Headless and MCP.** Idle queue with no fetch in flight, or a time budget.
4. **innerHTML.** Reuses `sangre.html.parse` through `sangre.dom`.

## Differences from the draft in sangre-js docs/DESIGN.md

| sangre-js draft | This interface |
| --- | --- |
| `service sangre_js.Host` | `trait Host` passed per call |
| `u64` node ids | `NodeId { index, generation }` |
| `Realm.run_script` | `eval` |
| `Realm.call_callback`, `Realm.settle_fetch` | `queue_task` and `run_task` |
| `Realm.take_dirty()` | Dirty state kept by Sangre |
| `Page.hit(x, y)` | `Page.hit_view(x, y, scroll)` in Sangre 0.2 |
| `sangre.net.fetch` | `sangre.net.fetch_with` with the page's cookie jar |
