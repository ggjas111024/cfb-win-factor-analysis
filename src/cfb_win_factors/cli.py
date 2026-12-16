"""Command-line data builder for the project."""

from __future__ import annotations

import argparse
import csv
import json
import os
from math import isfinite
from pathlib import Path
from statistics import median

from .api import CFBDClient
from .prepare import _number
from .season import build_season_rows


def _load_env(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        if not line.strip() or line.lstrip().startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("'\""))


def _write_csv(path: Path, rows) -> None:
    if not rows:
        raise ValueError("No curated rows were produced.")
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=int, default=2022)
    parser.add_argument("--end", type=int, default=2026)
    parser.add_argument("--output", type=Path, default=Path("data"))
    parser.add_argument("--from-cache", action="store_true", help="Use the saved API responses.")
    parser.add_argument("--fetch-lines", action="store_true", help="Refresh the saved betting lines.")
    args = parser.parse_args()

    args.output.mkdir(parents=True, exist_ok=True)
    games_path = args.output / "source_games.json"
    stats_path = args.output / "source_team_stats.json"
    lines_path = args.output / "source_betting_lines.json"

    if not args.from_cache or args.fetch_lines:
        _load_env(Path(".env"))
        key = os.getenv("CFBD_API_KEY") or os.getenv("API_KEY")
        client = CFBDClient(key or "")

    if args.from_cache:
        all_games = json.loads(games_path.read_text())
        all_stats = json.loads(stats_path.read_text())
    else:
        all_games, all_stats = _download(client, args.start, args.end)
        games_path.write_text(json.dumps(all_games, indent=2))
        stats_path.write_text(json.dumps(all_stats, indent=2))

    betting_games = json.loads(lines_path.read_text()) if lines_path.exists() else []
    if args.fetch_lines:
        refreshed_lines = [
            game
            for year in range(args.start, args.end + 1)
            for game in client.betting_lines(year)
        ]
        if not refreshed_lines:
            raise ValueError("CollegeFootballData returned no betting lines for the requested seasons.")
        betting_games = [
            game for game in betting_games
            if not args.start <= game["season"] <= args.end
        ] + refreshed_lines
        lines_path.write_text(json.dumps(betting_games))

    games = [game for game in all_games if args.start <= game["season"] <= args.end]
    rows = build_season_rows(games, all_stats)
    spreads = _median_spreads(betting_games)
    for row in rows:
        row["market_home_spread"] = spreads.get(row["game_id"])
    _write_csv(args.output / "curated_games.csv", rows)
    print(f"Wrote {len(rows):,} matchups with pregame season averages.")


def _median_spreads(betting_games):
    spreads = {}
    for game in betting_games:
        by_provider = {}
        for line in game["lines"]:
            provider = line["provider"]
            if provider in {"consensus", "teamrankings"}:
                continue
            spread = _number(line.get("spread"))
            if spread is not None and isfinite(spread):
                by_provider[provider] = spread
        if by_provider:
            spreads[game["id"]] = median(by_provider.values())
    return spreads


def _download(client, start, end):
    all_games = []
    all_stats = []
    for year in range(start, end + 1):
        print(f"Downloading {year} games...")
        games = client.games(year)
        all_games.extend(games)
        combinations = sorted(
            {
                (str(game["seasonType"]), int(game["week"]))
                for game in games
                if game.get("completed")
            }
        )
        for season_type, week in combinations:
            print(f"  {season_type} week {week}")
            all_stats.extend(client.team_game_stats(year, week, season_type))

    return all_games, all_stats


if __name__ == "__main__":
    main()

