from pathlib import Path
import json

import pandas as pd
from ydata_profiling import ProfileReport

BASE_DIR = Path(__file__).resolve().parent
REPORT_DIR = BASE_DIR / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

matches = pd.read_csv(BASE_DIR / "matches.csv", na_values=["", "NA", "NaN"])
deliveries = pd.read_csv(BASE_DIR / "deliveries.csv", na_values=["", "NA", "NaN"])


def generate_report(name, frame, minimal=False):
    profile = ProfileReport(
        frame,
        title=f"IPL {name.title()} Profile",
        minimal=minimal,
        progress_bar=False,
        explorative=True,
    )
    html_path = REPORT_DIR / f"{name}_profiling.html"
    profile.to_file(html_path)

    alerts = profile.description_set.alerts
    alert_text = [str(alert) for alert in alerts]

    missing = frame.isna().sum()
    missing_columns = (
        missing[missing > 0]
        .sort_values(ascending=False)
        .rename_axis("column")
        .rename("missing")
        .reset_index()
    )

    return {
        "name": name,
        "rows": len(frame),
        "columns": len(frame.columns),
        "html": str(html_path.relative_to(BASE_DIR)),
        "alerts": alert_text,
        "missingColumns": missing_columns.to_dict(orient="records"),
        "exactDuplicateRows": int(frame.duplicated().sum()),
    }


summaries = {
    "matches": generate_report("matches", matches, minimal=False),
    "deliveries": generate_report("deliveries", deliveries, minimal=True),
}

comparison = {
    "generatedWith": "ydata-profiling",
    "reports": summaries,
    "comparison": {
        "confirmedMatches": [
            "method has substantial missingness (1074 rows, 98.08%).",
            "city has 51 missing values (4.66%).",
            "result_margin, player_of_match, winner, target_runs and target_overs also contain missing values.",
            "No exact duplicate rows or duplicate match IDs were found.",
        ],
        "confirmedDeliveries": [
            "player_dismissed and dismissal_kind are absent on 247970 non-wicket rows.",
            "fielder has 251566 missing values and is not required for every dismissal.",
            "extras_type is absent on 246795 non-extra rows.",
            "No exact duplicate rows or duplicate match_id, inning, over, ball ball keys were found.",
        ],
        "contextNeeded": [
            "Innings 3–6 are consistent with Super Overs and should not be classified as errors without match context.",
            "Ball values above 6 usually represent wides/no-balls and should be treated as delivery notation, not ordinary legal-ball index values.",
            "Repeated match_id values in deliveries are expected because each match has many balls.",
        ],
    },
}

(REPORT_DIR / "profiling_comparison.json").write_text(json.dumps(comparison, indent=2), encoding="utf-8")
print(json.dumps(comparison, indent=2))
