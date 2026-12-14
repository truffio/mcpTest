"""Unit tests: call the tool functions directly, no network."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

import server

SEASONS = ("winter", "spring", "summer", "autumn")
REQUIRED_REPORT_KEYS = {
    "season", "location", "conditions", "temperature_c", "feels_like_c",
    "high_c", "low_c", "humidity_pct", "wind", "precipitation",
    "sunrise", "sunset", "summary", "note",
}


# --- get_current_datetime ---------------------------------------------------

def test_datetime_defaults_to_montreal_and_is_now():
    result = server.get_current_datetime()
    assert result["timezone"] == "America/Montreal"
    returned = datetime.fromisoformat(result["iso8601"])
    now = datetime.now(ZoneInfo("America/Montreal"))
    assert abs((now - returned).total_seconds()) < 5
    # Montreal is UTC-5 in winter (EST) and UTC-4 in summer (EDT).
    assert result["utc_offset"] in ("-0500", "-0400")


def test_datetime_fields_are_consistent():
    result = server.get_current_datetime("UTC")
    dt = datetime.fromisoformat(result["iso8601"])
    assert result["date"] == dt.strftime("%Y-%m-%d")
    assert result["time"] == dt.strftime("%H:%M:%S")
    assert result["weekday"] == dt.strftime("%A")
    assert result["utc_offset"] == "+0000"


@pytest.mark.parametrize("tz", ["UTC", "Europe/Paris", "Asia/Tokyo", "America/Vancouver"])
def test_datetime_other_timezones(tz):
    result = server.get_current_datetime(tz)
    assert result["timezone"] == tz
    expected_offset = datetime.now(ZoneInfo(tz)).strftime("%z")
    assert result["utc_offset"] == expected_offset


@pytest.mark.parametrize("bad", ["Nope/Bad", "Mars/Olympus_Mons", ""])
def test_datetime_rejects_unknown_timezone(bad):
    with pytest.raises(ValueError, match="Unknown timezone"):
        server.get_current_datetime(bad)


# --- get_weather_report -----------------------------------------------------

@pytest.mark.parametrize("season", SEASONS)
def test_weather_report_for_each_season(season):
    report = server.get_weather_report(season)
    assert report["season"] == season
    assert report["location"] == "Montreal, QC, Canada"
    assert REQUIRED_REPORT_KEYS <= report.keys()
    assert "fictitious" in report["note"].lower()
    assert report["low_c"] <= report["temperature_c"] <= report["high_c"]


def test_four_distinct_reports():
    reports = [server.get_weather_report(s) for s in SEASONS]
    assert len({r["summary"] for r in reports}) == 4
    assert len(server.WEATHER_REPORTS) == 4


def test_reports_are_canned_and_repeatable():
    assert server.get_weather_report("summer") == server.get_weather_report("summer")


def test_seasons_are_plausible_for_montreal():
    t = {s: server.get_weather_report(s)["temperature_c"] for s in SEASONS}
    assert t["winter"] < 0
    assert t["summer"] > t["spring"] > t["winter"]
    assert t["summer"] > t["autumn"] > t["winter"]


def test_weather_does_not_mutate_stored_reports():
    report = server.get_weather_report("winter")
    report["temperature_c"] = 999
    assert server.WEATHER_REPORTS["winter"]["temperature_c"] != 999


@pytest.mark.parametrize("month,season", [
    (12, "winter"), (1, "winter"), (2, "winter"),
    (3, "spring"), (4, "spring"), (5, "spring"),
    (6, "summer"), (7, "summer"), (8, "summer"),
    (9, "autumn"), (10, "autumn"), (11, "autumn"),
])
def test_season_for_every_month(month, season):
    assert server._season_for_month(month) == season


def test_weather_without_season_uses_current_montreal_season():
    month = datetime.now(ZoneInfo("America/Montreal")).month
    assert server.get_weather_report()["season"] == server._season_for_month(month)
