# mcpTest

A toy [MCP](https://modelcontextprotocol.io) server, served over Streamable HTTP at `/mcp`.

## Tools

- **`get_current_datetime(timezone="America/Montreal")`**: current date, time, weekday and UTC offset for any IANA timezone.
- **`get_weather_report(season=None)`**: a fictitious, pre-canned Montreal weather report for the ideal day of `winter`, `spring`, `summer` or `autumn`. Defaults to the current season in Montreal.

## Run locally

```sh
pip install -r requirements.txt
python server.py          # http://localhost:8000/mcp
```

`HOST` and `PORT` environment variables override the defaults (`0.0.0.0`, `8000`).

## Deploy with Docker

```sh
docker compose up -d --build
```

The compose file binds to `127.0.0.1:8000`; put a TLS reverse proxy (Caddy, nginx, Traefik) in front and point MCP clients at `https://your-domain/mcp`. The server has no authentication.

## Tests

```sh
pip install -r requirements-dev.txt
python -m pytest -v
```

Set `MCP_URL=https://testmcp.parjupiter.cloud/mcp` to run the protocol tests against the deployed server. Step-by-step instructions for AI agents are in [AGENTS.md](AGENTS.md).
