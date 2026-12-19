from pathlib import Path
import json
import shutil

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_FILE = BASE_DIR / "frontend" / "public" / "dashboardData.json"

matches = pd.read_csv(BASE_DIR / "cleaned" / "matches_cleaned.csv", na_values=["", "NA", "NaN"])
deliveries = pd.read_csv(BASE_DIR / "cleaned" / "deliveries_cleaned.csv", na_values=["", "NA", "NaN"])
matches["date"] = pd.to_datetime(matches["date"], errors="coerce")

matches["season"] = matches["season"].astype("string").str.strip()
for column in ["team1", "team2", "winner", "toss_winner", "toss_decision"]:
    matches[column] = matches[column].astype("string").str.strip()

seasons = sorted(matches["season"].dropna().unique().tolist())
teams = sorted(set(matches["team1"].dropna()).union(matches["team2"].dropna()))


def build_slice(match_rows):
    match_ids = set(match_rows["id"])
    delivery_rows = deliveries[deliveries["match_id"].isin(match_ids)]

    toss_rows = match_rows.dropna(subset=["toss_winner", "toss_decision"])
    toss_rates = (
        toss_rows.assign(toss_match=toss_rows["toss_winner"] == toss_rows["winner"])
        .groupby("toss_decision", observed=True)["toss_match"]
        .mean()
        .mul(100)
        .round(1)
    )

    season_volume = (
        match_rows.groupby("season", observed=True)
        .size()
        .sort_index()
        .rename("matches")
        .reset_index()
    )

    winners = match_rows["winner"].value_counts().head(10)

    batters = delivery_rows.groupby("batter", observed=True)["batsman_runs"].sum().nlargest(10)
    bowlers = (
        delivery_rows[delivery_rows["is_wicket"] == 1]
        .groupby("bowler", observed=True)
        .size()
        .nlargest(10)
    )

    toss_winners = match_rows["toss_winner"].notna().sum()
    toss_win_rate = 0
    if toss_winners:
        toss_win_rate = round((match_rows["winner"].eq(match_rows["toss_winner"])).sum() / toss_winners * 100, 1)

    return {
        "kpis": {
            "matches": int(len(match_rows)),
            "teams": int(pd.unique(match_rows[["team1", "team2"]].values.ravel()).size),
            "tossWinRate": toss_win_rate,
            "runs": int(delivery_rows["total_runs"].sum()),
            "wickets": int(delivery_rows["is_wicket"].sum()),
        },
        "seasonVolume": [{"season": str(row.season), "matches": int(row.matches)} for row in season_volume.itertuples()],
        "winners": [{"team": str(team), "wins": int(wins)} for team, wins in winners.items()],
        "tossStats": [{"decision": str(decision), "winRate": float(rate)} for decision, rate in toss_rates.items()],
        "batting": [{"batter": str(batter), "runs": int(runs)} for batter, runs in batters.items()],
        "bowling": [{"bowler": str(bowler), "wickets": int(wickets)} for bowler, wickets in bowlers.items()],
    }


slices = {}
for season in ["ALL"] + seasons:
    for team in ["ALL"] + teams:
        match_rows = matches.copy()
        if season != "ALL":
            match_rows = match_rows[match_rows["season"] == season]
        if team != "ALL":
            match_rows = match_rows[(match_rows["team1"] == team) | (match_rows["team2"] == team)]
        slices[f"{season}|{team}"] = build_slice(match_rows)

MATCH_CLASSIFICATIONS = {
    "id": "ID",
    "season": "ordinal",
    "city": "categorical nominal",
    "date": "datetime",
    "match_type": "categorical nominal",
    "player_of_match": "categorical nominal",
    "venue": "categorical nominal",
    "team1": "categorical nominal",
    "team2": "categorical nominal",
    "toss_winner": "categorical nominal",
    "toss_decision": "categorical nominal",
    "winner": "categorical nominal",
    "result": "categorical nominal",
    "result_margin": "numeric discrete",
    "target_runs": "numeric discrete",
    "target_overs": "numeric continuous",
    "super_over": "categorical nominal",
    "method": "categorical nominal",
    "umpire1": "categorical nominal",
    "umpire2": "categorical nominal",
}

DELIVERY_CLASSIFICATIONS = {
    "match_id": "ID",
    "inning": "numeric discrete",
    "batting_team": "categorical nominal",
    "bowling_team": "categorical nominal",
    "over": "numeric discrete",
    "ball": "numeric discrete",
    "batter": "categorical nominal",
    "bowler": "categorical nominal",
    "non_striker": "categorical nominal",
    "batsman_runs": "numeric discrete",
    "extra_runs": "numeric discrete",
    "total_runs": "numeric discrete",
    "extras_type": "categorical nominal",
    "is_wicket": "numeric discrete",
    "player_dismissed": "categorical nominal",
    "dismissal_kind": "categorical nominal",
    "fielder": "categorical nominal",
}


def build_profile(frame, classifications):
    rows = []
    for column in frame.columns:
        series = frame[column]
        non_null = series.notna().sum()
        missing = len(series) - non_null
        example = series.dropna().iloc[0] if non_null else None
        rows.append({
            "column": column,
            "classification": classifications.get(
                column,
                "numeric discrete" if "_flag" in column or pd.api.types.is_numeric_dtype(series) else "categorical nominal",
            ),
            "dtype": str(series.dtype),
            "nonNull": int(non_null),
            "missing": int(missing),
            "missingPct": round(missing / len(series) * 100, 2) if len(series) else 0,
            "unique": int(series.nunique(dropna=True)),
            "example": "" if example is None else str(example),
        })
    return rows


def numeric_summary(frame, excluded_columns=(), valid_ranges=None):
    valid_ranges = valid_ranges or {}
    summaries = []
    for column in frame.select_dtypes(include="number").columns:
        if column in excluded_columns:
            continue
        series = frame[column].dropna()
        count = len(series)
        summary = {
            "column": column,
            "count": int(count),
            "mean": round(float(series.mean()), 4) if count else None,
            "std": round(float(series.std()), 4) if count else None,
            "min": round(float(series.min()), 4) if count else None,
            "q1": round(float(series.quantile(.25)), 4) if count else None,
            "median": round(float(series.median()), 4) if count else None,
            "q3": round(float(series.quantile(.75)), 4) if count else None,
            "max": round(float(series.max()), 4) if count else None,
            "invalidCount": 0,
            "rangeNote": "",
        }
        if column in valid_ranges:
            minimum, maximum, note = valid_ranges[column]
            summary["invalidCount"] = int(((series < minimum) | (series > maximum)).sum())
            summary["rangeNote"] = note
        summaries.append(summary)
    return summaries


def categorical_summary(frame):
    summaries = []
    categorical_columns = frame.select_dtypes(include=["object", "string"]).columns
    for column in categorical_columns:
        series = frame[column].dropna()
        count = int(series.count())
        unique = int(series.nunique())
        if count:
            top_value = str(series.mode().iloc[0])
            frequency = int(series.value_counts().iloc[0])
            frequencyPct = round(frequency / count * 100, 2)
        else:
            top_value = ""
            frequency = 0
            frequencyPct = 0
        summaries.append({
            "column": column,
            "count": count,
            "unique": unique,
            "top": top_value,
            "frequency": frequency,
            "frequencyPct": frequencyPct,
        })
    return summaries


def missing_summary(frame):
    return [
        {
            "column": column,
            "missing": int(frame[column].isna().sum()),
            "missingPct": round(frame[column].isna().mean() * 100, 2),
        }
        for column in frame.columns
        if frame[column].isna().any()
    ]


MATCH_DICTIONARY = {
    "id": ("Unique match identifier", "Match identifier", "None", "No exact duplicate or duplicate ID found."),
    "season": ("IPL season label", "Ordered category", "Season label", "Team and venue coverage changes across seasons."),
    "city": ("City where the match was played", "Nominal category", "City name", "51 missing values (4.66%)."),
    "date": ("Calendar date of the match", "Datetime", "YYYY-MM-DD", "Stored as text until datetime conversion."),
    "match_type": ("Stage or match format", "Nominal category", "Match stage", "Top value is League; rare stages need small-sample checks."),
    "player_of_match": ("Awarded Player of the Match", "Nominal category", "Player name", "5 missing values (0.46%), together with missing winner."),
    "venue": ("Name of the match stadium", "Nominal category", "Venue name", "58 venues; names may require standardisation."),
    "team1": ("First team in the match", "Nominal category", "Team name", "Renamed franchises should be harmonised."),
    "team2": ("Second team in the match", "Nominal category", "Team name", "Renamed franchises should be harmonised."),
    "toss_winner": ("Team that won the toss", "Nominal category", "Team name", "Compare against winner for toss-effect analysis."),
    "toss_decision": ("Toss winner's choice", "Nominal category", "bat or field", "Two categories; field is the most frequent."),
    "winner": ("Team that won the match", "Nominal category", "Team name", "5 missing values (0.46%), mainly no-result/tie context."),
    "result": ("How the match ended", "Nominal category", "runs, wickets, tie, no result", "Ties and no-results need exclusion or separate handling."),
    "result_margin": ("Winning margin", "Discrete numeric", "Runs or wickets", "19 missing values (1.74%); unit depends on result type."),
    "target_runs": ("Target score or team target", "Discrete numeric", "Runs", "3 missing values (0.27%); both target fields may be absent together."),
    "target_overs": ("Target or match overs", "Continuous numeric", "Overs", "3 missing values (0.27%); range 5–20 with no negative values."),
    "super_over": ("Whether a Super Over occurred", "Nominal category", "Y/N flag", "14 matches are marked Y; confirm tie/Super Over records."),
    "method": ("Match result method", "Nominal category", "Method code", "1074 missing values (98.08%); mostly D/L not applicable."),
    "umpire1": ("On-field umpire 1", "Nominal category", "Person name", "High cardinality; useful for audit, not primary performance measure."),
    "umpire2": ("On-field umpire 2", "Nominal category", "Person name", "High cardinality; useful for audit, not primary performance measure."),
}

DELIVERY_DICTIONARY = {
    "match_id": ("Identifier linking delivery to a match", "ID / foreign key", "Match ID", "Repeats for each ball; not a unique row identifier."),
    "inning": ("Innings number", "Discrete numeric", "Innings number", "161 rows use innings 3–6; likely Super Overs."),
    "batting_team": ("Team batting on this delivery", "Nominal category", "Team name", "Team-name variants may need harmonisation."),
    "bowling_team": ("Team bowling on this delivery", "Nominal category", "Team name", "Team-name variants may need harmonisation."),
    "over": ("Over number", "Discrete numeric", "Over index", "Range 0–19 in this file; no 20+ rows found."),
    "ball": ("Ball number within the over", "Discrete numeric", "Ball number", "9,340 values above 6 are usually wides/no-balls; confirm context."),
    "batter": ("Batter facing the delivery", "Nominal category", "Player name", "Some players need spelling/identity checks."),
    "bowler": ("Bowler delivering the ball", "Nominal category", "Player name", "Some players need spelling/identity checks."),
    "non_striker": ("Batter at the non-striker end", "Nominal category", "Player name", "Rarely needed for wickets/runs metrics."),
    "batsman_runs": ("Runs credited to the batter", "Discrete numeric", "Runs", "Range 0–6; no negative or above-6 values found."),
    "extra_runs": ("Runs credited as extras", "Discrete numeric", "Runs", "Usually 0–1; maximum observed is 7."),
    "total_runs": ("Batter runs plus extras", "Discrete numeric", "Runs", "Range 0–7; should reconcile with batter_runs + extra_runs."),
    "extras_type": ("Type of extra", "Nominal category", "Extra code", "246,795 missing values (94.59%); only extra deliveries have values."),
    "is_wicket": ("Wicket indicator", "Discrete numeric / binary", "0 or 1", "Valid 0/1 values; 12,950 wickets recorded."),
    "player_dismissed": ("Player dismissed on a wicket delivery", "Nominal category", "Player name", "247,970 missing values (95.04%), structural for non-wicket deliveries."),
    "dismissal_kind": ("Type of dismissal", "Nominal category", "Dismissal code", "247,970 missing values (95.04%), structural for non-wicket deliveries."),
    "fielder": ("Fielder involved in the dismissal", "Nominal category", "Player name", "251,566 missing values (96.41%); 3,596 wickets have no fielder."),
}


def build_data_dictionary(frame, definitions):
    missing = frame.isna().sum()
    rows = []
    for column in frame.columns:
        if column in definitions:
            meaning, data_type, unit, problem = definitions[column]
        else:
            if "_missing_flag" in column:
                meaning, data_type, unit, problem = "Missing-value indicator", "Binary cleaning flag", "0 or 1", "True marks rows that contain the original missing value."
            elif "_range_flag" in column:
                meaning, data_type, unit, problem = "Numeric range-check indicator", "Binary cleaning flag", "0 or 1", "True marks rows outside the configured cricket range."
            elif column == "season_year":
                meaning, data_type, unit, problem = "Numeric season year", "Discrete numeric", "Year", "Derived from season labels; 2007/08 becomes 2008."
            else:
                meaning, data_type, unit, problem = "Cleaned derived column", "Derived field", "Dataset-specific", "Added during cleaning; review before modelling."
        rows.append({
            "column": column,
            "meaning": meaning,
            "type": data_type,
            "unit": unit,
            "problems": problem,
            "missing": int(missing[column]),
            "missingPct": round(missing[column] / len(frame) * 100, 2),
        })
    return rows


missing_patterns = {
    "matches": {
        "winnerAndPlayerMissingTogether": int((matches["winner"].isna() & matches["player_of_match"].isna()).sum()),
        "targetsMissingTogether": int((matches["target_runs"].isna() & matches["target_overs"].isna()).sum()),
    },
    "deliveries": {
        "wicketFieldsMissingTogether": int((deliveries["player_dismissed"].isna() & deliveries["dismissal_kind"].isna()).sum()),
        "fielderMissingOnWickets": int(((deliveries["is_wicket"] == 1) & deliveries["fielder"].isna()).sum()),
        "wicketsMissingDismissedPlayer": int(((deliveries["is_wicket"] == 1) & deliveries["player_dismissed"].isna()).sum()),
    },
}


frontend_report_dir = BASE_DIR / "frontend" / "public" / "reports"
frontend_report_dir.mkdir(parents=True, exist_ok=True)
for report_name in ("matches_profiling.html", "deliveries_profiling.html"):
    shutil.copy2(BASE_DIR / "reports" / report_name, frontend_report_dir / report_name)

ydata_comparison = json.loads((BASE_DIR / "reports" / "profiling_comparison.json").read_text(encoding="utf-8"))
cleaning_summary = json.loads((BASE_DIR / "cleaned" / "cleaning_before_after.json").read_text(encoding="utf-8"))
cleaning_log = pd.read_csv(BASE_DIR / "cleaned" / "cleaning_log.csv").fillna("")
distribution_summary = json.loads((BASE_DIR / "distributions" / "distribution_summary.json").read_text(encoding="utf-8"))
statistics_summary = json.loads((BASE_DIR / "statistics" / "statistics_summary.json").read_text(encoding="utf-8"))
frontend_statistics_dir = BASE_DIR / "frontend" / "public" / "statistics" / "plots"
frontend_statistics_dir.mkdir(parents=True, exist_ok=True)
for plot in (BASE_DIR / "statistics" / "plots").glob("*.png"):
    shutil.copy2(plot, frontend_statistics_dir / plot.name)
frontend_plot_dir = BASE_DIR / "frontend" / "public" / "distributions" / "plots"
frontend_plot_dir.mkdir(parents=True, exist_ok=True)
for plot in (BASE_DIR / "distributions" / "plots").glob("*.png"):
    shutil.copy2(plot, frontend_plot_dir / plot.name)
plot_manifest = json.loads((BASE_DIR / "distributions" / "plot_manifest.json").read_text(encoding="utf-8"))
correlation_plot_dir = BASE_DIR / "frontend" / "public" / "correlations" / "plots"
correlation_plot_dir.mkdir(parents=True, exist_ok=True)
for plot in (BASE_DIR / "correlations" / "plots").glob("*.png"):
    shutil.copy2(plot, correlation_plot_dir / plot.name)
statistics_summary = json.loads((BASE_DIR / "statistics" / "statistics_summary.json").read_text(encoding="utf-8"))
correlation_summary = json.loads((BASE_DIR / "correlations" / "correlation_summary.json").read_text(encoding="utf-8"))
correlation_plot_dir = BASE_DIR / "frontend" / "public" / "correlations" / "plots"
correlation_plot_dir.mkdir(parents=True, exist_ok=True)
for plot in (BASE_DIR / "correlations" / "plots").glob("*.png"):
    shutil.copy2(plot, correlation_plot_dir / plot.name)
correlation_summary["plots"] = [
    {"name": plot.stem, "path": f"correlations/plots/{plot.name}"}
    for plot in sorted((BASE_DIR / "correlations" / "plots").glob("*.png"))
]
frontend_stats_dir = BASE_DIR / "frontend" / "public" / "statistics" / "plots"
frontend_stats_dir.mkdir(parents=True, exist_ok=True)
for plot in (BASE_DIR / "statistics" / "plots").glob("*.png"):
    shutil.copy2(plot, frontend_stats_dir / plot.name)

season_profile = matches["season"]
season_counts = season_profile.value_counts()
city_profile = matches["city"]
city_counts = city_profile.value_counts()
venue_profile = matches["venue"]
venue_counts = venue_profile.value_counts()
toss_winner_profile = matches["toss_winner"]
toss_winner_counts = toss_winner_profile.value_counts()
toss_decision_profile = matches["toss_decision"]
toss_decision_counts = toss_decision_profile.value_counts()
winner_profile = matches["winner"]
winner_counts = winner_profile.value_counts()
result_margin_profile = matches["result_margin"]
result_margin_counts = result_margin_profile.value_counts()
player_of_match_profile = matches["player_of_match"]
player_of_match_counts = player_of_match_profile.value_counts()
batter_profile = deliveries["batter"]
batter_counts = batter_profile.value_counts()

per_batter = pd.read_csv(BASE_DIR / "shaped" / "per_batter.csv")
per_season = pd.read_csv(BASE_DIR / "shaped" / "per_season.csv")
death_bowlers = pd.read_csv(BASE_DIR / "shaped" / "death_over_bowlers.csv")
team_season = pd.read_csv(BASE_DIR / "shaped" / "team_season_summary.csv")
match_innings = pd.read_csv(BASE_DIR / "shaped" / "match_innings_summary.csv")
manipulation_summary = json.loads((BASE_DIR / "shaped" / "manipulation_summary.json").read_text(encoding="utf-8"))
chart_summary = json.loads((BASE_DIR / "visualisations" / "chart_summary.json").read_text(encoding="utf-8"))
extra_pages = json.loads((BASE_DIR / "extra_pages" / "extra_pages.json").read_text(encoding="utf-8"))

payload = {
    "seasons": seasons,
    "teams": teams,
    "dataRange": [seasons[0], seasons[-1]],
    "focusedProfiles": {
        "season": {
            "dtype": str(season_profile.dtype),
            "missing": int(season_profile.isna().sum()),
            "missingPct": round(season_profile.isna().mean() * 100, 2),
            "unique": int(season_profile.nunique(dropna=True)),
            "first": seasons[0],
            "last": seasons[-1],
            "top": str(season_counts.index[0]),
            "topFrequency": int(season_counts.iloc[0]),
            "valueCounts": [{"season": str(season), "matches": int(count)} for season, count in season_profile.value_counts().sort_index().items()],
        },
        "city": {
            "dtype": str(city_profile.dtype),
            "missing": int(city_profile.isna().sum()),
            "missingPct": round(city_profile.isna().mean() * 100, 2),
            "unique": int(city_profile.nunique(dropna=True)),
            "top": str(city_counts.index[0]),
            "topFrequency": int(city_counts.iloc[0]),
            "valueCounts": [{"city": str(city), "matches": int(count)} for city, count in city_profile.value_counts().head(10).items()],
        },
        "venue": {
            "dtype": str(venue_profile.dtype),
            "missing": int(venue_profile.isna().sum()),
            "missingPct": round(venue_profile.isna().mean() * 100, 2),
            "unique": int(venue_profile.nunique(dropna=True)),
            "top": str(venue_counts.index[0]),
            "topFrequency": int(venue_counts.iloc[0]),
            "valueCounts": [{"venue": str(venue), "matches": int(count)} for venue, count in venue_profile.value_counts().head(10).items()],
        },
        "toss_winner": {
            "dtype": str(toss_winner_profile.dtype),
            "missing": int(toss_winner_profile.isna().sum()),
            "missingPct": round(toss_winner_profile.isna().mean() * 100, 2),
            "unique": int(toss_winner_profile.nunique(dropna=True)),
            "top": str(toss_winner_counts.index[0]),
            "topFrequency": int(toss_winner_counts.iloc[0]),
            "valueCounts": [{"team": str(team), "tossWins": int(count)} for team, count in toss_winner_profile.value_counts().head(10).items()],
        },
        "toss_decision": {
            "dtype": str(toss_decision_profile.dtype),
            "missing": int(toss_decision_profile.isna().sum()),
            "missingPct": round(toss_decision_profile.isna().mean() * 100, 2),
            "unique": int(toss_decision_profile.nunique(dropna=True)),
            "top": str(toss_decision_counts.index[0]),
            "topFrequency": int(toss_decision_counts.iloc[0]),
            "topPct": round(toss_decision_counts.iloc[0] / len(toss_decision_profile.dropna()) * 100, 2),
            "valueCounts": [{"decision": str(decision), "matches": int(count)} for decision, count in toss_decision_profile.value_counts().items()],
        },
        "winner": {
            "dtype": str(winner_profile.dtype),
            "missing": int(winner_profile.isna().sum()),
            "missingPct": round(winner_profile.isna().mean() * 100, 2),
            "unique": int(winner_profile.nunique(dropna=True)),
            "top": str(winner_counts.index[0]),
            "topFrequency": int(winner_counts.iloc[0]),
            "valueCounts": [{"team": str(team), "wins": int(count)} for team, count in winner_profile.value_counts().head(10).items()],
        },
        "result_margin": {
            "dtype": str(result_margin_profile.dtype),
            "missing": int(result_margin_profile.isna().sum()),
            "missingPct": round(result_margin_profile.isna().mean() * 100, 2),
            "unique": int(result_margin_profile.nunique(dropna=True)),
            "min": float(result_margin_profile.min()),
            "max": float(result_margin_profile.max()),
            "top": float(result_margin_counts.index[0]),
            "topFrequency": int(result_margin_counts.iloc[0]),
            "valueCounts": [{"margin": float(margin), "matches": int(count)} for margin, count in result_margin_profile.value_counts().head(10).items()],
        },
        "deliveries_batter": {
            "dtype": str(batter_profile.dtype),
            "missing": int(batter_profile.isna().sum()),
            "missingPct": round(batter_profile.isna().mean() * 100, 2),
            "unique": int(batter_profile.nunique(dropna=True)),
            "top": str(batter_counts.index[0]),
            "topFrequency": int(batter_counts.iloc[0]),
            "valueCounts": [{"batter": str(batter), "deliveries": int(count)} for batter, count in batter_profile.value_counts().head(10).items()],
        },
        "player_of_match": {
            "dtype": str(player_of_match_profile.dtype),
            "missing": int(player_of_match_profile.isna().sum()),
            "missingPct": round(player_of_match_profile.isna().mean() * 100, 2),
            "unique": int(player_of_match_profile.nunique(dropna=True)),
            "top": str(player_of_match_counts.index[0]),
            "topFrequency": int(player_of_match_counts.iloc[0]),
            "valueCounts": [{"player": str(player), "awards": int(count)} for player, count in player_of_match_profile.value_counts().head(10).items()],
        },
    },
    "profiles": {
        "matches": build_profile(matches, MATCH_CLASSIFICATIONS),
        "deliveries": build_profile(deliveries, DELIVERY_CLASSIFICATIONS),
    },
    "dataDictionary": {
        "matches": build_data_dictionary(matches, MATCH_DICTIONARY),
        "deliveries": build_data_dictionary(deliveries, DELIVERY_DICTIONARY),
    },
    "ydataProfile": ydata_comparison,
    "distributions": {**distribution_summary, "plotManifest": plot_manifest},
    "statistics": statistics_summary,
    "charts": chart_summary,
    "extraPages": extra_pages,
    "correlations": correlation_summary,
    "cleaning": {
        "summary": cleaning_summary,
        "log": cleaning_log.to_dict(orient="records"),
    },
    "missingSummary": {
        "matches": missing_summary(matches),
        "deliveries": missing_summary(deliveries),
        "patterns": missing_patterns,
    },
    "categoricalSummaries": {
        "matches": categorical_summary(matches),
        "deliveries": categorical_summary(deliveries),
    },
    "numericSummaries": {
        "matches": numeric_summary(matches, excluded_columns=("id",), valid_ranges={
            "result_margin": (0, 300, "Cannot be negative; high values should be checked against the winning margin unit."),
            "target_runs": (0, 500, "T20 target total should not be negative or implausibly high."),
            "target_overs": (0, 20, "Target overs should be between 0 and 20 for a standard IPL match."),
        }),
        "deliveries": numeric_summary(deliveries, excluded_columns=("match_id",), valid_ranges={
            "inning": (1, 2, "Rows in innings 3–6 are likely Super Overs; verify match-level context."),
            "over": (0, 19, "Standard IPL overs 0–19; reduced overs or extra notation should be verified."),
            "ball": (1, 6, "Values above 6 are usually extras such as wides or no-balls."),
            "batsman_runs": (0, 6, "Cannot be negative; values above 6 are unusual."),
            "extra_runs": (0, 7, "Check values above normal extras; the max must match delivery context."),
            "total_runs": (0, 7, "The delivery total should be non-negative and should reconcile to batter + extras."),
            "is_wicket": (0, 1, "Expected binary flag: 0 or 1."),
        }),
    },
    "duplicates": {
        "matchesExactRows": int(matches.duplicated().sum()),
        "matchesDuplicateIds": int(matches.duplicated(subset=["id"]).sum()),
        "deliveriesExactRows": int(deliveries.duplicated().sum()),
        "deliveriesDuplicateMatchIds": int(deliveries.duplicated(subset=["match_id"]).sum()),
        "deliveriesDuplicateBallKeys": int(deliveries.duplicated(subset=["match_id", "inning", "over", "ball"]).sum()),
    },
    "manipulation": {
        "summary": manipulation_summary,
        "topBatters": per_batter.nlargest(10, "runs")[["batter","balls","runs","strike_rate","average","sixes","dismissals"]].fillna(0).round({"strike_rate":2,"average":2}).to_dict(orient="records"),
        "seasons": per_season[["season","season_year","matches","sixes","average_first_innings_score","first_innings_matches"]].round({"average_first_innings_score":2}).fillna(0).to_dict(orient="records"),
        "deathBowlers": death_bowlers.nlargest(10, "wickets")[["bowler","death_balls","runs_conceded","wickets","economy"]].round({"economy":2}).to_dict(orient="records"),
        "teamSeasonPivot": team_season.pivot(index="batting_team", columns="season_year", values="runs").fillna(0).round().astype(int).reset_index().rename(columns={"batting_team":"team"}).head(20).to_dict(orient="records"),
        "topInnings": match_innings.nlargest(10, "runs")[["match_id","inning","batting_team","runs","balls","wickets","run_rate"]].round({"run_rate":2}).to_dict(orient="records"),
    },
    "tableShape": {
        "matches": {"rows": len(matches), "columns": len(matches.columns), "memoryBytes": int(matches.memory_usage(deep=True).sum())},
        "deliveries": {"rows": len(deliveries), "columns": len(deliveries.columns), "memoryBytes": int(deliveries.memory_usage(deep=True).sum())},
    },
    "slices": slices,
}

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
OUTPUT_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")
print(f"Wrote {OUTPUT_FILE.relative_to(BASE_DIR)}: {OUTPUT_FILE.stat().st_size:,} bytes")
