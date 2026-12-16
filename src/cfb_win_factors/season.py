"""Build matchup data from each team's earlier games in the same season."""

from collections import defaultdict
from itertools import groupby
from statistics import mean

from .prepare import _ratio, _stat_map, _yards_per_play, build_game_rows


def build_season_rows(games, team_stats):
    """Return one row per matchup when both teams have prior usable games."""
    team_stats = list(team_stats)
    stats_by_game = {int(record["id"]): record["teams"] for record in team_stats}
    matchups = build_game_rows(games, team_stats)
    histories = defaultdict(list)
    rows = []

    def game_day(game):
        return game["season"], game["start_date"][:10]

    dated_matchups = sorted(
        (game for game in matchups if game["start_date"]), key=game_day
    )
    for (season, _), daily_games in groupby(dated_matchups, key=game_day):
        updates = []
        for game in daily_games:
            by_side = {
                team["homeAway"]: _stat_map(team)
                for team in stats_by_game[game["game_id"]]
            }
            home_ypp = _yards_per_play(by_side["home"])
            away_ypp = _yards_per_play(by_side["away"])
            row = {
                key: game[key]
                for key in ("game_id", "season", "start_date", "home_team", "away_team", "home_win")
            }
            for side, sign, offense, defense in (
                ("home", 1, home_ypp, away_ypp),
                ("away", -1, away_ypp, home_ypp),
            ):
                team_key = (season, game[f"{side}_team"])
                history = histories[team_key]
                row[f"{side}_prior_games"] = len(history)
                if history:
                    for stat in history[0]:
                        row[f"{side}_avg_{stat}"] = mean(past[stat] for past in history)

                stats = {
                    "point_margin": sign * game["point_margin"],
                    "yards_per_play": offense,
                    "yards_allowed_per_play": defense,
                    "third_down_rate": _ratio(by_side[side].get("thirdDownEff")),
                    "turnover_margin": game["turnover_margin"],
                }
                if stats["turnover_margin"] is not None:
                    stats["turnover_margin"] *= sign
                if all(value is not None for value in stats.values()):
                    updates.append((team_key, stats))

            if row["home_prior_games"] and row["away_prior_games"]:
                rows.append(row)

        for team_key, stats in updates:
            histories[team_key].append(stats)
    return rows
