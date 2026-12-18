from pathlib import Path
import json

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "shaped"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

matches = pd.read_csv(BASE_DIR / "cleaned" / "matches_cleaned.csv")
deliveries = pd.read_csv(BASE_DIR / "cleaned" / "deliveries_cleaned.csv")

matches["date"] = pd.to_datetime(matches["date"], errors="coerce")
for column in ["season", "city", "match_type", "venue", "team1", "team2", "toss_winner", "toss_decision", "winner", "result"]:
    matches[column] = matches[column].astype("string").str.strip()

matches["date_year"] = matches["date"].dt.year
matches["date_month"] = matches["date"].dt.month
matches["date_month_name"] = matches["date"].dt.month_name()
matches["date_weekday"] = matches["date"].dt.day_name()
matches["date_hour"] = pd.Series(pd.NA, index=matches.index, dtype="Int64")

matches["toss_match_result_flag"] = matches["winner"].eq(matches["toss_winner"])
matches["toss_match_result_flag"] = matches["toss_match_result_flag"].where(matches["winner"].notna() & matches["toss_winner"].notna())
matches["batting_first_team"] = matches["winner"]

margin_bins = [-float("inf"), 5, 10, 20, 50, float("inf")]
matches["result_margin_band"] = pd.cut(
    matches["result_margin"],
    bins=margin_bins,
    labels=["1-5", "6-10", "11-20", "21-50", "51+"],
)
matches["target_runs_band"] = pd.cut(
    matches["target_runs"],
    bins=[-float("inf"), 149, 179, 209, float("inf")],
    labels=["Low <150", "Medium 150-179", "High 180-209", "Very high 210+"],
)

merge = deliveries.merge(
    matches[[
        "id", "season", "season_year", "date", "date_year", "date_month", "date_month_name",
        "date_weekday", "city", "venue", "team1", "team2", "toss_winner", "toss_decision",
        "winner", "result", "result_margin", "target_runs", "target_overs", "match_type",
    ]],
    left_on="match_id",
    right_on="id",
    how="left",
    validate="many_to_one",
)

merge["batter_runs_total"] = merge["batsman_runs"]
merge["is_boundary_four"] = merge["batsman_runs"] == 4
merge["is_boundary_six"] = merge["batsman_runs"] == 6
merge["is_extra"] = merge["extra_runs"] > 0
merge["is_death_over"] = merge["over"].between(16, 19)
merge["is_powerplay"] = merge["over"].between(0, 5)

match_totals = (
    merge.groupby(["match_id", "inning"], observed=True)["total_runs"]
    .sum()
    .rename("innings_total")
    .reset_index()
)
merge = merge.merge(match_totals, on=["match_id", "inning"], how="left", validate="many_to_one")

match_totals_pivot = match_totals.pivot(index="match_id", columns="inning", values="innings_total")
if 1 in match_totals_pivot:
    merge["first_innings_score"] = merge["match_id"].map(match_totals_pivot[1])
else:
    merge["first_innings_score"] = pd.NA
merge["match_first_innings_score"] = merge["match_id"].map(match_totals_pivot.get(1, pd.Series(dtype="float64")))

batter_summary = (
    merge.groupby("batter", observed=True)
    .agg(
        balls=("ball", "count"),
        runs=("batsman_runs", "sum"),
        fours=("is_boundary_four", "sum"),
        sixes=("is_boundary_six", "sum"),
        dismissals=("is_wicket", "sum"),
        matches=("match_id", "nunique"),
    )
    .reset_index()
)
batter_summary["strike_rate"] = batter_summary["runs"] / batter_summary["balls"] * 100
batter_summary["average"] = batter_summary["runs"] / batter_summary["dismissals"].replace(0, pd.NA)
batter_summary["boundary_pct"] = (batter_summary["fours"] + batter_summary["sixes"]) / batter_summary["balls"] * 100

season_summary = (
    merge.groupby(["season", "season_year"], observed=True)
    .agg(
        matches=("match_id", "nunique"),
        sixes=("is_boundary_six", "sum"),
        fours=("is_boundary_four", "sum"),
        total_runs=("total_runs", "sum"),
    )
    .reset_index()
)
first_innings = (
    merge.loc[merge["inning"] == 1]
    .drop_duplicates(subset=["match_id"])
    .groupby(["season", "season_year"], observed=True)["match_first_innings_score"]
    .agg(["mean", "median", "count"])
    .reset_index()
)
first_innings = first_innings.rename(columns={"mean": "average_first_innings_score", "median": "median_first_innings_score", "count": "first_innings_matches"})
season_summary = season_summary.merge(first_innings, on=["season", "season_year"], how="left")

death = merge.loc[merge["is_death_over"]].copy()
death_bowler_summary = (
    death.groupby("bowler", observed=True)
    .agg(
        death_balls=("ball", "count"),
        runs_conceded=("total_runs", "sum"),
        wickets=("is_wicket", "sum"),
        matches=("match_id", "nunique"),
    )
    .reset_index()
)
death_bowler_summary["economy"] = death_bowler_summary["runs_conceded"] / (death_bowler_summary["death_balls"] / 6)

team_season_summary = (
    merge.groupby(["season_year", "batting_team"], observed=True)
    .agg(
        deliveries=("ball", "count"),
        runs=("total_runs", "sum"),
        wickets=("is_wicket", "sum"),
    )
    .reset_index()
)
team_season_summary["run_rate_proxy"] = team_season_summary["runs"] / (team_season_summary["deliveries"] / 6)

match_innings_summary = (
    merge.groupby(["match_id", "inning", "batting_team", "bowling_team"], observed=True)
    .agg(
        balls=("ball", "count"),
        runs=("total_runs", "sum"),
        wickets=("is_wicket", "sum"),
        fours=("is_boundary_four", "sum"),
        sixes=("is_boundary_six", "sum"),
    )
    .reset_index()
)
match_innings_summary["run_rate"] = match_innings_summary["runs"] / (match_innings_summary["balls"] / 6)

batter_summary.to_csv(OUTPUT_DIR / "per_batter.csv", index=False)
season_summary.to_csv(OUTPUT_DIR / "per_season.csv", index=False)
death_bowler_summary.to_csv(OUTPUT_DIR / "death_over_bowlers.csv", index=False)
team_season_summary.to_csv(OUTPUT_DIR / "team_season_summary.csv", index=False)
match_innings_summary.to_csv(OUTPUT_DIR / "match_innings_summary.csv", index=False)

try:
    merge.to_parquet(OUTPUT_DIR / "deliveries_matches.parquet", index=False)
    batter_summary.to_parquet(OUTPUT_DIR / "per_batter.parquet", index=False)
    season_summary.to_parquet(OUTPUT_DIR / "per_season.parquet", index=False)
    death_bowler_summary.to_parquet(OUTPUT_DIR / "death_over_bowlers.parquet", index=False)
    team_season_summary.to_parquet(OUTPUT_DIR / "team_season_summary.parquet", index=False)
    match_innings_summary.to_parquet(OUTPUT_DIR / "match_innings_summary.parquet", index=False)
except Exception as exc:
    print("Parquet warning:", exc)

summary = {
    "merged_delivery_rows": len(merge),
    "unique_matches": int(merge["match_id"].nunique()),
    "unmatched_deliveries": int(merge["id"].isna().sum()),
    "batter_rows": len(batter_summary),
    "season_rows": len(season_summary),
    "death_bowler_rows": len(death_bowler_summary),
    "team_season_rows": len(team_season_summary),
    "match_innings_rows": len(match_innings_summary),
}
(OUTPUT_DIR / "manipulation_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

print(json.dumps(summary, indent=2))
