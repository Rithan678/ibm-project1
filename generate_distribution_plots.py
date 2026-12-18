from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from scipy import stats

BASE_DIR = Path(__file__).resolve().parent
PLOT_DIR = BASE_DIR / "distributions" / "plots"
PLOT_DIR.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="darkgrid", rc={"axes.facecolor": "#17201e", "figure.facecolor": "#0d1312", "text.color": "#edf1ef", "axes.labelcolor": "#edf1ef", "xtick.color": "#9aa6a3", "ytick.color": "#9aa6a3"})

matches = pd.read_csv(BASE_DIR / "cleaned" / "matches_cleaned.csv")
deliveries = pd.read_csv(BASE_DIR / "cleaned" / "deliveries_cleaned.csv")
per_batter = pd.read_csv(BASE_DIR / "shaped" / "per_batter.csv")
match_innings = pd.read_csv(BASE_DIR / "shaped" / "match_innings_summary.csv")
first_innings = match_innings.loc[match_innings["inning"] == 1, ["match_id", "runs", "batting_team", "bowling_team"]].rename(columns={"runs": "first_innings_total"})

numeric_sources = {
    "matches": matches[["result_margin", "target_runs", "target_overs", "season_year"]],
    "deliveries": deliveries[["inning", "over", "ball", "batsman_runs", "extra_runs", "total_runs", "is_wicket"]],
    "per_batter": per_batter[["balls", "runs", "fours", "sixes", "dismissals", "matches", "strike_rate", "average", "boundary_pct"]],
    "first_innings": first_innings[["first_innings_total"]],
}

plots = []

for source, frame in numeric_sources.items():
    for column in frame.columns:
        values = pd.to_numeric(frame[column], errors="coerce").dropna()
        if values.empty:
            continue

        fig, axes = plt.subplots(1, 2, figsize=(11, 4), gridspec_kw={"width_ratios": [1.45, 1]})
        sns.histplot(values, bins=30, ax=axes[0], color="#dff55a", edgecolor="#dff55a")
        axes[0].set_title(f"{source} · {column}: histogram")
        axes[0].set_xlabel(column)
        sns.boxplot(x=values, ax=axes[1], color="#38c7bd")
        axes[1].set_title(f"{source} · {column}: box plot")
        axes[1].set_xlabel(column)
        fig.tight_layout()
        histogram_path = PLOT_DIR / f"{source}_{column}_histogram_boxplot.png"
        fig.savefig(histogram_path, dpi=160, bbox_inches="tight")
        plt.close(fig)
        plots.append({"source": source, "column": column, "type": "histogram_boxplot", "path": str(histogram_path.relative_to(BASE_DIR))})

        if len(values) >= 8:
            fig, ax = plt.subplots(figsize=(6, 5))
            stats.probplot(values, dist="norm", plot=ax)
            ax.set_title(f"{source} · {column}: Q-Q plot")
            ax.set_facecolor("#17201e")
            fig.tight_layout()
            qq_path = PLOT_DIR / f"{source}_{column}_qq.png"
            fig.savefig(qq_path, dpi=160, bbox_inches="tight")
            plt.close(fig)
            plots.append({"source": source, "column": column, "type": "qq", "path": str(qq_path.relative_to(BASE_DIR))})

        skew = float(values.skew())
        if abs(skew) > 1 and (values > 0).all():
            fig, axes = plt.subplots(1, 2, figsize=(11, 4))
            sns.histplot(np_log := __import__("numpy").log(values), bins=30, ax=axes[0], color="#dff55a")
            axes[0].set_title(f"{source} · {column}: log transform")
            sns.boxplot(x=np_log, ax=axes[1], color="#38c7bd")
            axes[1].set_title(f"{source} · {column}: log box plot")
            fig.tight_layout()
            transformed_path = PLOT_DIR / f"{source}_{column}_log_transformed.png"
            fig.savefig(transformed_path, dpi=160, bbox_inches="tight")
            plt.close(fig)
            plots.append({"source": source, "column": column, "type": "log_transform", "path": str(transformed_path.relative_to(BASE_DIR))})

categorical_sources = {
    "matches": matches[["season", "city", "match_type", "toss_decision", "toss_winner", "winner", "result", "super_over"]],
    "deliveries": deliveries[["batting_team", "bowling_team", "batter", "bowler", "extras_type", "is_wicket", "dismissal_kind", "fielder"]],
}

for source, frame in categorical_sources.items():
    for column in frame.columns:
        counts = frame[column].astype("string").fillna("(Missing)").value_counts()
        if len(counts) > 12:
            top = counts.head(12)
            rare_count = counts.iloc[12:].sum()
            grouped = top.copy()
            grouped["Other"] = rare_count
        else:
            grouped = counts

        fig, ax = plt.subplots(figsize=(10, 5))
        grouped.sort_values().plot(kind="barh", ax=ax, color="#38c7bd")
        ax.set_title(f"{source} · {column}: value counts")
        ax.set_xlabel("Count")
        fig.tight_layout()
        path = PLOT_DIR / f"{source}_{column}_categorical.png"
        fig.savefig(path, dpi=160, bbox_inches="tight")
        plt.close(fig)
        plots.append({"source": source, "column": column, "type": "categorical", "path": str(path.relative_to(BASE_DIR))})

fig, ax = plt.subplots(figsize=(8, 5))
sns.histplot(first_innings["first_innings_total"], bins=20, kde=True, ax=ax, color="#dff55a")
ax.set_title("First-innings totals: distribution")
ax.set_xlabel("Runs")
fig.tight_layout()
first_path = PLOT_DIR / "first_innings_distribution.png"
fig.savefig(first_path, dpi=160, bbox_inches="tight")
plt.close(fig)
plots.append({"source": "target", "column": "first_innings_total", "type": "distribution", "path": str(first_path.relative_to(BASE_DIR))})

runs = deliveries["batsman_runs"].value_counts().sort_index()
fig, ax = plt.subplots(figsize=(8, 5))
runs.plot(kind="bar", ax=ax, color="#38c7bd")
ax.set_title("Runs per ball: discrete distribution")
ax.set_xlabel("Batsman runs")
ax.set_ylabel("Count")
fig.tight_layout()
runs_path = PLOT_DIR / "runs_per_ball_distribution.png"
fig.savefig(runs_path, dpi=160, bbox_inches="tight")
plt.close(fig)
plots.append({"source": "target", "column": "batsman_runs", "type": "runs_per_ball", "path": str(runs_path.relative_to(BASE_DIR))})

fig, ax = plt.subplots(figsize=(9, 5))
for team in first_innings["batting_team"].dropna().value_counts().head(6).index:
    values = first_innings.loc[first_innings["batting_team"] == team, "first_innings_total"]
    sns.kdeplot(values, ax=ax, label=str(team), fill=False)
ax.set_title("First-innings totals: top 6 batting teams")
ax.set_xlabel("Runs")
ax.legend(fontsize=8)
fig.tight_layout()
group_path = PLOT_DIR / "first_innings_by_team_violin_alternative.png"
fig.savefig(group_path, dpi=160, bbox_inches="tight")
plt.close(fig)
plots.append({"source": "target", "column": "first_innings_by_team", "type": "group_comparison", "path": str(group_path.relative_to(BASE_DIR))})

(BASE_DIR / "distributions" / "plot_manifest.json").write_text(json.dumps({"plots": plots}, indent=2), encoding="utf-8")
print(json.dumps({"plot_count": len(plots), "plot_directory": str(PLOT_DIR.relative_to(BASE_DIR))}, indent=2))
