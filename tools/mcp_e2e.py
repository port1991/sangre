"""End-to-end check of Sangre's stdio MCP server against real public pages.

Run with: uv run --with mcp tools/mcp_e2e.py [path/to/sangre]
"""
import asyncio
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def field(obj, *names):
    for n in names:
        if hasattr(obj, n):
            return getattr(obj, n)
    raise AttributeError(names)


async def main():
    binary = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "bin/sangre")
    params = StdioServerParameters(command=binary, args=["mcp"])
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            init = await s.initialize()
            info = field(init, "server_info", "serverInfo")
            assert info.name == "sangre"
            print("initialized", field(init, "protocol_version", "protocolVersion"))
            tools = {t.name for t in (await s.list_tools()).tools}
            want = {"open", "read", "links", "click", "forms", "fill", "submit", "back", "forward", "search"}
            assert want <= tools, tools
            print("tools:", ", ".join(sorted(tools)))

            async def call(name, expect_ok=True, **args):
                res = await s.call_tool(name, args)
                err = field(res, "is_error", "isError")
                text = "".join(getattr(c, "text", "") for c in res.content)
                assert (not err) == expect_ok, f"{name}: {text}"
                first = text.strip().splitlines()[0] if text.strip() else ""
                print(f"{'ok ' if not err else 'err'} {name}: {first[:110]}")
                return text

            t = await call("open", session="a", url="https://example.com/")
            assert "status: 200" in t and "Example Domain" in t
            t = await call("read", session="a")
            assert "documentation examples" in t

            t = await call("open", session="b", url="https://docs.python.org/3/tutorial/introduction.html")
            assert "status: 200" in t
            t = await call("links", session="b", text="Control Flow")
            assert "controlflow.html" in t
            t = await call("click", session="b", text="More Control Flow Tools")
            assert "controlflow.html" in t
            t = await call("read", session="b", reader=True, max_chars=4000)
            assert "if" in t
            t = await call("back", session="b")
            assert "introduction.html" in t
            t = await call("forward", session="b")
            assert "controlflow.html" in t

            t = await call("read", session="a")
            assert "example.com" in t, "sessions leaked"

            await call("open", session="c", url="https://en.wikipedia.org/wiki/Web_browser")
            t = await call("forms", session="c")
            assert "search" in t
            await call("fill", session="c", form=0, field="search", value="Hypertext Transfer Protocol")
            t = await call("submit", session="c", form=0)
            assert "Hypertext+Transfer+Protocol" in t or "HTTP" in t
            t = await call("read", session="c", reader=True, max_chars=5000)
            assert "Hypertext Transfer Protocol" in t

            t = await call("search", session="d", query="python programming language")
            if t.startswith("no results"):
                print("note: DuckDuckGo returned no parseable results (bot challenge)")
            else:
                assert "->" in t

            await call("open", expect_ok=False, session="e", url="file:///etc/passwd")
            await call("open", expect_ok=False, session="e", url="http://127.0.0.1/")
            t = await call("list_sessions")
            assert "a" in t.split()
            await call("close_session", session="a")
            await call("read", expect_ok=False, session="a")
    print("MCP e2e passed")


asyncio.run(main())
