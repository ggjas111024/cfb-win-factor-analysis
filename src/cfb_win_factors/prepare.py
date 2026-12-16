"""Turn CFBD game and team box-score records into one row per FBS game."""

from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Mapping


def _number(value: Any):
    if value is None or value == "":
        return None
    try:
        return float(str(value).replace(",", ""))
    except ValueError:
        return None


def _ratio(value: Any):
    if not value or "-" not in str(value):
        return None
    made, attempts = str(value).split("-", 1)
    try:
        attempts_number = float(attempts)
        return float(made) / attempts_number if attempts_number else None
    except ValueError:
        return None


def _attempts(value: Any):
    if not value or "-" not in str(value):
        return None
    try:
        return float(str(value).split("-", 1)[1])
    except ValueError:
        return None


def _penalty_yards(value: Any):
    if not value:
        return None
    match = re.search(r"-(\d+(?:\.\d+)?)$", str(value))
    return float(match.group(1)) if match else None


def _minutes(value: Any):
    if not value or ":" not in str(value):
        return None
    try:
        minutes, seconds = str(value).split(":", 1)
        return float(minutes) + float(seconds) / 60
    except ValueError:
        return None


def _stat_map(team: Mapping[str, Any]) -> Dict[str, Any]:
    return {item["category"]: item.get("stat") for item in team.get("stats", [])}


def _difference(home, away):
    return None if home is None or away is None else home - away


def _yards_per_play(stats):
    yards = _number(stats.get("totalYards"))
    rushes = _number(stats.get("rushingAttempts"))
    passes = _attempts(stats.get("completionAttempts"))
    if yards is None or rushes is None or passes is None or rushes + passes <= 0:
        return None
    return yards / (rushes + passes)


def build_game_rows(
    games: Iterable[Mapping[str, Any]],
    team_stats: Iterable[Mapping[str, Any]],
) -> List[Dict[str, Any]]:
    """Create analysis-ready rows for completed games between two FBS teams.

    Positive differences favor the home team. Turnover and penalty margins are
    reversed so that a positive value also favors the home team.
    """
    stats_by_id = {int(record["id"]): record for record in team_stats}
    rows: List[Dict[str, Any]] = []

    for game in games:
        if not game.get("completed"):
            continue
        if game.get("homeClassification") != "fbs" or game.get("awayClassification") != "fbs":
            continue
        home_points = _number(game.get("homePoints"))
        away_points = _number(game.get("awayPoints"))
        if home_points is None or away_points is None or home_points == away_points:
            continue

        record = stats_by_id.get(int(game["id"]))
        if not record or len(record.get("teams", [])) != 2:
            continue
        by_side = {team.get("homeAway"): team for team in record["teams"]}
        if "home" not in by_side or "away" not in by_side:
            continue

        home = _stat_map(by_side["home"])
        away = _stat_map(by_side["away"])
        home_yards = _number(home.get("totalYards"))
        away_yards = _number(away.get("totalYards"))

        row = {
            "game_id": int(game["id"]),
            "season": int(game["season"]),
            "week": int(game["week"]),
            "season_type": game.get("seasonType"),
            "start_date": game.get("startDate"),
            "home_team": game.get("homeTeam"),
            "away_team": game.get("awayTeam"),
            "home_conference": game.get("homeConference"),
            "away_conference": game.get("awayConference"),
            "neutral_site": bool(game.get("neutralSite")),
            "home_points": int(home_points),
            "away_points": int(away_points),
            "home_win": int(home_points > away_points),
            "point_margin": home_points - away_points,
            "elo_diff": _difference(
                _number(game.get("homePregameElo")),
                _number(game.get("awayPregameElo")),
            ),
            "total_yards_diff": _difference(home_yards, away_yards),
            "yards_per_play_diff": _difference(_yards_per_play(home), _yards_per_play(away)),
            "rushing_yards_diff": _difference(
                _number(home.get("rushingYards")), _number(away.get("rushingYards"))
            ),
            "passing_yards_diff": _difference(
                _number(home.get("netPassingYards")),
                _number(away.get("netPassingYards")),
            ),
            "turnover_margin": _difference(
                _number(away.get("turnovers")), _number(home.get("turnovers"))
            ),
            "third_down_pct_diff": _difference(
                _ratio(home.get("thirdDownEff")), _ratio(away.get("thirdDownEff"))
            ),
            "penalty_yards_margin": _difference(
                _penalty_yards(away.get("totalPenaltiesYards")),
                _penalty_yards(home.get("totalPenaltiesYards")),
            ),
            "possession_minutes_diff": _difference(
                _minutes(home.get("possessionTime")),
                _minutes(away.get("possessionTime")),
            ),
        }
        rows.append(row)
    return rows

