import unittest

from cfb_win_factors import build_game_rows, build_season_rows


class PrepareTests(unittest.TestCase):
    def setUp(self):
        games = [{
            "id": 1, "completed": True, "season": 2026, "week": 1,
            "seasonType": "regular", "startDate": "2026-09-01T00:00:00Z",
            "homeClassification": "fbs", "awayClassification": "fbs",
            "homeTeam": "Home", "awayTeam": "Away", "homeConference": "A",
            "awayConference": "B", "neutralSite": False, "homePoints": 28,
            "awayPoints": 21, "homePregameElo": 1600, "awayPregameElo": 1500,
        }]
        stats = [{"id": 1, "teams": [
            {"homeAway": "home", "stats": [
                {"category": "totalYards", "stat": "400"},
                {"category": "rushingAttempts", "stat": "40"},
                {"category": "completionAttempts", "stat": "20-30"},
                {"category": "turnovers", "stat": "1"},
                {"category": "thirdDownEff", "stat": "6-12"},
                {"category": "totalPenaltiesYards", "stat": "5-40"},
            ]},
            {"homeAway": "away", "stats": [
                {"category": "totalYards", "stat": "300"},
                {"category": "rushingAttempts", "stat": "30"},
                {"category": "completionAttempts", "stat": "15-30"},
                {"category": "turnovers", "stat": "3"},
                {"category": "thirdDownEff", "stat": "3-12"},
                {"category": "totalPenaltiesYards", "stat": "7-65"},
            ]},
        ]}]
        self.game = games[0]
        self.stats = stats[0]

    def test_builds_expected_differences(self):
        row = build_game_rows([self.game], [self.stats])[0]
        self.assertEqual(row["home_win"], 1)
        self.assertEqual(row["elo_diff"], 100)
        self.assertEqual(row["total_yards_diff"], 100)
        self.assertEqual(row["turnover_margin"], 2)
        self.assertEqual(row["penalty_yards_margin"], 25)

    def test_season_averages_use_only_earlier_games(self):
        second_game = dict(self.game, id=2, startDate="2026-09-08T00:00:00Z", awayPoints=42)
        third_game = dict(self.game, id=3, startDate="2026-09-15T00:00:00Z")
        next_season = dict(self.game, id=4, season=2027, startDate="2027-09-01T00:00:00Z")
        rows = build_season_rows(
            [next_season, second_game, self.game, third_game],
            [dict(self.stats, id=game_id) for game_id in range(1, 5)],
        )

        self.assertEqual([row["game_id"] for row in rows], [2, 3])
        self.assertEqual(rows[0]["home_prior_games"], 1)
        self.assertEqual(rows[0]["home_avg_point_margin"], 7)
        self.assertEqual(rows[0]["home_avg_turnover_margin"], 2)
        self.assertEqual(rows[0]["home_win"], 0)
        self.assertEqual(rows[1]["home_avg_point_margin"], -3.5)


if __name__ == "__main__":
    unittest.main()
