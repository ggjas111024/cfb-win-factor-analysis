# College Football Win Factors

This STAT 386 project compares pregame season averages for FBS matchups from the 2022–2026 seasons. The analysis and chart are in `index.qmd`.

## Render the website

Install Matplotlib and Jupyter in the Python environment Quarto uses, then render.

```bash
python -m pip install matplotlib jupyter
quarto render
```

## Rebuild the data

Use the saved CollegeFootballData responses to recreate `data/curated_games.csv`.

```bash
python3 scripts/get_data.py --from-cache
```

To refresh the responses, put `API_KEY=your_cfbd_key` in `.env` and run the command without `--from-cache`. The reusable data preparation code is in `src/cfb_win_factors/`.

To download fresh betting lines while reusing the saved games and box scores, run `python3 scripts/get_data.py --from-cache --fetch-lines`. A regular cached rebuild reuses those lines.

[CollegeFootballData API](https://api.collegefootballdata.com/)
