from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

BASE_DIR = Path(__file__).resolve().parent
PLOT_DIR = BASE_DIR / "correlations" / "plots"
PLOT_DIR.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="darkgrid", rc={"axes.facecolor":"#17201e","figure.facecolor":"#0d1312","text.color":"#edf1ef","axes.labelcolor":"#edf1ef","xtick.color":"#9aa6a3","ytick.color":"#9aa6a3"})

matches = pd.read_csv(BASE_DIR / "cleaned" / "matches_cleaned.csv")
per_batter = pd.read_csv(BASE_DIR / "shaped" / "per_batter.csv")
venue = pd.read_csv(BASE_DIR / "correlations" / "venue_relationships.csv")

numeric = matches[["result_margin", "target_runs", "target_overs", "season_year"]].dropna()

for method in ["pearson", "spearman"]:
    fig, ax = plt.subplots(figsize=(8, 6))
    corr = numeric.corr(method=method)
    sns.heatmap(corr, annot=True, cmap="vlag", center=0, vmin=-1, vmax=1, ax=ax, fmt=".2f")
    ax.set_title(f"{method.title()} correlation heatmap")
    fig.tight_layout()
    fig.savefig(PLOT_DIR / f"{method}_heatmap.png", dpi=160, bbox_inches="tight")
    plt.close(fig)

qualified = per_batter.loc[per_batter["balls"] >= 500].copy().dropna(subset=["strike_rate", "average"])
fig, ax = plt.subplots(figsize=(8, 6))
sns.regplot(data=qualified, x="strike_rate", y="average", ax=ax, scatter_kws={"alpha":.55,"color":"#38c7bd","edgecolor":"#38c7bd","s":25}, line_kws={"color":"#dff55a"})
ax.set_title("Strike rate vs average · 500+ balls")
ax.set_xlabel("Strike rate")
ax.set_ylabel("Average")
fig.tight_layout()
fig.savefig(PLOT_DIR / "batter_strike_rate_vs_average.png", dpi=160, bbox_inches="tight")
plt.close(fig)

venue = venue.dropna(subset=["average_score", "batting_first_win_pct"])
fig, ax = plt.subplots(figsize=(8, 6))
sns.regplot(data=venue, x="average_score", y="batting_first_win_pct", ax=ax, scatter_kws={"alpha":.65,"color":"#f2a65a","edgecolor":"#f2a65a","s":35}, line_kws={"color":"#dff55a"})
ax.set_title("Venue average first-innings score vs batting-first win %")
ax.set_xlabel("Average score")
ax.set_ylabel("Batting-first win %")
fig.tight_layout()
fig.savefig(PLOT_DIR / "venue_score_vs_win_pct.png", dpi=160, bbox_inches="tight")
plt.close(fig)

numeric = matches[["result_margin", "target_runs", "target_overs", "season_year"]].dropna()
for left, right in [("result_margin", "target_runs"), ("target_runs", "target_overs"), ("target_runs", "season_year")]:
    pair = numeric[[left, right]].dropna()
    fig, ax = plt.subplots(figsize=(8, 6))
    sns.regplot(data=pair, x=left, y=right, ax=ax, scatter_kws={"alpha":.35,"color":"#38c7bd","s":20}, line_kws={"color":"#dff55a"})
    ax.set_title(f"{left} vs {right}: scatter and trend")
    ax.set_xlabel(left)
    ax.set_ylabel(right)
    fig.tight_layout()
    fig.savefig(PLOT_DIR / f"top_{left}_vs_{right}.png", dpi=160, bbox_inches="tight")
    plt.close(fig)

pair_data = numeric[["result_margin", "target_runs", "target_overs", "season_year"]].dropna().sample(n=min(500, len(numeric)), random_state=2024)
pair_grid = sns.pairplot(pair_data, corner=True, plot_kws={"alpha":.35,"s":18,"color":"#38c7bd"}, diag_kws={"color":"#dff55a"})
pair_grid.figure.suptitle("Pair plot: four key numeric columns", y=1.02)
pair_grid.savefig(PLOT_DIR / "pair_plot_four_numeric.png", dpi=160, bbox_inches="tight")
plt.close(pair_grid.figure)

for category in ["toss_decision", "result"]:
    group = matches[[category, "result_margin"]].dropna()
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.boxplot(data=group, x=category, y="result_margin", ax=ax, color="#38c7bd")
    ax.set_title(f"Result margin by {category}")
    ax.set_xlabel(category)
    ax.set_ylabel("Result margin")
    fig.tight_layout()
    fig.savefig(PLOT_DIR / f"result_margin_by_{category}_box.png", dpi=160, bbox_inches="tight")
    plt.close(fig)

cross = pd.crosstab(matches["toss_decision"], matches["result"])
cross.plot(kind="bar", stacked=True, figsize=(9,5), color=["#38c7bd","#dff55a","#f2a65a","#ef6f6c"])
plt.title("Toss decision vs match result")
plt.xlabel("Toss decision")
plt.ylabel("Matches")
plt.tight_layout()
plt.savefig(PLOT_DIR / "toss_decision_vs_result_stacked.png", dpi=160, bbox_inches="tight")
plt.close()

print("Generated heatmap/scatter/cross-tab plots in correlations/plots")
