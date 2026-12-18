from pathlib import Path
import json

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "visualisations"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

matches = pd.read_csv(BASE_DIR / "cleaned" / "matches_cleaned.csv")
deliveries = pd.read_csv(BASE_DIR / "cleaned" / "deliveries_cleaned.csv")
innings = pd.read_csv(BASE_DIR / "shaped" / "match_innings_summary.csv")

first = innings.loc[innings["inning"] == 1, ["match_id", "runs"]].merge(
    matches[["id", "season"]], left_on="match_id", right_on="id", how="left"
)
first_season = first.groupby("season", observed=True)["runs"].agg(["mean", "median", "count"]).reset_index()
first_season = first_season.rename(columns={"mean": "average_first_innings_score", "median": "median_first_innings_score", "count": "matches"})
first_season = first_season.sort_values("season")

valid_toss = matches.dropna(subset=["winner", "toss_winner"]).copy()
valid_toss["toss_winner_won"] = valid_toss["winner"].eq(valid_toss["toss_winner"])
toss_season = valid_toss.groupby("season", observed=True)["toss_winner_won"].agg(["mean", "count"]).reset_index()
toss_season["win_pct"] = (toss_season["mean"] * 100).round(2)
toss_season = toss_season[["season", "win_pct", "count"]].sort_values("season")

team_season = matches.dropna(subset=["winner"]).pivot_table(index="winner", columns="season", values="id", aggfunc="count", fill_value=0)
team_season = team_season.loc[team_season.sum(axis=1).sort_values(ascending=False).head(12).index]
team_season_rows = [{"team": team, **{str(season): int(value) for season, value in row.items()}} for team, row in team_season.iterrows()]

run_scorers = deliveries.groupby("batter", observed=True)["batsman_runs"].sum().sort_values(ascending=False).head(10)
run_scorers = run_scorers.reset_index().rename(columns={"batsman_runs": "runs"})
wicket_takers = deliveries.loc[deliveries["is_wicket"] == 1].groupby("bowler", observed=True).size().sort_values(ascending=False).head(10)
wicket_takers = wicket_takers.reset_index(name="wickets")

# Small multiples: top six teams, one seasonal win-count bar per team.
top_teams = team_season.sum(axis=1).sort_values(ascending=False).head(6).index.tolist()
small_multiples = []
for team in top_teams:
    small_multiples.append({
        "team": team,
        "values": [
            {"season": str(season), "wins": int(team_season.loc[team, season])}
            for season in team_season.columns
        ],
    })

payload = {
    "firstInningsBySeason": first_season.round({"average_first_innings_score": 2, "median_first_innings_score": 2}).to_dict(orient="records"),
    "tossWinnerBySeason": toss_season.to_dict(orient="records"),
    "teamSeasonWins": team_season_rows,
    "teamSeasonColumns": [str(column) for column in team_season.columns],
    "topRunScorers": run_scorers.to_dict(orient="records"),
    "topWicketTakers": wicket_takers.to_dict(orient="records"),
    "smallMultiples": small_multiples,
}

(OUTPUT_DIR / "chart_summary.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
first_season.to_csv(OUTPUT_DIR / "first_innings_by_season.csv", index=False)
toss_season.to_csv(OUTPUT_DIR / "toss_winner_by_season.csv", index=False)
run_scorers.to_csv(OUTPUT_DIR / "top_run_scorers.csv", index=False)
wicket_takers.to_csv(OUTPUT_DIR / "top_wicket_takers.csv", index=False)
team_season.to_csv(OUTPUT_DIR / "team_season_wins.csv")

print(json.dumps({
    "first_innings_seasons": len(first_season),
    "toss_seasons": len(toss_season),
    "teams": len(team_season),
    "run_scorers": len(run_scorers),
    "wicket_takers": len(wicket_takers),
}, indent=2))
