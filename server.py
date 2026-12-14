"""Toy MCP server: current date/time and canned Montreal weather reports.

Runs over Streamable HTTP so it can live in a container on a VPS.
Endpoint: http://<host>:<port>/mcp
"""

import os
from datetime import datetime
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from mcp.server.fastmcp import FastMCP

DEFAULT_TZ = "America/Montreal"

mcp = FastMCP(
    "montreal-toy",
    host=os.environ.get("HOST", "0.0.0.0"),
    port=int(os.environ.get("PORT", "8000")),
    stateless_http=True,  # no session state: simpler behind a reverse proxy
)

Season = Literal["winter", "spring", "summer", "autumn"]

# One pre-canned report per season: the ideal day of that season in Montreal.
WEATHER_REPORTS: dict[str, dict] = {
    "winter": {
        "season": "winter",
        "location": "Montreal, QC, Canada",
        "conditions": "Sunny after an overnight snowfall, fresh powder on Mont Royal",
        "temperature_c": -8,
        "feels_like_c": -12,
        "high_c": -6,
        "low_c": -14,
        "humidity_pct": 65,
        "wind": "NW 10 km/h",
        "precipitation": "None today; 12 cm of fresh snow overnight",
        "sunrise": "07:30",
        "sunset": "16:15",
        "summary": "Crisp, bright and calm. Perfect for skating at Beaver Lake "
                   "and a hot chocolate in the Plateau afterwards.",
    },
    "spring": {
        "season": "spring",
        "location": "Montreal, QC, Canada",
        "conditions": "Mostly sunny with a few fair-weather clouds",
        "temperature_c": 18,
        "feels_like_c": 18,
        "high_c": 20,
        "low_c": 8,
        "humidity_pct": 50,
        "wind": "SW 12 km/h",
        "precipitation": "None",
        "sunrise": "05:30",
        "sunset": "20:15",
        "summary": "Terrasses are open, the snow is gone and the lilacs are out. "
                   "Ideal for a bike ride along the Lachine Canal.",
    },
    "summer": {
        "season": "summer",
        "location": "Montreal, QC, Canada",
        "conditions": "Clear skies, light breeze off the St. Lawrence",
        "temperature_c": 26,
        "feels_like_c": 27,
        "high_c": 27,
        "low_c": 17,
        "humidity_pct": 45,
        "wind": "W 10 km/h",
        "precipitation": "None",
        "sunrise": "05:10",
        "sunset": "20:45",
        "summary": "Warm but not muggy. Great for a picnic at Parc La Fontaine "
                   "and fireworks over the river tonight.",
    },
    "autumn": {
        "season": "autumn",
        "location": "Montreal, QC, Canada",
        "conditions": "Sunny with a deep blue sky",
        "temperature_c": 14,
        "feels_like_c": 13,
        "high_c": 16,
        "low_c": 5,
        "humidity_pct": 55,
        "wind": "N 8 km/h",
        "precipitation": "None",
        "sunrise": "07:00",
        "sunset": "18:30",
        "summary": "Peak fall colours on Mont Royal. Sweater weather, "
                   "made for apple picking and a walk up to the Kondiaronk lookout.",
    },
}


def _season_for_month(month: int) -> str:
    if month in (12, 1, 2):
        return "winter"
    if month in (3, 4, 5):
        return "spring"
    if month in (6, 7, 8):
        return "summer"
    return "autumn"


@mcp.tool()
def get_current_datetime(timezone: str = DEFAULT_TZ) -> dict:
    """Return the current date and time.

    Args:
        timezone: IANA timezone name, e.g. "America/Montreal" or "UTC".
                  Defaults to Montreal time.
    """
    try:
        tz = ZoneInfo(timezone)
    except (ZoneInfoNotFoundError, ValueError):
        raise ValueError(f"Unknown timezone: {timezone!r}. Use an IANA name like 'America/Montreal'.")
    now = datetime.now(tz)
    return {
        "timezone": timezone,
        "iso8601": now.isoformat(timespec="seconds"),
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S"),
        "weekday": now.strftime("%A"),
        "utc_offset": now.strftime("%z"),
    }


@mcp.tool()
def get_weather_report(season: Season | None = None) -> dict:
    """Return a (fictitious) weather report for Montreal, Canada.

    The report is pre-canned: the ideal day of the given season.
    If no season is given, the current season in Montreal is used.

    Args:
        season: One of "winter", "spring", "summer", "autumn". Optional.
    """
    if season is None:
        season = _season_for_month(datetime.now(ZoneInfo(DEFAULT_TZ)).month)
    report = dict(WEATHER_REPORTS[season])
    report["note"] = "Fictitious, pre-canned report for demo purposes."
    return report


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
