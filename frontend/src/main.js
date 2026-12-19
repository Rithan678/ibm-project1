import { barChart, dataTable, escapeHtml, lineChart, metricCards, plotGallery } from './charts.js'

const app = document.querySelector('#app')
const state = { view: 'overview', season: 'ALL', team: 'ALL', profileTable: 'matches', playerSearch: 'V Kohli', venue: '', sliderSeason: 0 }
let data

const fmt = (value) => typeof value === 'number' ? value.toLocaleString(undefined, { maximumFractionDigits: 2 }) : value ?? '—'
const title = (text, eyebrow = '') => `<div class="section-heading">${eyebrow ? `<p class="eyebrow">${escapeHtml(eyebrow)}</p>` : ''}<h2>${escapeHtml(text)}</h2></div>`
const panel = (heading, content, extra = '') => `<section class="panel ${extra}"><h3>${escapeHtml(heading)}</h3>${content}</section>`
const simpleTable = (heading, rows, columns, extra = '') => panel(heading, dataTable(rows, columns), `table-panel ${extra}`)
const selectOptions = (values, selected, allLabel = 'All') => `<option value="ALL">${allLabel}</option>${values.map((value) => `<option value="${escapeHtml(value)}" ${String(value) === String(selected) ? 'selected' : ''}>${escapeHtml(value)}</option>`).join('')}`

function sliceForFilters() {
  return data.slices[`${state.season}|${state.team}`] || data.slices['ALL|ALL']
}

function overview() {
  const slice = sliceForFilters()
  const toss = slice.tossStats.map((row) => ({ decision: row.decision, rate: row.winRate }))
  const top = slice.winners
  const total = data.slices['ALL|ALL'].kpis.matches
  return `<section class="hero-card">
      <div class="hero-copy"><p class="eyebrow">IPL · 2008—2024</p><h1>Does winning the toss<br><em>win the match?</em></h1><p>Explore match outcomes, team records, and scoring patterns across seasons using match-level and ball-by-ball data.</p><div class="hero-tags"><span>1,095 matches</span><span>260,920 deliveries</span><span>10 analysis sections</span></div></div>
      <div class="hero-stat"><span>TOSS WINNER ALSO WON</span><strong>50.83<small>%</small></strong><p>554 of 1,090 decided matches</p><div class="stat-rule"><i></i></div><a href="#insights" data-view="insights">Explore the findings <b>↗</b></a></div>
    </section>
    <section class="filters panel" aria-label="Dashboard filters"><label><span>Season</span><select name="season">${selectOptions(data.seasons, state.season, 'All seasons')}</select></label><label><span>Team</span><select name="team">${selectOptions(data.teams, state.team, 'All teams')}</select></label><div class="filter-note">Filters update the overview metrics and charts.</div></section>
    ${metricCards([['Matches', slice.kpis.matches], ['Teams', slice.kpis.teams], ['Toss → win', `${slice.kpis.tossWinRate}%`], ['Total runs', slice.kpis.runs], ['Wickets', slice.kpis.wickets]])}
    <div class="chart-grid">
      ${barChart('Match volume by season', slice.seasonVolume, 'season', 'matches', 'lime')}
      ${barChart('Top winning teams', top, 'team', 'wins', 'teal')}
      ${barChart('Toss decision impact', toss, 'decision', 'rate', 'orange', '%')}
      ${barChart('Leading run scorers', slice.batting, 'batter', 'runs', 'orange')}
      ${barChart('Leading wicket takers', slice.bowling, 'bowler', 'wickets', 'red')}
    </div>
    <div class="overview-note"><strong>Reading the dashboard</strong><span>The season and team filters apply to these overview metrics. Use the tabs to inspect cleaning, statistics, relationships, and the supporting analysis.</span><span class="note-count">${fmt(total)} matches in source</span></div>`
}

function profile() {
  const rows = data.profiles[state.profileTable] || []
  const shape = data.tableShape[state.profileTable]
  const missing = data.missingSummary[state.profileTable] || []
  const counts = data.duplicates
  return `${title('Data profile', 'SECTION 02')}
    <div class="subnav" role="tablist"><button class="${state.profileTable === 'matches' ? 'active' : ''}" data-profile="matches">Matches table</button><button class="${state.profileTable === 'deliveries' ? 'active' : ''}" data-profile="deliveries">Deliveries table</button></div>
    ${metricCards([['Rows', shape.rows], ['Columns', shape.columns], ['Memory', `${(shape.memoryBytes / 1024 / 1024).toFixed(2)} MB`], ['Columns with missing values', missing.length]])}
    ${simpleTable(`${state.profileTable} column guide`, rows, ['column', 'classification', 'dtype', 'nonNull', 'missing', 'missingPct', 'unique', 'example'], 'wide-table')}
    ${simpleTable('Missing values by column', missing, ['column', 'missing', 'missingPct'])}
    ${panel('Automated profile reports', `<p class="section-lede">Reports were generated with ${escapeHtml(data.ydataProfile.generatedWith)}. Use them as a second view of the same source tables.</p><div class="download-row">${Object.values(data.ydataProfile.reports).map((report) => `<a class="button-link" href="/${escapeHtml(report.html)}" target="_blank" rel="noreferrer">Open ${escapeHtml(report.name)} report · ${fmt(report.rows)} rows</a>`).join('')}</div>`, 'callout-panel')}
    ${simpleTable('Duplicate checks', [
      { check: 'Exact duplicate rows', matches: counts.matchesExactRows, deliveries: counts.deliveriesExactRows },
      { check: 'Duplicate match IDs', matches: counts.matchesDuplicateIds, deliveries: counts.deliveriesDuplicateMatchIds },
      { check: 'Duplicate delivery keys', matches: '—', deliveries: counts.deliveriesDuplicateBallKeys },
    ], ['check', 'matches', 'deliveries'])}`
}

function cleaning() {
  const rows = data.cleaning.log
  const m = data.cleaning.summary.matches, d = data.cleaning.summary.deliveries
  return `${title('Cleaning log', 'SECTION 03')}
    <p class="section-lede">Problem → fix → affected rows. Missing and out-of-range values are preserved and flagged where removal would discard useful cricket context.</p>
    ${metricCards([['Match rows', `${fmt(m.before_rows)} → ${fmt(m.after_rows)}`], ['Delivery rows', `${fmt(d.before_rows)} → ${fmt(d.after_rows)}`], ['Match duplicate rows removed', m.exact_duplicates_removed], ['Delivery duplicate rows removed', d.exact_duplicates_removed]])}
    ${simpleTable('Cleaning decisions', rows, ['table', 'problem', 'fix', 'rows_affected', 'reason'], 'wide-table')}
    ${panel('How to read affected-row counts', '<p>Counts describe records touched by an operation and can overlap between cleaning steps. A count of zero means the check found no observed issue to change.</p>', 'callout-panel')}`
}

function manipulation() {
  const summary = data.manipulation.summary
  return `${title('Data manipulation', 'SECTION 04')}
    <p class="section-lede">The delivery-level table is joined to match information by match ID, then reshaped into season, batter, bowler, and innings summaries.</p>
    ${metricCards([['Joined deliveries', summary.merged_delivery_rows], ['Unique matches', summary.unique_matches], ['Unmatched deliveries', summary.unmatched_deliveries], ['Batter summaries', summary.batter_rows], ['Season summaries', summary.season_rows]])}
    <div class="chart-grid">${simpleTable('Top batters', data.manipulation.topBatters, ['batter', 'runs', 'balls', 'strike_rate', 'average', 'sixes', 'dismissals'])}${simpleTable('Death-over bowlers', data.manipulation.deathBowlers, ['bowler', 'death_balls', 'runs_conceded', 'wickets', 'economy'])}${simpleTable('Season scoring summary', data.manipulation.seasons, ['season', 'season_year', 'matches', 'sixes', 'average_first_innings_score'])}${simpleTable('Highest innings totals', data.manipulation.topInnings, ['match_id', 'inning', 'batting_team', 'runs', 'wickets', 'run_rate'])}</div>
    ${simpleTable('Team by season run pivot', data.manipulation.teamSeasonPivot, Object.keys(data.manipulation.teamSeasonPivot[0] || {}), 'wide-table')}`
}

function distributions() {
  const metrics = Object.entries(data.distributions.numericMetrics).flatMap(([source, rows]) => rows.map((row) => ({ source, ...row })))
  const first = data.distributions.firstInnings.summary
  const plots = data.distributions.plotManifest.plots
  const categorical = Object.entries(data.distributions.categoricalSummaries).flatMap(([source, groups]) => groups.slice(0, 8).map((group) => ({ source, column: group.column, values: group.values.slice(0, 6).map((item) => `${item.value} (${item.count})`).join(' · ') })))
  return `${title('Distributions and outliers', 'SECTION 05')}
    <p class="section-lede">Centre, spread, shape, normality, and outlier checks help distinguish typical values from unusual but valid cricket events.</p>
    ${metricCards([['First-innings mean', first.mean], ['Median', first.median], ['Range', `${first.min}—${first.max}`], ['Shape', first.skew_label], ['IQR outliers', first.iqr_outlier_count]])}
    ${simpleTable('Numeric distribution summary', metrics, ['source', 'column', 'count', 'mean', 'median', 'std', 'iqr', 'min', 'max', 'skew_label', 'normal_label', 'iqr_outlier_count', 'z3_outlier_count'], 'wide-table')}
    ${simpleTable('Frequent categorical values', categorical, ['source', 'column', 'values'], 'wide-table')}
    <div class="distribution-charts">${plotGallery(plots, 'Distribution diagnostic')}</div>`
}

function statistics() {
  const s = data.statistics
  const main = s.main_summary
  const metrics = Object.entries(main).filter(([key]) => key !== 'column').map(([key, value]) => [key.replaceAll('_', ' '), value])
  const tests = [
    { test: 'Toss winner proportion', estimate: s.toss_proportion_test.observed_proportion, p_value: s.toss_proportion_test.binomial_p, effect: s.toss_proportion_test.effect_difference },
    { test: 'Toss choice vs match result', estimate: s.chi_square_toss_result.chi2, p_value: s.chi_square_toss_result.p, effect: s.chi_square_toss_result.cramers_v },
    { test: 'Bat-first vs field-first scoring', estimate: s.group_comparison[0]?.observed_difference, p_value: s.group_comparison[0]?.welch_p, effect: s.group_comparison[0]?.cohens_d },
  ]
  return `${title('Statistics and inference', 'SECTION 06')}
    <p class="section-lede">The first-innings total is the primary numeric measure. Tests summarize evidence in this dataset; interpret small p-values alongside effect sizes and study design.</p>
    ${metricCards([['Measure', main.column], ['Mean', main.mean], ['Median', main.median], ['95% confidence interval', `${main.ci95_low}—${main.ci95_high}`], ['Bootstrap median interval', `${s.bootstrap_median_ci.ci95_low}—${s.bootstrap_median_ci.ci95_high}`], ['Most consistent season', s.most_consistent_season.season_year]])}
    ${simpleTable('Descriptive statistics', metrics.map(([measure, value]) => ({ measure, value })), ['measure', 'value'])}
    ${simpleTable('Hypothesis test summary', tests, ['test', 'estimate', 'p_value', 'effect'])}
    ${simpleTable('Season consistency', s.season_summary, ['season_year', 'count', 'mean', 'median', 'coefficient_of_variation'])}
    ${simpleTable('Group comparison', s.group_comparison, ['comparison', 'n_chasing', 'n_defending', 'mean_chasing', 'mean_defending', 'welch_p', 'mannwhitney_p', 'cohens_d', 'permutation_p'], 'wide-table')}
    ${simpleTable('Predictive model summary', [s.logistic_regression], ['n', 'accuracy', 'auc', 'target'])}
    ${plotGallery(['statistics/plots/sampling_means.png', 'statistics/plots/stratified_shares.png'], 'Statistics plot')}
    ${panel('Verification note', `<p><strong>Question:</strong> ${escapeHtml(s.ai_statistician_check.question)}</p><p><strong>Verified answer:</strong> ${escapeHtml(s.ai_statistician_check.answer)}</p><p><strong>Margin units:</strong> ${escapeHtml(s.margin_unit_limitation.decision)}</p>`, 'callout-panel')}`
}

function correlations() {
  const c = data.correlations
  const pearson = c.numeric.pearsonPairs.slice(0, 12)
  const spearman = c.numeric.spearmanPairs.slice(0, 12)
  const batter = c.batterStrikeRateAverage
  const venue = c.venueRelationships
  return `${title('Relationships and correlation', 'SECTION 07')}
    <p class="section-lede">Pearson describes linear association; Spearman measures rank association. Correlation does not establish cause.</p>
    ${metricCards([['Batter profiles', batter.qualified_batters], ['Batter threshold', `${batter.threshold_balls} balls`], ['Strike rate vs average (Pearson)', batter.pearson_r], ['Eligible venues', venue.eligible_venues], ['Venue relationship (Pearson)', venue.pearson_r]])}
    <div class="chart-grid">${simpleTable('Strongest Pearson pairs', pearson, ['left', 'right', 'r', 'p', 'strength'])}${simpleTable('Strongest Spearman pairs', spearman, ['left', 'right', 'r', 'p', 'strength'])}</div>
    ${simpleTable('Correlation cautions', c.correlationCautions, ['pair', 'line'])}
    ${plotGallery(c.plots, 'Correlation plot')}`
}

function visualisation() {
  const charts = data.charts
  const matrix = charts.teamSeasonWins
  return `${title('Visualisation gallery', 'SECTION 08')}
    <p class="section-lede">A line chart shows the seasonal scoring trend; bars and tables compare teams, players, and seasons.</p>
    <div class="chart-grid">${lineChart('Average first-innings score by season', charts.firstInningsBySeason, 'season', 'average_first_innings_score')}${barChart('Toss-winner wins by season', [...charts.tossWinnerBySeason].sort((a, b) => b.win_pct - a.win_pct).slice(0, 10), 'season', 'win_pct', 'teal', '%')}${barChart('Top run scorers', charts.topRunScorers, 'batter', 'runs', 'orange')}${barChart('Top wicket takers', charts.topWicketTakers, 'bowler', 'wickets', 'red')}</div>
    ${simpleTable('Team wins across seasons', matrix, ['team', ...charts.teamSeasonColumns], 'wide-table')}
    <h3 class="subheading">Top team seasons</h3><div class="chart-grid">${charts.smallMultiples.slice(0, 6).map((item) => barChart(`${item.team} wins by season`, item.values, 'season', 'wins', 'teal')).join('')}</div>`
}

function extraTools() {
  const players = data.extraPages.players
  const term = state.playerSearch.trim().toLowerCase()
  const matches = players.filter((player) => player.player.toLowerCase().includes(term)).slice(0, 15)
  const venue = data.extraPages.venues.find((row) => row.venue === state.venue) || data.extraPages.venues[0]
  return `${title('Player, team and venue tools', 'EXTRA TOOLS')}
    <div class="tool-grid">
      ${panel('Player career card', `<label class="field-label">Search batter or bowler<input id="player-search" type="search" value="${escapeHtml(state.playerSearch)}" placeholder="e.g. V Kohli"></label><div class="player-results">${matches.map((player) => `<article class="player-result"><h4>${escapeHtml(player.player)}</h4><p><b>Batting</b> · ${fmt(player.batter.matches)} matches · ${fmt(player.batter.runs)} runs · SR ${fmt(player.batter.strike_rate)} · Avg ${fmt(player.batter.average)}</p><p><b>Bowling</b> · ${fmt(player.bowler.wickets)} wickets · economy ${fmt(player.bowler.economy)}</p></article>`).join('') || '<p class="muted">No players found.</p>'}</div>`, 'tool-panel')}
      ${simpleTable('Team dashboard', data.extraPages.teams, ['team', 'matches', 'wins', 'win_pct'])}
      ${panel('Toss calculator by venue', `<label class="field-label">Venue<select id="venue-select">${data.extraPages.venues.map((row) => `<option value="${escapeHtml(row.venue)}" ${row.venue === venue.venue ? 'selected' : ''}>${escapeHtml(row.venue)}</option>`).join('')}</select></label><div class="toss-result"><strong id="venue-rate">${fmt(venue.toss_winner_win_pct)}%</strong><span id="venue-detail">Toss winner won ${fmt(venue.toss_winner_wins)} of ${fmt(venue.matches_with_result)} matches</span></div>`, 'tool-panel')}
      ${panel('Season selector', `<label class="field-label">Season: <strong id="season-slider-label">${state.sliderSeason === 0 ? 'All seasons' : escapeHtml(data.seasons[state.sliderSeason - 1])}</strong><input id="season-slider" type="range" min="0" max="${data.seasons.length}" value="${state.sliderSeason}"></label><p class="muted">Use this control to browse the season range; overview filters remain independent.</p>`, 'tool-panel')}
      ${panel('Download cleaned data', '<p class="section-lede">One match row represents one match. One delivery row represents one ball or delivery event.</p><div class="download-row"><a class="button-link" href="/cleaned/matches_cleaned.csv" download>Download cleaned matches</a><a class="button-link" href="/cleaned/deliveries_cleaned.csv" download>Download cleaned deliveries</a></div>', 'tool-panel')}
    </div>`
}

function insights() {
  const s = data.statistics
  const topTeam = data.extraPages.teams[0]
  const topBatter = data.charts.topRunScorers[0]
  const topBowler = data.charts.topWicketTakers[0]
  const first = data.charts.firstInningsBySeason
  const firstValue = s.group_comparison[0]
  const cards = [
    { n: '01', label: 'Toss outcome', heading: `The toss winner won ${s.toss_proportion_test.observed_proportion}% of decided matches`, proof: `${s.toss_proportion_test.successes} wins from ${s.toss_proportion_test.trials} decided matches · p = ${s.toss_proportion_test.binomial_p}`, so: 'A toss win alone is a weak predictor of the match result.' },
    { n: '02', label: 'Scoring context', heading: `First-innings totals differed by ${Math.abs(firstValue.observed_difference).toFixed(2)} runs`, proof: `Field-first mean ${firstValue.mean_defending} vs bat-first mean ${firstValue.mean_chasing} · Cohen’s d ${firstValue.cohens_d}`, so: 'The association is modest and does not prove the toss decision caused the difference.' },
    { n: '03', label: 'Teams', heading: `${topTeam.team} led with ${topTeam.wins} wins`, proof: `Next: Chennai Super Kings 138 · Kolkata Knight Riders 131`, so: 'Compare teams within season and account for historical franchise names.' },
    { n: '04', label: 'Batting', heading: `${topBatter.batter} scored ${fmt(topBatter.runs)} runs`, proof: 'The leading run total across the supplied ball-by-ball data.', so: 'Use average, strike rate, and matches played alongside cumulative runs.' },
    { n: '05', label: 'Bowling', heading: `${topBowler.bowler} took ${fmt(topBowler.wickets)} wickets`, proof: 'The highest wicket total in the supplied delivery data.', so: 'Wickets alone omit economy, overs, role, and match conditions.' },
  ]
  return `${title('Insights and conclusion', 'SECTION 09')}
    <div class="insight-grid">${cards.map((card) => `<article class="insight-card"><span class="insight-number">${card.n}</span><p class="eyebrow">${card.label}</p><h3>${card.heading}</h3><p>${card.proof}</p><div class="so-what"><strong>So what</strong><span>${card.so}</span></div></article>`).join('')}</div>
    <div class="chart-grid">${barChart('Toss winner win rate by decision', data.slices['ALL|ALL'].tossStats.map((row) => ({ label: row.decision, value: row.winRate })), 'label', 'value', 'teal', '%')}${lineChart('Seasonal first-innings scoring', first, 'season', 'average_first_innings_score')}</div>
    ${panel('Plain-English conclusion', '<p>The toss, venue, and batting-first choice explain only part of match outcomes. Toss winners won close to half of decided matches. Teams and conditions matter, and the observed scoring differences should not be treated as causal proof.</p><h4>Recommendations</h4><ol><li>Make toss decisions using venue, conditions, and team strengths rather than toss-win percentage alone.</li><li>Compare players with per-match and rate-based measures as well as totals.</li></ol>', 'conclusion-panel')}`
}

function renderPage() {
  const pages = {
    overview,
    profile,
    cleaning,
    manipulation,
    distributions,
    statistics,
    correlations,
    visualisation,
    extra: extraTools,
    insights,
  }
  app.innerHTML = `<nav class="view-tabs" aria-label="Dashboard sections">${[
    ['overview', 'Overview'], ['profile', 'Data profile'], ['cleaning', 'Cleaning'], ['manipulation', 'Manipulation'], ['distributions', 'Distributions'], ['statistics', 'Statistics'], ['correlations', 'Correlations'], ['visualisation', 'Visualisation'], ['extra', 'Player & Team'], ['insights', 'Insights'],
  ].map(([key, label]) => `<button type="button" data-view="${key}" class="${state.view === key ? 'active' : ''}" ${state.view === key ? 'aria-current="page"' : ''}>${label}</button>`).join('')}</nav><div class="page-content">${pages[state.view]()}</div>`
}

app.addEventListener('click', (event) => {
  const viewButton = event.target.closest('[data-view]')
  if (viewButton) {
    event.preventDefault()
    state.view = viewButton.dataset.view
    renderPage()
    app.focus({ preventScroll: true })
    window.scrollTo({ top: 0, behavior: 'smooth' })
    return
  }
  const profileButton = event.target.closest('[data-profile]')
  if (profileButton) {
    state.profileTable = profileButton.dataset.profile
    renderPage()
  }
})

app.addEventListener('change', (event) => {
  if (event.target.name === 'season') state.season = event.target.value
  if (event.target.name === 'team') state.team = event.target.value
  if (event.target.id === 'venue-select') state.venue = event.target.value
  if (event.target.id === 'season-slider') state.sliderSeason = Number(event.target.value)
  renderPage()
})

app.addEventListener('input', (event) => {
  if (event.target.id === 'player-search') {
    state.playerSearch = event.target.value
    const cursor = event.target.selectionStart
    renderPage()
    const input = app.querySelector('#player-search')
    input?.focus()
    input?.setSelectionRange(cursor, cursor)
  }
  if (event.target.id === 'season-slider') {
    state.sliderSeason = Number(event.target.value)
    const label = app.querySelector('#season-slider-label')
    if (label) label.textContent = state.sliderSeason === 0 ? 'All seasons' : data.seasons[state.sliderSeason - 1]
  }
})

try {
  const response = await fetch('/dashboardData.json')
  if (!response.ok) throw new Error(`Dashboard data request failed (${response.status})`)
  data = await response.json()
  state.venue = data.extraPages.venues[0]?.venue || ''
  renderPage()
} catch (error) {
  console.error(error)
  app.innerHTML = `<section class="error-state"><p class="eyebrow">DATA LOAD ERROR</p><h1>Dashboard data could not be loaded</h1><p>Start the app through the frontend development server and confirm <code>public/dashboardData.json</code> exists.</p></section>`
}
