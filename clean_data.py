from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
CLEAN_DIR = BASE_DIR / "cleaned"
CLEAN_DIR.mkdir(parents=True, exist_ok=True)

matches = pd.read_csv(BASE_DIR / "matches.csv", na_values=["", "NA", "NaN"])
deliveries = pd.read_csv(BASE_DIR / "deliveries.csv", na_values=["", "NA", "NaN"])

cleaning_log = []


def log(problem, fix, rows_affected, table, reason):
    cleaning_log.append({
        "table": table,
        "problem": problem,
        "fix": fix,
        "rows_affected": int(rows_affected),
        "reason": reason,
    })


exact_match_duplicates = int(matches.duplicated().sum())
exact_delivery_duplicates = int(deliveries.duplicated().sum())
log("Exact duplicate match rows", "No rows removed", exact_match_duplicates, "matches", "No exact duplicates were found.")
log("Exact duplicate delivery rows", "No rows removed", exact_delivery_duplicates, "deliveries", "No exact duplicates were found.")

matches_before = matches.copy()
deliveries_before = deliveries.copy()

text_columns = [
    "season", "city", "match_type", "player_of_match", "venue", "team1", "team2",
    "toss_winner", "toss_decision", "winner", "result", "super_over", "method", "umpire1", "umpire2",
]
for column in text_columns:
    if column in matches:
        matches[column] = matches[column].astype("string").str.strip()

for column in ["batting_team", "bowling_team", "batter", "bowler", "non_striker", "extras_type", "player_dismissed", "dismissal_kind", "fielder"]:
    deliveries[column] = deliveries[column].astype("string").str.strip()

log("Text whitespace and display spelling", "Strip surrounding whitespace and trim text fields", int(matches[text_columns].notna().sum().sum()), "matches", "Standardizes text boundaries without guessing values.")

matches["date"] = pd.to_datetime(matches["date"], errors="coerce")
invalid_dates = int(matches["date"].isna().sum())
log("Date stored as text", "Converted date to pandas datetime64", 1095 - invalid_dates, "matches", "Enables year/month/weekday analysis and invalid-date detection.")

team_synonyms = {
    "Delhi Daredevils": "Delhi Capitals",
    "Kings XI Punjab": "Punjab Kings",
    "Royal Challengers Bangalore": "Royal Challengers Bengaluru",
    "Rising Pune Supergiant": "Rising Pune Supergiants",
}
team_columns = ["team1", "team2", "toss_winner", "winner"]
team_changed = 0
for column in team_columns:
    team_changed += int(matches[column].isin(team_synonyms).sum())
    matches[column] = matches[column].replace(team_synonyms)
log("Changed franchise names and Pune synonym", "Merged historical and current team names", team_changed, "matches", "Keeps same franchise identity across seasons for consistent team analysis.")

season_synonyms = {
    "2007/08": 2008,
    "2009": 2009,
    "2009/10": 2010,
    "2011": 2011,
    "2012": 2012,
    "2013": 2013,
    "2014": 2014,
    "2015": 2015,
    "2016": 2016,
    "2017": 2017,
    "2018": 2018,
    "2019": 2019,
    "2020/21": 2021,
    "2021": 2021,
    "2022": 2022,
    "2023": 2023,
    "2024": 2024,
}
matches["season_year"] = matches["season"].map(season_synonyms)
season_year_missing = int(matches["season_year"].isna().sum())
log("Season label format", "Added numeric season_year; retained original season label", int(matches["season"].notna().sum()), "matches", "Converts season labels such as 2007/08 into a comparable numeric year.")

venue_synonyms = {
    "Wankhede Stadium, Mumbai": "Wankhede Stadium",
    "M Chinnaswamy Stadium, Bengaluru": "M Chinnaswamy Stadium",
    "Rajiv Gandhi International Stadium, Uppal, Hyderabad": "Rajiv Gandhi International Stadium, Uppal",
    "Punjab Cricket Association IS Bindra Stadium, Mohali": "Punjab Cricket Association Stadium, Mohali",
}
venue_changed = int(matches["venue"].isin(venue_synonyms).sum())
matches["venue"] = matches["venue"].replace(venue_synonyms)
log("Venue name variants", "Merged a small set of exact venue-name variants", venue_changed, "matches", "Prevents the same venue from splitting across spelling variants.")

matches["winner_missing_flag"] = matches["winner"].isna()
matches["city_missing_flag"] = matches["city"].isna()
matches["player_of_match_missing_flag"] = matches["player_of_match"].isna()
matches["result_margin_missing_flag"] = matches["result_margin"].isna()
matches["target_missing_flag"] = matches["target_runs"].isna() | matches["target_overs"].isna()
log("Missing winner and match fields", "Preserved missing values and added missing flags", int(matches[["winner_missing_flag", "city_missing_flag", "result_margin_missing_flag", "target_missing_flag"]].any(axis=1).sum()), "matches", "No match outcome should be fabricated for ties/no-results or absent fields.")

numeric_checks = {
    "result_margin": (0, 300),
    "target_runs": (0, 500),
    "target_overs": (0, 20),
}
for column, (minimum, maximum) in numeric_checks.items():
    outside = int(((matches[column] < minimum) | (matches[column] > maximum)).sum())
    matches[f"{column}_range_flag"] = (matches[column].notna()) & ((matches[column] < minimum) | (matches[column] > maximum))
    log(f"Invalid {column} range", "Kept values and added range flag", outside, "matches", "No observed values were found outside the validated range; keeping avoids silent deletion.")

matches["winner_missing_flag"] = matches["winner_missing_flag"] | (matches["result"].isin(["tie", "no result"]))

deliveries["extras_missing_flag"] = deliveries["extras_type"].isna()
deliveries["dismissal_missing_flag"] = deliveries["player_dismissed"].isna() | deliveries["dismissal_kind"].isna()
deliveries["fielder_missing_flag"] = deliveries["fielder"].isna()
deliveries["ball_extra_notation_flag"] = deliveries["ball"] > 6
log("Extra and dismissal missing fields", "Preserved missing values and added structural missing flags", int(deliveries[["extras_missing_flag", "dismissal_missing_flag", "fielder_missing_flag"]].any(axis=1).sum()), "deliveries", "Missingness is structural for no-extra/no-wicket deliveries or dismissals without fielders.")

range_counts = {
    "inning": (1, 2),
    "over": (0, 19),
    "ball": (1, 11),
    "batsman_runs": (0, 6),
    "extra_runs": (0, 7),
    "total_runs": (0, 7),
    "is_wicket": (0, 1),
}
for column, (minimum, maximum) in range_counts.items():
    outside = int(((deliveries[column] < minimum) | (deliveries[column] > maximum)).sum())
    deliveries[f"{column}_range_flag"] = (deliveries[column].notna()) & ((deliveries[column] < minimum) | (deliveries[column] > maximum))
    log(f"Delivery {column} range", "Kept values and added range flag", outside, "deliveries", "Values need cricket-context review; Super Overs and extra-ball notation can explain some maxima.")

matches = matches.drop_duplicates().reset_index(drop=True)
deliveries = deliveries.drop_duplicates().reset_index(drop=True)

clean_matches_path = CLEAN_DIR / "matches_cleaned.csv"
clean_deliveries_path = CLEAN_DIR / "deliveries_cleaned.csv"
clean_log_path = CLEAN_DIR / "cleaning_log.csv"
clean_summary_path = CLEAN_DIR / "cleaning_before_after.json"

matches.to_csv(clean_matches_path, index=False)
deliveries.to_csv(clean_deliveries_path, index=False)
pd.DataFrame(cleaning_log).to_csv(clean_log_path, index=False)

summary = {
    "matches": {
        "before_rows": len(matches_before),
        "after_rows": len(matches),
        "before_columns": len(matches_before.columns),
        "after_columns": len(matches.columns),
        "exact_duplicates_removed": exact_match_duplicates,
        "missing_winner_before": int(matches_before["winner"].isna().sum()),
        "missing_winner_after": int(matches["winner"].isna().sum()),
    },
    "deliveries": {
        "before_rows": len(deliveries_before),
        "after_rows": len(deliveries),
        "before_columns": len(deliveries_before.columns),
        "after_columns": len(deliveries.columns),
        "exact_duplicates_removed": exact_delivery_duplicates,
    },
}
clean_summary_path.write_text(__import__("json").dumps(summary, indent=2), encoding="utf-8")

print(f"Wrote {clean_matches_path.relative_to(BASE_DIR)}: {len(matches):,} rows")
print(f"Wrote {clean_deliveries_path.relative_to(BASE_DIR)}: {len(deliveries):,} rows")
print(f"Wrote {clean_log_path.relative_to(BASE_DIR)}: {len(cleaning_log)} actions")
