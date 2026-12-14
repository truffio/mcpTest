# Instructions for AI agents

This repo is a toy MCP server (`server.py`) with two tools: `get_current_datetime` and
`get_weather_report`. See `README.md` for what they do.

## Run the tests

Requires Python 3.10+. Run from the repo root. Commands work in bash (Linux, macOS, Git Bash).

```bash
python -m venv .venv
. .venv/bin/activate            # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python -m pytest -v
```

**Pass criterion:** the last line reports `passed` with `0 failed` and exit code 0.
No network access is needed beyond `pip install`; the protocol tests start their own
server on a free local port and stop it afterwards.

### Test suites

| File | What it proves | Network |
|---|---|---|
| `tests/test_tools.py` | Tool logic: correct time in any timezone, bad timezone rejected, four distinct canned Montreal reports, season chosen from the month. | none |
| `tests/test_mcp_protocol.py` | The same behaviour through a real MCP client over Streamable HTTP: tool listing, tool calls, tool errors, input validation. | localhost |

### Test the deployed server

Point the protocol tests at a live endpoint with `MCP_URL`:

```bash
MCP_URL=https://testmcp.parjupiter.cloud/mcp python -m pytest -v tests/test_mcp_protocol.py
```

(PowerShell: `$env:MCP_URL="https://testmcp.parjupiter.cloud/mcp"; python -m pytest -v tests/test_mcp_protocol.py`)

## If a test fails

- `ModuleNotFoundError: mcp` → dependencies not installed in the active interpreter; rerun `pip install -r requirements-dev.txt`.
- `server.py exited early` → the server could not start; the failure message includes its stderr.
- Connection errors with `MCP_URL` set → the deployed server is down or unreachable; run without `MCP_URL` to check the code itself.
- Do not change tests to make them pass; report which test failed and its assertion message.
