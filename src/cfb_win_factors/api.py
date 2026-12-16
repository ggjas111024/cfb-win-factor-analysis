"""Minimal CollegeFootballData API client using only the Python standard library."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = "https://api.collegefootballdata.com"


class CFBDClient:
    """Small API client that can be reused without extra dependencies."""

    def __init__(self, api_key: str, pause: float = 0.08) -> None:
        if not api_key:
            raise ValueError("A CollegeFootballData API key is required.")
        self.api_key = api_key
        self.pause = pause

    def get(self, path: str, **params):
        query = urllib.parse.urlencode(
            {key: value for key, value in params.items() if value is not None}
        )
        request = urllib.request.Request(
            f"{BASE_URL}{path}?{query}",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "User-Agent": "stat386-cfb-win-factor-project/0.1",
            },
        )
        for attempt in range(3):
            try:
                with urllib.request.urlopen(request, timeout=60) as response:
                    result = json.load(response)
                time.sleep(self.pause)
                return result
            except (urllib.error.URLError, TimeoutError):
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)

    def games(self, year: int):
        return self.get(
            "/games", year=year, seasonType="both", classification="fbs"
        )

    def betting_lines(self, year: int):
        return self.get("/lines", year=year, seasonType="both")

    def team_game_stats(self, year: int, week: int, season_type: str):
        return self.get(
            "/games/teams",
            year=year,
            week=week,
            seasonType=season_type,
            classification="fbs",
        )

