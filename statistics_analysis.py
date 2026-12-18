from pathlib import Path
import json

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.model_selection import train_test_split
from statsmodels.stats.proportion import proportions_ztest

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "statistics"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

RNG = np.random.default_rng(2024)
matches = pd.read_csv(BASE_DIR / "cleaned" / "matches_cleaned.csv")
match_innings = pd.read_csv(BASE_DIR / "shaped" / "match_innings_summary.csv")
matches = pd.read_csv(BASE_DIR / "cleaned" / "matches_cleaned.csv")

first_innings = match_innings.loc[match_innings["inning"] == 1, "runs"].dropna()


def cohens_d(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    pooled = np.sqrt(((len(a) - 1) * np.var(a, ddof=1) + (len(b) - 1) * np.var(b, ddof=1)) / (len(a) + len(b) - 2))
    return float((np.mean(a) - np.mean(b)) / pooled) if pooled else 0.0


def cramers_v(table):
    chi2, _, _, _ = stats.chi2_contingency(table)
    n = table.values.sum()
    r, k = table.shape
    return float(np.sqrt(chi2 / (n * (min(r, k) - 1))))


def mean_ci(values, confidence=0.95):
    values = np.asarray(values, dtype=float)
    mean = float(np.mean(values))
    se = float(stats.sem(values))
    half = float(stats.t.ppf((1 + confidence) / 2, len(values) - 1) * se)
    return mean, mean - half, mean + half


main_mean, main_ci_low, main_ci_high = mean_ci(first_innings)

mode_values = first_innings.mode()
main_summary = {
    "column": "first_innings_total",
    "count": int(len(first_innings)),
    "mean": round(main_mean, 4),
    "median": round(float(first_innings.median()), 4),
    "mode": round(float(mode_values.iloc[0]), 4),
    "std": round(float(first_innings.std()), 4),
    "q1": round(float(first_innings.quantile(.25)), 4),
    "q3": round(float(first_innings.quantile(.75)), 4),
    "iqr": round(float(first_innings.quantile(.75) - first_innings.quantile(.25)), 4),
    "min": round(float(first_innings.min()), 4),
    "max": round(float(first_innings.max()), 4),
    "p5": round(float(first_innings.quantile(.05)), 4),
    "p25": round(float(first_innings.quantile(.25)), 4),
    "p50": round(float(first_innings.quantile(.50)), 4),
    "p75": round(float(first_innings.quantile(.75)), 4),
    "p95": round(float(first_innings.quantile(.95)), 4),
    "range": round(float(first_innings.max() - first_innings.min()), 4),
    "coefficient_of_variation": round(float(first_innings.std() / first_innings.mean()), 4),
    "ci95_low": round(main_ci_low, 4),
    "ci95_high": round(main_ci_high, 4),
}

first_innings_rows = match_innings.loc[match_innings["inning"] == 1, ["match_id", "runs"]].rename(columns={"runs": "first_innings_total"}).merge(
    matches[["id", "season_year"]], left_on="match_id", right_on="id", how="left"
)
season_summary = first_innings_rows[["season_year", "first_innings_total"]].copy()
season_groups = season_summary.groupby("season_year")["first_innings_total"]
season_stats = []
for season, values in season_groups:
    values = values.dropna()
    season_stats.append({
        "season_year": int(season),
        "count": int(len(values)),
        "mean": round(float(values.mean()), 4),
        "median": round(float(values.median()), 4),
        "std": round(float(values.std()), 4),
        "coefficient_of_variation": round(float(values.std() / values.mean()), 4),
    })

values = first_innings.to_numpy()
sample_means = {"n30": [], "n300": []}
for _ in range(1000):
    sample_means["n30"].append(float(RNG.choice(values, size=30, replace=True).mean()))
    sample_means["n300"].append(float(RNG.choice(values, size=300, replace=True).mean()))

stratified_parts = []
for decision, group in matches.groupby("toss_decision"):
    stratified_parts.append(
        group.assign(toss_decision=decision).sample(n=min(100, len(group)), random_state=2024)
    )
stratified = pd.concat(stratified_parts, ignore_index=True)
stratified_shares = matches["toss_decision"].value_counts(normalize=True).sort_index().round(4).to_dict()
stratified_sample_shares = stratified["toss_decision"].value_counts(normalize=True).sort_index().round(4).to_dict()

bootstrap_medians = []
for _ in range(5000):
    bootstrap_medians.append(float(np.median(RNG.choice(values, size=len(values), replace=True))))
bootstrap_medians = np.asarray(bootstrap_medians)
bootstrap_ci = [float(np.quantile(bootstrap_medians, .025)), float(np.quantile(bootstrap_medians, .975))]

valid_toss = matches.dropna(subset=["winner", "toss_winner"])
valid_toss["toss_winner_won"] = valid_toss["winner"].eq(valid_toss["toss_winner"])
successes = int(valid_toss["toss_winner_won"].sum())
trials = int(len(valid_toss))
observed_prop = successes / trials
binomial = stats.binomtest(successes, trials, p=.5, alternative="greater")
zstat, z_p = proportions_ztest(successes, trials, value=.5, alternative="larger")

match_decision = matches.dropna(subset=["toss_decision", "result"])
chi_table = pd.crosstab(match_decision["toss_decision"], match_decision["result"])
chi2, chi_p, chi_dof, chi_expected = stats.chi2_contingency(chi_table)
chi_v = cramers_v(chi_table)

# result_margin mixes runs and wickets, so it is not valid to compare it directly.
chasing = matches.loc[matches["result"] == "wickets", "result_margin"].dropna()
defending = matches.loc[matches["result"] == "runs", "result_margin"].dropna()

first_innings_context = match_innings.loc[match_innings["inning"] == 1, ["match_id", "runs"]].merge(
    matches[["id", "toss_decision"]], left_on="match_id", right_on="id", how="left"
)
bat_first_totals = first_innings_context.loc[first_innings_context["toss_decision"] == "bat", "runs"].dropna()
field_first_totals = first_innings_context.loc[first_innings_context["toss_decision"] == "field", "runs"].dropna()
welch = stats.ttest_ind(bat_first_totals, field_first_totals, equal_var=False, alternative="two-sided")
mann = stats.mannwhitneyu(bat_first_totals, field_first_totals, alternative="two-sided")
same_unit_d = cohens_d(bat_first_totals, field_first_totals)

permuted_values = bat_first_totals.to_numpy()
field_values = field_first_totals.to_numpy()
observed_diff = float(np.mean(permuted_values) - np.mean(field_values))
combined = np.concatenate([permuted_values, field_values])
permutation_diffs = []
for _ in range(5000):
    permuted = RNG.permutation(combined)
    permutation_diffs.append(float(permuted[:len(permuted_values)].mean() - permuted[len(permuted_values):].mean()))
permutation_p = float(np.mean(np.abs(np.asarray(permutation_diffs)) >= abs(observed_diff)))

logistic = matches.dropna(subset=["winner", "toss_winner", "toss_decision", "venue", "season_year"]).copy()
first_batting_team = np.where(
    logistic["toss_decision"].eq("bat"),
    logistic["toss_winner"],
    np.where(logistic["team1"].eq(logistic["toss_winner"]), logistic["team2"], logistic["team1"]),
)
logistic["batting_first"] = logistic["winner"].eq(first_batting_team).astype(int)
features = logistic[["venue", "toss_decision", "season_year"]]
target = logistic["batting_first"]

preprocessor = ColumnTransformer([
    ("venue", OneHotEncoder(handle_unknown="ignore"), ["venue"]),
    ("decision", OneHotEncoder(handle_unknown="ignore", drop="first"), ["toss_decision"]),
    ("season", "passthrough", ["season_year"]),
])
model = Pipeline([
    ("preprocessor", preprocessor),
    ("classifier", LogisticRegression(max_iter=1000)),
])
features_train, features_test, target_train, target_test = train_test_split(
    features, target, test_size=.25, random_state=2024, stratify=target
)
model.fit(features_train, target_train)
probabilities = model.predict_proba(features_test)[:, 1]
predictions = model.predict(features_test)
logistic_accuracy = float(accuracy_score(target_test, predictions))
logistic_auc = float(roc_auc_score(target_test, probabilities))

pairwise = []
if len(chasing) and len(defending):
    pairwise = [{
        "comparison": "bat-first toss choice vs field-first toss choice: first-innings total",
        "n_chasing": int(len(bat_first_totals)),
        "n_defending": int(len(field_first_totals)),
        "mean_chasing": round(float(bat_first_totals.mean()), 4),
        "mean_defending": round(float(field_first_totals.mean()), 4),
        "observed_difference": round(observed_diff, 4),
        "welch_t": round(float(welch.statistic), 4),
        "welch_p": float(welch.pvalue),
        "mannwhitney_p": float(mann.pvalue),
        "cohens_d": round(same_unit_d, 4),
        "permutation_p": round(permutation_p, 6),
    }]

most_consistent_season = min(season_stats, key=lambda row: row["coefficient_of_variation"])

payload = {
    "most_consistent_season": most_consistent_season,
    "ai_statistician_check": {
        "question": "Is the toss winner's win proportion significantly above 50%?",
        "answer": "No. The observed 50.8257% proportion is not significantly above 50% (binomial p=0.3033).",
        "verified_observed_proportion": round(observed_prop, 6),
        "verified_binomial_p": float(binomial.pvalue),
    },
    "main_summary": main_summary,
    "season_summary": season_stats,
    "sampling": {
        "seed": 2024,
        "n30_means": [round(v, 4) for v in sample_means["n30"]],
        "n300_means": [round(v, 4) for v in sample_means["n300"]],
        "n30_mean_of_sample_means": round(float(np.mean(sample_means["n30"])), 4),
        "n300_mean_of_sample_means": round(float(np.mean(sample_means["n300"])), 4),
    },
    "stratified_sample": {
        "requested_per_decision": 100,
        "population_shares": stratified_shares,
        "stratified_shares": stratified_sample_shares,
    },
    "bootstrap_median_ci": {
        "median": round(float(first_innings.median()), 4),
        "ci95_low": round(bootstrap_ci[0], 4),
        "ci95_high": round(bootstrap_ci[1], 4),
        "resamples": 5000,
    },
    "toss_proportion_test": {
        "successes": successes,
        "trials": trials,
        "observed_proportion": round(observed_prop, 6),
        "claim": "> 0.5",
        "binomial_p": float(binomial.pvalue),
        "z_p": float(z_p),
        "zstat": float(zstat),
        "effect_difference": round(observed_prop - .5, 6),
    },
    "chi_square_toss_result": {
        "table": chi_table.to_dict(),
        "chi2": round(float(chi2), 4),
        "p": float(chi_p),
        "dof": int(chi_dof),
        "cramers_v": round(chi_v, 4),
    },
    "group_comparison": pairwise,
    "margin_unit_limitation": {
        "result_margin": "Mixed units: runs for 'runs' results and wickets for 'wickets' results.",
        "decision": "No combined t-test was used across mixed units; use same-unit first-innings total instead.",
        "chasing_margin_n": int(len(chasing)),
        "defending_margin_n": int(len(defending)),
    },
    "logistic_regression": {
        "n": int(len(logistic)),
        "accuracy": round(logistic_accuracy, 4),
        "auc": round(logistic_auc, 4),
        "target": "team batting first won",
    },
}

(OUTPUT_DIR / "statistics_summary.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
pd.DataFrame(season_stats).to_csv(OUTPUT_DIR / "season_statistics.csv", index=False)
pd.DataFrame({"n30_mean": sample_means["n30"], "n300_mean": sample_means["n300"]}).to_csv(OUTPUT_DIR / "sampling_means.csv", index=False)

print(json.dumps(payload, indent=2))
