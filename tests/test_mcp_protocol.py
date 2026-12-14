"""End-to-end tests over the real MCP protocol (Streamable HTTP).

By default these start `server.py` on a free local port.
Set MCP_URL to test a deployed server instead, e.g.
    MCP_URL=https://testmcp.parjupiter.cloud/mcp pytest tests/test_mcp_protocol.py
"""

import asyncio
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest
from mcp import ClientSession
try:  # mcp >= 1.2x
    from mcp.client.streamable_http import streamable_http_client
except ImportError:  # older mcp
    from mcp.client.streamable_http import streamablehttp_client as streamable_http_client

ROOT = Path(__file__).resolve().parent.parent


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def mcp_url():
    if os.environ.get("MCP_URL"):
        yield os.environ["MCP_URL"]
        return

    port = _free_port()
    env = {**os.environ, "HOST": "127.0.0.1", "PORT": str(port)}
    proc = subprocess.Popen(
        [sys.executable, str(ROOT / "server.py")],
        env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    try:
        deadline = time.time() + 20
        while time.time() < deadline:
            if proc.poll() is not None:
                pytest.fail(f"server.py exited early:\n{proc.stderr.read().decode()}")
            try:
                socket.create_connection(("127.0.0.1", port), timeout=0.5).close()
                break
            except OSError:
                time.sleep(0.2)
        else:
            pytest.fail("server.py did not start listening within 20 s")
        yield f"http://127.0.0.1:{port}/mcp"
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()


def _run(url, fn):
    """Open an MCP session against `url` and run `fn(session)` in it."""
    async def main():
        async with streamable_http_client(url) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                return await fn(session)
    return asyncio.run(main())


def _call(url, tool, args=None):
    async def fn(session):
        return await session.call_tool(tool, args or {})
    return _run(url, fn)


def _payload(result) -> dict:
    assert not result.isError, result.content
    return json.loads(result.content[0].text)


def test_lists_exactly_the_two_tools(mcp_url):
    async def fn(session):
        return await session.list_tools()
    tools = {t.name: t for t in _run(mcp_url, fn).tools}
    assert set(tools) == {"get_current_datetime", "get_weather_report"}
    # The season parameter advertises its four allowed values to clients.
    season_schema = json.dumps(tools["get_weather_report"].inputSchema["properties"]["season"])
    for season in ("winter", "spring", "summer", "autumn"):
        assert f'"{season}"' in season_schema


def test_datetime_over_mcp(mcp_url):
    data = _payload(_call(mcp_url, "get_current_datetime"))
    assert data["timezone"] == "America/Montreal"
    assert data["utc_offset"] in ("-0500", "-0400")

    data = _payload(_call(mcp_url, "get_current_datetime", {"timezone": "UTC"}))
    assert data["utc_offset"] == "+0000"


def test_bad_timezone_is_a_tool_error(mcp_url):
    result = _call(mcp_url, "get_current_datetime", {"timezone": "Nope/Bad"})
    assert result.isError
    assert "Unknown timezone" in result.content[0].text


@pytest.mark.parametrize("season", ["winter", "spring", "summer", "autumn"])
def test_weather_over_mcp(mcp_url, season):
    data = _payload(_call(mcp_url, "get_weather_report", {"season": season}))
    assert data["season"] == season
    assert data["location"] == "Montreal, QC, Canada"


def test_weather_default_season_over_mcp(mcp_url):
    data = _payload(_call(mcp_url, "get_weather_report"))
    assert data["season"] in {"winter", "spring", "summer", "autumn"}


def test_invalid_season_is_rejected(mcp_url):
    result = _call(mcp_url, "get_weather_report", {"season": "monsoon"})
    assert result.isError
