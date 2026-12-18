from pathlib import Path
import json

import numpy as np
import pandas as pd
from scipy import stats

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "correlations"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

matches = pd.read_csv(BASE_DIR / "cleaned" / "matches_cleaned.csv")
deliveries = pd.read_csv(BASE_DIR / "cleaned" / "deliveries_cleaned.csv")
per_batter = pd.read_csv(BASE_DIR / "shaped" / "per_batter.csv")
match_innings = pd.read_csv(BASE_DIR / "shaped" / "match_innings_summary.csv")

numeric_candidates = matches[["result_margin", "target_runs", "target_overs", "season_year"]].dropna()
pearson = numeric_candidates.corr(method="pearson")
spearman = numeric_candidates.corr(method="spearman")


def strength(r):
    absolute = abs(r)
    if absolute >= .7:
        return "strong"
    if absolute >= .4:
        return "moderate"
    if absolute >= .2:
        return "weak"
    return "very weak"


def corr_pairs(frame, method):
    rows = []
    columns = frame.columns
    for i, left in enumerate(columns):
        for right in columns[i + 1:]:
            pair = frame[[left, right]].dropna()
            if len(pair) < 3:
                continue
            if method == "pearson":
                r, p = stats.pearsonr(pair[left], pair[right])
            else:
                r, p = stats.spearmanr(pair[left], pair[right])
            rows.append({
                "left": left,
                "right": right,
                "r": round(float(r), 4),
                "p": float(p),
                "abs_r": round(abs(float(r)), 4),
                "strength": strength(float(r)),
            })
    return sorted(rows, key=lambda row: row["abs_r"], reverse=True)


pearson_pairs = corr_pairs(numeric_candidates, "pearson")
spearman_pairs = corr_pairs(numeric_candidates, "spearman")

numeric_vs_category = []
for category in ["toss_decision", "result"]:
    group = matches[[category, "result_margin"]].dropna()
    means = group.groupby(category)["result_margin"].agg(["count", "mean", "median", "std"]).reset_index()
    numeric_vs_category.append({
        "numeric": "result_margin",
        "category": category,
        "groups": means.to_dict(orient="records"),
    })

cross = pd.crosstab(matches["toss_decision"], matches["result"])
chi2, chi_p, dof, expected = stats.chi2_contingency(cross)
n = cross.values.sum()
cramers_v = np.sqrt(chi2 / (n * (min(cross.shape) - 1)))
cross_row_pct = cross.div(cross.sum(axis=1), axis=0).round(4)


qualified_batters = per_batter.loc[per_batter["balls"] >= 500].copy()
qualified_batters["average"] = pd.to_numeric(qualified_batters["average"], errors="coerce")
qualified_batters["strike_rate"] = pd.to_numeric(qualified_batters["strike_rate"], errors="coerce")
qualified_batters = qualified_batters.dropna(subset=["average", "strike_rate"])
pearson_sr, pearson_sr_p = stats.pearsonr(qualified_batters["strike_rate"], qualified_batters["average"])
spearman_sr, spearman_sr_p = stats.spearmanr(qualified_batters["strike_rate"], qualified_batters["average"])

first_innings = match_innings.loc[match_innings["inning"] == 1, ["match_id", "runs"]].rename(columns={"runs": "average_score"})
venue_data = first_innings.merge(
    matches[["id", "venue", "winner", "toss_winner", "toss_decision", "team1", "team2"]],
    left_on="match_id",
    right_on="id",
    how="left",
)
venue_data["batting_first_team"] = np.where(
    venue_data["toss_decision"] == "bat",
    venue_data["toss_winner"],
    np.where(venue_data["team1"] == venue_data["toss_winner"], venue_data["team2"], venue_data["team1"]),
)
venue_data["batting_first_won"] = venue_data["winner"].eq(venue_data["batting_first_team"])
venue_data = venue_data.dropna(subset=["venue"])
venue_summary = venue_data.groupby("venue").agg(
    matches=("match_id", "nunique"),
    average_score=("average_score", "mean"),
    batting_first_win_pct=("batting_first_won", "mean"),
).reset_index()
venue_summary["batting_first_win_pct"] = venue_summary["batting_first_win_pct"] * 100
venue_summary = venue_summary.loc[venue_summary["matches"] >= 10].sort_values("average_score", ascending=False)

venue_pearson = venue_summary[["average_score", "batting_first_win_pct"]].corr(method="pearson").iloc[0, 1]
venue_spearman = venue_summary[["average_score", "batting_first_win_pct"]].corr(method="spearman").iloc[0, 1]

pair_plot_columns = ["result_margin", "target_runs", "target_overs", "season_year"]
pair_plot = matches[pair_plot_columns].dropna()

multicollinear = []
for row in pearson_pairs:
    if row["abs_r"] > .8:
        multicollinear.append({**row, "note": "Flag before modelling"})

payload = {
    "numeric": {
        "pearson": pearson.round(4).to_dict(),
        "spearman": spearman.round(4).to_dict(),
        "pearsonPairs": pearson_pairs,
        "spearmanPairs": spearman_pairs,
    },
    "numericVsCategory": numeric_vs_category,
    "categoryVsCategory": {
        "row": "toss_decision",
        "column": "result",
        "counts": cross.to_dict(),
        "rowPercent": cross_row_pct.to_dict(),
        "chi2": round(float(chi2), 4),
        "p": float(chi_p),
        "cramers_v": round(float(cramers_v), 4),
        "dof": int(dof),
    },
    "batterStrikeRateAverage": {
        "qualified_batters": int(len(qualified_batters)),
        "threshold_balls": 500,
        "pearson_r": round(float(pearson_sr), 4),
        "pearson_p": float(pearson_sr_p),
        "spearman_r": round(float(spearman_sr), 4),
        "spearman_p": float(spearman_sr_p),
        "data": qualified_batters[["batter", "balls", "strike_rate", "average"]].sort_values("balls", ascending=False).head(125).round({"strike_rate": 2, "average": 2}).to_dict(orient="records"),
    },
    "venueRelationships": {
        "eligible_venues": int(len(venue_summary)),
        "pearson_r": round(float(venue_pearson), 4) if not pd.isna(venue_pearson) else None,
        "spearman_r": round(float(venue_spearman), 4) if not pd.isna(venue_spearman) else None,
        "data": venue_summary.round({"average_score": 2, "batting_first_win_pct": 2}).to_dict(orient="records"),
    },
    "pairPlotColumns": pair_plot_columns,
    "multicollinearity": multicollinear,
    "correlationCautions": [
        {"pair": f"{row['left']} vs {row['right']}", "line": f"Correlation, not proof of cause, because the observed pattern may be influenced by season, team strength, venue, or result type."}
        for row in pearson_pairs[:10]
    ],
}

(OUTPUT_DIR / "correlation_summary.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
pearson.round(4).to_csv(OUTPUT_DIR / "pearson_heatmap.csv")
spearman.round(4).to_csv(OUTPUT_DIR / "spearman_heatmap.csv")
pd.DataFrame(pearson_pairs).to_csv(OUTPUT_DIR / "top_pearson_pairs.csv", index=False)
pd.DataFrame(spearman_pairs).to_csv(OUTPUT_DIR / "top_spearman_pairs.csv", index=False)
venue_summary.to_csv(OUTPUT_DIR / "venue_relationships.csv", index=False)
qualified_batters.to_csv(OUTPUT_DIR / "qualified_batter_relationship.csv", index=False)

print(json.dumps({
    "topPearson": pearson_pairs[:10],
    "topSpearman": spearman_pairs[:10],
    "strikeRateAverage": payload["batterStrikeRateAverage"],
    "venue": payload["venueRelationships"],
    "multicollinearity": multicollinear,
}, indent=2))
