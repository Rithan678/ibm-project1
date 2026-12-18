"""Streamlit dashboard for IPL match and delivery analysis."""
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

BASE = Path(__file__).resolve().parent
st.set_page_config(page_title="IPL Match Intelligence", page_icon="🏏", layout="wide")

@st.cache_data
def load_data():
    matches = pd.read_csv(BASE / "cleaned/matches_cleaned.csv", na_values=["", "NA", "NaN"])
    deliveries = pd.read_csv(BASE / "cleaned/deliveries_cleaned.csv", na_values=["", "NA", "NaN"])
    return matches, deliveries

matches, deliveries = load_data()
seasons = sorted(matches["season"].dropna().astype(str).unique())
teams = sorted(set(matches["team1"].dropna()) | set(matches["team2"].dropna()))
st.title("🏏 IPL Match Intelligence")
st.caption("IPL match and ball-by-ball data · 2008–2024 · Explore toss outcomes, team performance, scoring trends, and player totals.")
with st.sidebar:
    st.header("Filters")
    chosen_seasons = st.multiselect("Season", seasons, default=seasons)
    chosen_teams = st.multiselect("Team", teams)
fm = matches[matches["season"].astype(str).isin(chosen_seasons)].copy()
if chosen_teams:
    fm = fm[fm["team1"].isin(chosen_teams) | fm["team2"].isin(chosen_teams)]
fd = deliveries[deliveries["match_id"].isin(fm["id"])]
if fm.empty:
    st.info("No matches match these filters. Choose a season or adjust the team filter.")
    st.stop()
trials = fm.dropna(subset=["toss_winner", "winner"])
toss_pct = trials["toss_winner"].eq(trials["winner"]).mean() * 100 if len(trials) else 0
k = st.columns(5)
k[0].metric("Matches", f"{len(fm):,}")
k[1].metric("Teams", f"{pd.unique(fm[['team1','team2']].values.ravel()).size:,}")
k[2].metric("Toss winner also won", f"{toss_pct:.1f}%", help=f"{int(trials['toss_winner'].eq(trials['winner']).sum())} of {len(trials)} decided matches")
k[3].metric("Runs", f"{fd['total_runs'].sum():,.0f}")
k[4].metric("Wickets", f"{fd['is_wicket'].sum():,.0f}")

t_overview, t_insights, t_clean, t_h2h, t_impact = st.tabs(["Overview", "5 insights", "Cleaning log", "Head-to-head", "2023 impact-player era"])

with t_overview:
    st.subheader("Match and scoring patterns")
    season_volume = fm.groupby("season", observed=True).size().rename("Matches").reset_index()
    wins = fm["winner"].value_counts().head(10).rename_axis("Team").reset_index(name="Wins")
    toss = fm.dropna(subset=["toss_decision", "toss_winner", "winner"]).copy()
    toss["Toss winner won"] = toss["toss_winner"].eq(toss["winner"])
    toss_rates = toss.groupby("toss_decision", observed=True)["Toss winner won"].mean().mul(100).rename("Win rate (%)").reset_index()
    first = fd[fd["inning"].eq(1)].groupby("match_id", observed=True)["total_runs"].sum().rename("runs").reset_index().merge(fm[["id", "season"]], left_on="match_id", right_on="id", how="left")
    first_season = first.groupby("season", observed=True)["runs"].mean().rename("Average first-innings runs").reset_index()
    batters = fd.groupby("batter", observed=True)["batsman_runs"].sum().nlargest(10).sort_values().rename("Runs").reset_index()
    left, right = st.columns(2)
    left.plotly_chart(px.bar(season_volume, x="season", y="Matches", title="Matches by season", color_discrete_sequence=["#38c7bd"]), use_container_width=True)
    right.plotly_chart(px.bar(wins.sort_values("Wins"), x="Wins", y="Team", orientation="h", title="Top winning teams", color_discrete_sequence=["#e2ff3f"]), use_container_width=True)
    left.plotly_chart(px.bar(toss_rates, x="toss_decision", y="Win rate (%)", title="Toss decision and match-win rate", color="toss_decision"), use_container_width=True)
    right.plotly_chart(px.line(first_season, x="season", y="Average first-innings runs", markers=True, title="Average first-innings score by season"), use_container_width=True)
    left.plotly_chart(px.bar(batters, x="Runs", y="batter", orientation="h", title="Top run scorers", color_discrete_sequence=["#f2a65a"]), use_container_width=True)

with t_insights:
    st.subheader("Five findings: number, chart, and what it means")
    toss_all = matches.dropna(subset=["toss_winner", "winner"])
    toss_share = toss_all["toss_winner"].eq(toss_all["winner"]).mean() * 100
    team_wins = matches["winner"].value_counts()
    batter_runs = deliveries.groupby("batter", observed=True)["batsman_runs"].sum().sort_values(ascending=False)
    bowler_wickets = deliveries[deliveries["is_wicket"].eq(1)].groupby("bowler", observed=True).size().sort_values(ascending=False)
    innings = deliveries[deliveries["inning"].eq(1)].groupby("match_id", observed=True)["total_runs"].sum().rename("runs").reset_index().merge(matches[["id", "season"]], left_on="match_id", right_on="id", how="left")
    season_means = innings.groupby("season", observed=True)["runs"].mean().sort_index()
    facts = [
        (f"1. Toss winners won {toss_share:.2f}% of decided matches ({int(toss_all['toss_winner'].eq(toss_all['winner']).sum()):,}/{len(toss_all):,}).", "So what: winning the toss alone is a weak basis for predicting the match winner."),
        (f"2. {team_wins.index[0]} led with {int(team_wins.iloc[0]):,} wins.", "So what: compare teams within the same season and account for franchise-name changes."),
        (f"3. {batter_runs.index[0]} scored the most runs: {int(batter_runs.iloc[0]):,}.", "So what: totals reward longevity; include average, strike rate, and matches played."),
        (f"4. {bowler_wickets.index[0]} took the most recorded wickets: {int(bowler_wickets.iloc[0]):,}.", "So what: wickets alone do not measure efficiency; include economy and overs."),
        (f"5. Mean first-innings scoring moved from {season_means.iloc[0]:.1f} ({season_means.index[0]}) to {season_means.iloc[-1]:.1f} ({season_means.index[-1]}).", "So what: rules, venues, and playing conditions change across eras; this trend is descriptive."),
    ]
    for fact, implication in facts:
        st.markdown(f"**{fact}**  \n{implication}")
    a, b = st.columns(2)
    outcome = toss_all.assign(Result=toss_all["toss_winner"].eq(toss_all["winner"]).map({True: "Toss winner won", False: "Toss winner lost"}))
    a.plotly_chart(px.bar(outcome["Result"].value_counts().rename_axis("Result").reset_index(name="Matches"), x="Result", y="Matches", title="1 · Toss outcomes"), use_container_width=True)
    b.plotly_chart(px.bar(team_wins.head(10).sort_values().rename_axis("Team").reset_index(name="Wins"), x="Wins", y="Team", orientation="h", title="2 · Team wins"), use_container_width=True)
    a.plotly_chart(px.bar(batter_runs.head(10).sort_values().rename_axis("Batter").reset_index(name="Runs"), x="Runs", y="Batter", orientation="h", title="3 · Batter runs"), use_container_width=True)
    b.plotly_chart(px.bar(bowler_wickets.head(10).sort_values().rename_axis("Bowler").reset_index(name="Wickets"), x="Wickets", y="Bowler", orientation="h", title="4 · Bowler wickets"), use_container_width=True)
    a.plotly_chart(px.line(season_means.rename("Mean first-innings runs").reset_index(), x="season", y="Mean first-innings runs", markers=True, title="5 · First-innings scoring by season"), use_container_width=True)

with t_clean:
    st.subheader("Cleaning log: problem → fix → rows affected")
    log_path = BASE / "cleaned/cleaning_log.csv"
    if log_path.exists():
        log = pd.read_csv(log_path)
        st.dataframe(log[["table", "problem", "fix", "rows_affected", "reason"]].rename(columns={"table": "Table", "problem": "Problem", "fix": "Fix", "rows_affected": "Rows affected", "reason": "Reason"}), hide_index=True, use_container_width=True)
        st.caption("Counts may overlap across steps. Missing and out-of-range values are preserved and flagged rather than silently deleted.")
    else:
        st.warning("Cleaning log not found: cleaned/cleaning_log.csv")

with t_h2h:
    st.subheader("Head-to-head matrix")
    c1, c2 = st.columns(2)
    a_team = c1.selectbox("Row team", teams, key="h2h_a")
    b_team = c2.selectbox("Column team", teams, index=min(1, len(teams)-1), key="h2h_b")
    if a_team == b_team:
        st.info("Choose two different teams.")
    else:
        pair = matches[((matches["team1"].eq(a_team) & matches["team2"].eq(b_team)) | (matches["team1"].eq(b_team) & matches["team2"].eq(a_team))) & matches["winner"].notna()]
        aw, bw = int(pair["winner"].eq(a_team).sum()), int(pair["winner"].eq(b_team).sum())
        st.dataframe(pd.DataFrame([[aw, bw], [bw, aw]], index=[a_team, b_team], columns=[a_team, b_team]), use_container_width=True)
        st.caption(f"Decided matches in this matchup: {len(pair)}. Ties and no-results are excluded.")

with t_impact:
    st.subheader("Before/after the 2023 impact-player rule")
    st.caption("The files do not identify impact-player substitutions or actual rule usage. This is a descriptive era comparison, not an estimate of the rule's causal effect.")
    era = matches.dropna(subset=["season_year"])[["id", "season_year"]].copy()
    era["Era"] = era["season_year"].astype(int).map(lambda year: "2023 onward" if year >= 2023 else "Before 2023")
    balls = deliveries.merge(era[["id", "Era"]], left_on="match_id", right_on="id", how="inner")
    totals = balls[balls["inning"].eq(1)].groupby(["match_id", "Era"], observed=True)["total_runs"].sum().reset_index()
    summary = totals.groupby("Era", observed=True)["total_runs"].agg(Matches="count", Mean="mean", Median="median").reset_index()
    st.plotly_chart(px.bar(summary, x="Era", y="Mean", text="Mean", title="Average first-innings total by era"), use_container_width=True)
    st.dataframe(summary.round(1), hide_index=True, use_container_width=True)

st.divider()
st.caption("Data: IPL match and delivery CSV files supplied with this project. Results describe this dataset and do not establish causation.")
