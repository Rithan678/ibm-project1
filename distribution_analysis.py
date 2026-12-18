from pathlib import Path
import json

import numpy as np
import pandas as pd
from scipy import stats

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "distributions"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

matches = pd.read_csv(BASE_DIR / "cleaned" / "matches_cleaned.csv")
deliveries = pd.read_csv(BASE_DIR / "cleaned" / "deliveries_cleaned.csv")
match_innings = pd.read_csv(BASE_DIR / "shaped" / "match_innings_summary.csv")
per_batter = pd.read_csv(BASE_DIR / "shaped" / "per_batter.csv")

first_innings = (
    match_innings.loc[match_innings["inning"] == 1, ["match_id", "runs", "batting_team", "bowling_team"]]
    .rename(columns={"runs": "first_innings_total"})
)

numeric_sources = {
    "matches": matches[["result_margin", "target_runs", "target_overs", "season_year"]],
    "deliveries": deliveries[["inning", "over", "ball", "batsman_runs", "extra_runs", "total_runs", "is_wicket"]],
    "per_batter": per_batter[["balls", "runs", "fours", "sixes", "dismissals", "matches", "strike_rate", "average", "boundary_pct"]],
    "first_innings": first_innings[["first_innings_total"]],
}


def skew_label(value):
    if pd.isna(value):
        return "unknown"
    if abs(value) < 0.5:
        return "symmetric"
    if value > 0:
        return "right skewed"
    return "left skewed"


def numeric_profile(series, column_name):
    clean = pd.to_numeric(series, errors="coerce").dropna().astype(float)
    if clean.empty:
        return {
            "column": column_name,
            "count": 0,
            "mean": None,
            "median": None,
            "mode": None,
            "std": None,
            "iqr": None,
            "min": None,
            "max": None,
            "skewness": None,
            "kurtosis": None,
            "skew_label": "unknown",
            "normaltest_p": None,
            "normal_label": "insufficient data",
            "iqr_outlier_count": 0,
            "z3_outlier_count": 0,
            "log_transform_applied": False,
            "sqrt_transform_applied": False,
        }

    q1 = clean.quantile(0.25)
    q3 = clean.quantile(0.75)
    iqr = q3 - q1
    iqr_mask = (clean < q1 - 1.5 * iqr) | (clean > q3 + 1.5 * iqr)
    z = np.abs(stats.zscore(clean, ddof=0))
    z_mask = z > 3
    skewness = float(clean.skew())

    normal_p = None
    normal_label = "insufficient data"
    if len(clean) >= 8:
        try:
            normal_p = float(stats.normaltest(clean).pvalue)
            normal_label = "normal" if normal_p >= 0.05 else "not normal"
        except (ValueError, FloatingPointError):
            normal_p = None

    mode_values = clean.mode()

    return {
        "column": column_name,
        "count": int(len(clean)),
        "mean": round(float(clean.mean()), 4),
        "median": round(float(clean.median()), 4),
        "mode": round(float(mode_values.iloc[0]), 4) if not mode_values.empty else None,
        "std": round(float(clean.std()), 4),
        "iqr": round(float(iqr), 4),
        "min": round(float(clean.min()), 4),
        "max": round(float(clean.max()), 4),
        "skewness": round(skewness, 4),
        "kurtosis": round(float(clean.kurt()), 4),
        "skew_label": skew_label(skewness),
        "normaltest_p": round(normal_p, 8) if normal_p is not None else None,
        "normal_label": normal_label,
        "iqr_outlier_count": int(iqr_mask.sum()),
        "z3_outlier_count": int(z_mask.sum()),
        "log_transform_applied": bool(abs(skewness) > 1 and bool((clean > 0).all())),
        "sqrt_transform_applied": bool(abs(skewness) > 1 and bool((clean >= 0).all())),
    }


numeric_metrics = {}
for source_name, frame in numeric_sources.items():
    numeric_metrics[source_name] = [
        numeric_profile(frame[column], column)
        for column in frame.columns
    ]

for source_name, frame in numeric_sources.items():
    for column in frame.columns:
        clean = pd.to_numeric(frame[column], errors="coerce")
        clean = clean.dropna()
        if clean.empty:
            continue
        q1 = clean.quantile(0.25)
        q3 = clean.quantile(0.75)
        iqr = q3 - q1
        iqr_mask = (clean < q1 - 1.5 * iqr) | (clean > q3 + 1.5 * iqr)
        z_mask = np.abs(stats.zscore(clean, ddof=0)) > 3
        outlier_table = pd.DataFrame({
            "value": clean.loc[iqr_mask | z_mask].tolist(),
            "rule": ["IQR or z>3" for _ in range(int((iqr_mask | z_mask).sum()))],
        })
        outlier_table.to_csv(OUTPUT_DIR / f"{source_name}_{column}_outliers.csv", index=False)


categorical_sources = {
    "matches": matches[["season", "city", "match_type", "toss_decision", "toss_winner", "winner", "result", "super_over"]],
    "deliveries": deliveries[["batting_team", "bowling_team", "batter", "bowler", "extras_type", "is_wicket", "dismissal_kind", "fielder"]],
}

categorical_summaries = {}
for source_name, frame in categorical_sources.items():
    categorical_summaries[source_name] = []
    for column in frame.columns:
        counts = frame[column].astype("string").fillna("(Missing)").value_counts()
        if len(counts) > 12:
            top = counts.head(12)
            rare_count = counts.iloc[12:].sum()
            grouped = top.copy()
            if rare_count:
                grouped["Other"] = rare_count
        else:
            grouped = counts
        total = int(grouped.sum())
        categorical_summaries[source_name].append({
            "column": column,
            "values": [
                {"value": str(value), "count": int(count), "pct": round(int(count) / total * 100, 2)}
                for value, count in grouped.items()
            ],
        })

first_innings_histogram = {
    "bin_count": 20,
    "min": float(first_innings["first_innings_total"].min()),
    "max": float(first_innings["first_innings_total"].max()),
}
runs_per_ball = (
    deliveries["batsman_runs"]
    .value_counts()
    .sort_index()
    .rename_axis("batsman_runs")
    .reset_index(name="count")
)
runs_per_ball["pct"] = (runs_per_ball["count"] / len(deliveries) * 100).round(2)

first_innings_summary = numeric_profile(first_innings["first_innings_total"], "first_innings_total")
runs_per_ball_summary = numeric_profile(deliveries["batsman_runs"], "batsman_runs")

payload = {
    "numericMetrics": numeric_metrics,
    "categoricalSummaries": categorical_summaries,
    "firstInnings": {
        "summary": first_innings_summary,
        "histogram": first_innings_histogram,
        "values": first_innings[["first_innings_total", "batting_team", "bowling_team"]].dropna().to_dict(orient="records"),
    },
    "runsPerBall": {
        "summary": runs_per_ball_summary,
        "distribution": runs_per_ball.to_dict(orient="records"),
    },
}

(OUTPUT_DIR / "distribution_summary.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
first_innings.to_csv(OUTPUT_DIR / "first_innings_totals.csv", index=False)
runs_per_ball.to_csv(OUTPUT_DIR / "runs_per_ball_distribution.csv", index=False)

print(json.dumps({
    "first_innings": first_innings_summary,
    "runs_per_ball": runs_per_ball_summary,
    "runs_per_ball_distribution": runs_per_ball.to_dict(orient="records"),
}, indent=2))
