# Interactive JavaScript site harness

Drives real public interactive sites through Sangre's MCP agent bridge with `--js`.

## Usage

```sh
blood build sangre.main -o bin/sangre
python3 tools/interact/run.py bin/sangre --out /tmp/interact.json
```

Run a single site or compare against tree-walker mode:

```sh
python3 tools/interact/run.py bin/sangre --site w3schools-tabs
python3 tools/interact/run.py bin/sangre --mode tree
```

## Site list

`sites.json` defines 31 real public pages across menus, tabs, accordions, modals, forms/validation, search/filter/fetch, todos, counters, toggles, timers, and dynamic DOM updates. Each entry lists concrete agent actions (`click`, `fill`, `key`, `submit`) and post-JS DOM expectations (`expect_exists`, `expect_absent`, `expect_text`, `expect_read`).
