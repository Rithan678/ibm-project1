from pathlib import Path
import json

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "extra_pages"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

matches = pd.read_csv(BASE_DIR / "cleaned" / "matches_cleaned.csv")
deliveries = pd.read_csv(BASE_DIR / "cleaned" / "deliveries_cleaned.csv")

batter_summary = deliveries.groupby("batter", observed=True).agg(
    runs=("batsman_runs", "sum"),
    balls=("ball", "count"),
    fours=("batsman_runs", lambda values: (values == 4).sum()),
    sixes=("batsman_runs", lambda values: (values == 6).sum()),
    dismissals=("is_wicket", lambda values: int(values.sum())),
)
match_ids_by_batter = deliveries.groupby("batter", observed=True)["match_id"].nunique()
batter_summary["matches"] = match_ids_by_batter
batter_summary["strike_rate"] = batter_summary["runs"] / batter_summary["balls"] * 100
batter_summary["average"] = batter_summary["runs"] / batter_summary["dismissals"].replace(0, pd.NA)

bowler_summary = deliveries.groupby("bowler", observed=True).agg(
    balls=("ball", "count"),
    runs_conceded=("total_runs", "sum"),
    wickets=("is_wicket", "sum"),
)
bowler_summary["economy"] = bowler_summary["runs_conceded"] / (bowler_summary["balls"] / 6)

player_cards = []
for player in sorted(set(deliveries["batter"].dropna()).union(deliveries["bowler"].dropna())):
    batter = batter_summary.loc[player].to_dict() if player in batter_summary.index else {}
    bowler = bowler_summary.loc[player].to_dict() if player in bowler_summary.index else {}
    player_cards.append({
        "player": player,
        "batter": {
            "matches": int(batter.get("matches", 0)),
            "runs": int(batter.get("runs", 0)),
            "balls": int(batter.get("balls", 0)),
            "strike_rate": round(float(batter.get("strike_rate", 0)), 2),
            "average": None if pd.isna(batter.get("average", pd.NA)) else round(float(batter.get("average", 0)), 2),
            "fours": int(batter.get("fours", 0)),
            "sixes": int(batter.get("sixes", 0)),
        },
        "bowler": {
            "balls": int(bowler.get("balls", 0)),
            "runs_conceded": int(bowler.get("runs_conceded", 0)),
            "wickets": int(bowler.get("wickets", 0)),
            "economy": None if pd.isna(bowler.get("economy", pd.NA)) else round(float(bowler.get("economy", 0)), 2),
        },
    })

venue_payload = []
for venue, venue_matches in matches.dropna(subset=["winner", "toss_winner"]).groupby("venue", observed=True):
    toss_winner_won = venue_matches["winner"].eq(venue_matches["toss_winner"])
    venue_payload.append({
        "venue": venue,
        "matches_with_result": int(len(venue_matches)),
        "toss_winner_wins": int(toss_winner_won.sum()),
        "toss_winner_win_pct": round(float(toss_winner_won.mean() * 100), 2),
    })
venue_payload = sorted(venue_payload, key=lambda row: (row["matches_with_result"], row["toss_winner_win_pct"]), reverse=True)

team_payload = []
for team in sorted(set(matches[["team1", "team2"]].stack().dropna())):
    team_matches = matches[(matches["team1"] == team) | (matches["team2"] == team)].dropna(subset=["winner"])
    wins = int((team_matches["winner"] == team).sum())
    team_payload.append({
        "team": team,
        "matches": int(len(team_matches)),
        "wins": wins,
        "win_pct": round(wins / len(team_matches) * 100, 2) if len(team_matches) else 0,
    })
team_payload = sorted(team_payload, key=lambda row: row["wins"], reverse=True)

payload = {
    "players": player_cards,
    "teams": team_payload,
    "venues": venue_payload,
}

(OUTPUT_DIR / "extra_pages.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
print(json.dumps({"players": len(player_cards), "teams": len(team_payload), "venues": len(venue_payload)}, indent=2))
