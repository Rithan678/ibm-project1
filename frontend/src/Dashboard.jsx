import { useMemo, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Activity, Trophy, Users } from 'lucide-react'
import dashboardData from './dashboardData.json'
import './dashboard.css'

const COLORS = {
  lime: '#dff55a',
  teal: '#38c7bd',
  orange: '#f2a65a',
  red: '#ef6f6c',
  text: '#edf1ef',
  muted: '#9aa6a3',
}

function ChartTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  return (
    <div className="chart-tooltip">
      {label ? <span>{label}</span> : null}
      <strong>{payload[0].value}</strong>
    </div>
  )
}

function ChartPanel({ title, eyebrow, children, wide = false }) {
  return (
    <section className={`chart-panel${wide ? ' chart-panel-wide' : ''}`}>
      <div className="panel-heading">
        <h2>{title}</h2>
        <span>{eyebrow}</span>
      </div>
      <div className="chart-body">{children}</div>
    </section>
  )
}

function HorizontalBar({ data, dataKey, nameKey, color, axisSuffix = '' }) {
  return (
    <ResponsiveContainer width="100%" height="100%">
      <BarChart data={data} layout="vertical" margin={{ top: 4, right: 12, bottom: 4, left: 8 }}>
        <CartesianGrid stroke="rgba(255,255,255,.07)" horizontal={false} />
        <XAxis
          type="number"
          axisLine={false}
          tickLine={false}
          tick={{ fill: COLORS.muted, fontSize: 11 }}
          tickFormatter={(value) => `${value}${axisSuffix}`}
        />
        <YAxis
          type="category"
          dataKey={nameKey}
          width={125}
          axisLine={false}
          tickLine={false}
          tick={{ fill: COLORS.text, fontSize: 11 }}
        />
        <Tooltip content={<ChartTooltip />} cursor={{ fill: 'rgba(255,255,255,.04)' }} />
        <Bar dataKey={dataKey} fill={color} radius={[0, 3, 3, 0]} barSize={14} />
      </BarChart>
    </ResponsiveContainer>
  )
}

export default function Dashboard() {
  const [season, setSeason] = useState('ALL')
  const [team, setTeam] = useState('ALL')
  const [view, setView] = useState('overview')
  const [profileTable, setProfileTable] = useState('matches')
  const [profileView, setProfileView] = useState('columns')
  const [distributionView, setDistributionView] = useState('numeric')
  const [playerSearch, setPlayerSearch] = useState('V Kohli')
  const [tossVenue, setTossVenue] = useState(dashboardData.extraPages.venues[0]?.venue || 'Wankhede Stadium')

  const slice = useMemo(
    () => dashboardData.slices[`${season}|${team}`],
    [season, team],
  )

  const kpis = [
    { label: 'Matches', value: slice.kpis.matches.toLocaleString(), icon: Activity },
    { label: 'Teams', value: slice.kpis.teams.toLocaleString(), icon: Users },
    { label: 'Toss -> Win', value: `${slice.kpis.tossWinRate}%`, icon: Trophy },
    { label: 'Total runs', value: slice.kpis.runs.toLocaleString(), icon: Activity },
    { label: 'Wickets', value: slice.kpis.wickets.toLocaleString(), icon: Trophy },
  ]

  if (view === 'extra') {
    const selectedPlayer = dashboardData.extraPages.players.find((player) => player.player.toLowerCase().includes(playerSearch.toLowerCase()))
    const selectedVenue = dashboardData.extraPages.venues.find((venue) => venue.venue === tossVenue)
    return (
      <main className="dashboard">
        <header className="header"><div><p className="eyebrow">Match intelligence</p><h1>Team, player & toss calculator</h1></div></header>
        <nav className="view-tabs" aria-label="Dashboard sections">
          <button type="button" onClick={() => setView('overview')}>Overview</button>
          <button type="button" onClick={() => setView('profile')}>Data profile</button>
          <button type="button" onClick={() => setView('cleaning')}>Cleaning</button>
          <button type="button" onClick={() => setView('manipulation')}>Manipulation</button>
          <button type="button" onClick={() => setView('distributions')}>Distributions</button>
          <button type="button" onClick={() => setView('statistics')}>Statistics</button>
          <button type="button" onClick={() => setView('correlations')}>Correlations</button>
          <button type="button" onClick={() => setView('visualisation')}>Visualisation</button>
          <button className="active" type="button">Player & Team</button>
          <button type="button" onClick={() => setView('insights')}>Insights</button>
        </nav>
        <section className="extra-grid">
          <section className="profile-table-wrap"><h3>Player career card</h3><label className="extra-search"><span>Search player</span><input value={playerSearch} onChange={(event) => setPlayerSearch(event.target.value)} placeholder="e.g. V Kohli" /></label>{selectedPlayer ? <div className="player-card"><strong>{selectedPlayer.player}</strong><p>{selectedPlayer.batter.matches} matches · {selectedPlayer.batter.runs} runs · SR {selectedPlayer.batter.strike_rate} · Avg {selectedPlayer.batter.average || '-'}</p><p>{selectedPlayer.bowler.wickets} wickets · economy {selectedPlayer.bowler.economy || '-'}</p></div> : <p>No player found</p>}</section>
          <section className="profile-table-wrap"><h3>Team dashboard</h3><table className="profile-table"><thead><tr><th>Team</th><th>Matches</th><th>Wins</th><th>Win %</th></tr></thead><tbody>{dashboardData.extraPages.teams.map((row) => <tr key={row.team}><td><strong>{row.team}</strong></td><td>{row.matches}</td><td>{row.wins}</td><td>{row.win_pct}%</td></tr>)}</tbody></table></section>
          <section className="profile-table-wrap"><h3>Toss calculator</h3><label className="extra-search"><span>Venue</span><select value={tossVenue} onChange={(event) => setTossVenue(event.target.value)}>{dashboardData.extraPages.venues.map((venue) => <option key={venue.venue} value={venue.venue}>{venue.venue}</option>)}</select></label>{selectedVenue ? <div className="toss-calculator"><strong>{selectedVenue.toss_winner_win_pct}%</strong><span>Toss winner won {selectedVenue.toss_winner_wins} of {selectedVenue.matches_with_result} matches</span></div> : null}</section>
          <section className="profile-table-wrap"><h3>Season slider</h3><label className="season-slider"><span>{season === 'ALL' ? 'All seasons' : season}</span><input type="range" min="0" max={dashboardData.seasons.length} value={season === 'ALL' ? 0 : dashboardData.seasons.indexOf(season) + 1} onChange={(event) => setSeason(event.target.value === '0' ? 'ALL' : dashboardData.seasons[Number(event.target.value) - 1])}/></label></section>
          <section className="profile-table-wrap"><h3>Data table</h3><p className="one-row">One match row represents one match; one delivery row represents one ball.</p><a className="download-button" href="/cleaned/matches_cleaned.csv" download>Download cleaned matches</a><a className="download-button" href="/cleaned/deliveries_cleaned.csv" download>Download cleaned deliveries</a></section>
        </section>
      </main>
    )
  }

  if (view === 'insights') {
    return (
      <main className="dashboard">
        <header className="header"><div><p className="eyebrow">Match intelligence</p><h1>Insights & conclusion</h1></div></header>
        <nav className="view-tabs" aria-label="Dashboard sections">
          <button type="button" onClick={() => setView('overview')}>Overview</button>
          <button type="button" onClick={() => setView('profile')}>Data profile</button>
          <button type="button" onClick={() => setView('cleaning')}>Cleaning</button>
          <button type="button" onClick={() => setView('manipulation')}>Manipulation</button>
          <button type="button" onClick={() => setView('distributions')}>Distributions</button>
          <button type="button" onClick={() => setView('statistics')}>Statistics</button>
          <button type="button" onClick={() => setView('correlations')}>Correlations</button>
          <button type="button" onClick={() => setView('visualisation')}>Visualisation</button>
          <button type="button" onClick={() => setView('extra')}>Player & Team</button>
          <button className="active" type="button">Insights</button>
        </nav>
        <section className="insights-page">
          <div className="insight-list">
            <article><span>1 · Most important</span><h3>Batting first choices scored 8.46 fewer runs</h3><p><strong>Show:</strong> field-first mean 168.57 vs bat-first 160.11 (Welch p≈1.17×10⁻⁵, d=-0.266). <strong>So what:</strong> toss choice is associated with scoring context, not proof of cause.</p></article>
            <article><span>2 · Toss decision</span><h3>Toss-winner win proportion was 50.83%</h3><p><strong>Show:</strong> 554 of 1,090 matches; binomial p=0.303. <strong>So what:</strong> do not claim a toss winner advantage without stronger evidence.</p></article>
            <article><span>3 · Toss vs result</span><h3>Toss decision and match result were weakly associated</h3><p><strong>Show:</strong> chi-square p=0.8356, Cramer's V=0.028. <strong>So what:</strong> relationship is negligible.</p></article>
            <article><span>4 · Team</span><h3>Mumbai Indians led with 144 wins</h3><p><strong>Show:</strong> Chennai 138 and Kolkata 131. <strong>So what:</strong> era and team strength context matter.</p></article>
            <article><span>5 · Player</span><h3>V Kohli led runs; YS Chahal led wickets</h3><p><strong>Show:</strong> 8,014 runs and 213 wickets. <strong>So what:</strong> use strike/economy metrics before declaring one player consistently best.</p></article>
          </div>
          <div className="insight-conclusion"><h3>Plain-English conclusion</h3><p>Toss, venue and batting first explain only part of IPL match outcomes. The toss-winner proportion was 50.83%, and toss decision had almost no association with match result. Bat-first and field-first matches differed in first-innings totals, but the effect was small. Venue and team context remain important.</p><h3>Recommendations</h3><ol><li>Make toss decisions from venue and team conditions, not toss win percentage alone.</li><li>Invest in consistent batting and death-bowling performance with venue context.</li></ol><a className="download-button" href="/cleaned/matches_cleaned.csv" download>Download cleaned matches CSV</a><a className="download-button" href="/cleaned/deliveries_cleaned.csv" download>Download cleaned deliveries CSV</a></div>
        </section>
      </main>
    )
  }

  return (
    <main className="dashboard">
      <header className="header">
        <div>
          <p className="eyebrow">Match intelligence</p>
          <h1>Cricket Performance Console</h1>
        </div>
        <aside className="project-details" aria-label="Student and project details">
          <div className="project-person">
            <span>Student</span>
            <strong>Rithan Dsouza</strong>
          </div>
          <dl>
            <div><dt>Reg No</dt><dd>26250182</dd></div>
            <div><dt>Branch</dt><dd>MCA</dd></div>
            <div><dt>Year</dt><dd>1</dd></div>
            <div><dt>College</dt><dd>St. Aloysius College</dd></div>
            <div><dt>Date</dt><dd>19/12/2026</dd></div>
          </dl>
          <div className="project-info">
            <strong>IPL 2008–2024: does winning the toss win the match?</strong>
            <p>Data source: Kaggle</p>
            <a href="https://www.kaggle.com/datasets/patrickb1912/ipl-complete-dataset-20082020" target="_blank" rel="noreferrer">View dataset</a>
          </div>
        </aside>
      </header>

      <nav className="view-tabs" aria-label="Dashboard sections">
        <button className={view === 'overview' ? 'active' : ''} type="button" onClick={() => setView('overview')}>Overview</button>
        <button className={view === 'profile' ? 'active' : ''} type="button" onClick={() => setView('profile')}>Data profile</button>
        <button className={view === 'cleaning' ? 'active' : ''} type="button" onClick={() => setView('cleaning')}>Cleaning</button>
        <button className={view === 'manipulation' ? 'active' : ''} type="button" onClick={() => setView('manipulation')}>Manipulation</button>
        <button className={view === 'distributions' ? 'active' : ''} type="button" onClick={() => setView('distributions')}>Distributions</button>
        <button className={view === 'statistics' ? 'active' : ''} type="button" onClick={() => setView('statistics')}>Statistics</button>
        <button className={view === 'correlations' ? 'active' : ''} type="button" onClick={() => setView('correlations')}>Correlations</button>
        <button className={view === 'visualisation' ? 'active' : ''} type="button" onClick={() => setView('visualisation')}>Visualisation</button>
        <button className={view === 'extra' ? 'active' : ''} type="button" onClick={() => setView('extra')}>Player & Team</button>
        <button className={view === 'insights' ? 'active' : ''} type="button" onClick={() => setView('insights')}>Insights</button>
      </nav>

      {view === 'overview' ? (
      <>
      <section className="filters" aria-label="Dashboard filters">
        <label>
          <span>Season</span>
          <select value={season} onChange={(event) => setSeason(event.target.value)}>
            <option value="ALL">All seasons</option>
            {dashboardData.seasons.map((item) => <option key={item} value={item}>{item}</option>)}
          </select>
        </label>
        <label>
          <span>Team</span>
          <select value={team} onChange={(event) => setTeam(event.target.value)}>
            <option value="ALL">All teams</option>
            {dashboardData.teams.map((item) => <option key={item} value={item}>{item}</option>)}
          </select>
        </label>
      </section>

      <section className="kpi-grid" aria-label="Key statistics">
        {kpis.map(({ label, value, icon: Icon }) => (
          <article className="kpi" key={label}>
            <div className="kpi-label"><Icon size={14} /><span>{label}</span></div>
            <strong>{value}</strong>
          </article>
        ))}
      </section>

      <section className="chart-grid">
        <ChartPanel title="Match volume by season" eyebrow="Filtered result" wide>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={slice.seasonVolume} margin={{ top: 8, right: 8, bottom: 4, left: 0 }}>
              <CartesianGrid stroke="rgba(255,255,255,.07)" vertical={false} />
              <XAxis dataKey="season" axisLine={false} tickLine={false} tick={{ fill: COLORS.muted, fontSize: 11 }} />
              <YAxis axisLine={false} tickLine={false} tick={{ fill: COLORS.muted, fontSize: 11 }} />
              <Tooltip content={<ChartTooltip />} cursor={{ fill: 'rgba(255,255,255,.04)' }} />
              <Bar dataKey="matches" fill={COLORS.lime} radius={[3, 3, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartPanel>

        <ChartPanel title="Top winning teams" eyebrow="Match wins">
          <HorizontalBar data={slice.winners} dataKey="wins" nameKey="team" color={COLORS.teal} />
        </ChartPanel>

        <ChartPanel title="Toss decision impact" eyebrow="Win rate">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={slice.tossStats} margin={{ top: 8, right: 8, bottom: 4, left: 0 }}>
              <CartesianGrid stroke="rgba(255,255,255,.07)" vertical={false} />
              <XAxis dataKey="decision" axisLine={false} tickLine={false} tick={{ fill: COLORS.text, fontSize: 11 }} />
              <YAxis axisLine={false} tickLine={false} tick={{ fill: COLORS.muted, fontSize: 11 }} tickFormatter={(value) => `${value}%`} />
              <Tooltip content={<ChartTooltip />} cursor={{ fill: 'rgba(255,255,255,.04)' }} />
              <Bar dataKey="winRate" fill={COLORS.teal} radius={[3, 3, 0, 0]} barSize={54} />
            </BarChart>
          </ResponsiveContainer>
        </ChartPanel>

        <ChartPanel title="Leading run scorers" eyebrow="Batting total">
          <HorizontalBar data={slice.batting} dataKey="runs" nameKey="batter" color={COLORS.orange} />
        </ChartPanel>

        <ChartPanel title="Leading wicket takers" eyebrow="Dismissals">
          <HorizontalBar data={slice.bowling} dataKey="wickets" nameKey="bowler" color={COLORS.red} />
        </ChartPanel>
      </section>
      </>
      ) : view === 'profile' ? (
      <section className="profile-page" aria-label="Data profile">
        <div className="profile-heading">
          <div>
            <p className="eyebrow">Section 2</p>
            <h2>Data profile</h2>
          </div>
          <div className="profile-tabs">
            <button className={profileTable === 'matches' ? 'active' : ''} type="button" onClick={() => setProfileTable('matches')}>Matches</button>
            <button className={profileTable === 'deliveries' ? 'active' : ''} type="button" onClick={() => setProfileTable('deliveries')}>Deliveries</button>
          </div>
        </div>

        {(() => {
          const shape = dashboardData.tableShape[profileTable]
          return (
            <div className="profile-summary">
              <div><span>Rows</span><strong>{shape.rows.toLocaleString()}</strong></div>
              <div><span>Columns</span><strong>{shape.columns}</strong></div>
              <div><span>Memory</span><strong>{(shape.memoryBytes / 1024 / 1024).toFixed(1)} MB</strong></div>
            </div>
          )
        })()}

        {profileTable === 'deliveries' ? (
          <div className="season-profile-card batter-profile-card">
            <div><span>Column</span><strong>batter</strong></div>
            <div><span>Type</span><strong>{dashboardData.focusedProfiles.deliveries_batter.dtype}</strong></div>
            <div><span>Missing</span><strong>{dashboardData.focusedProfiles.deliveries_batter.missingPct.toFixed(2)}%</strong></div>
            <div><span>Unique</span><strong>{dashboardData.focusedProfiles.deliveries_batter.unique}</strong></div>
            <div><span>Top batter</span><strong>{dashboardData.focusedProfiles.deliveries_batter.top}</strong></div>
            <div><span>Deliveries</span><strong>{dashboardData.focusedProfiles.deliveries_batter.topFrequency}</strong></div>
          </div>
        ) : null}

        {profileTable === 'matches' ? (
          <div className="focused-profile-grid">
          <div className="season-profile-card">
            <div><span>Column</span><strong>season</strong></div>
            <div><span>Type</span><strong>{dashboardData.focusedProfiles.season.dtype}</strong></div>
            <div><span>Missing</span><strong>{dashboardData.focusedProfiles.season.missingPct.toFixed(2)}%</strong></div>
            <div><span>Unique</span><strong>{dashboardData.focusedProfiles.season.unique}</strong></div>
            <div><span>Range</span><strong>{dashboardData.focusedProfiles.season.first} - {dashboardData.focusedProfiles.season.last}</strong></div>
            <div><span>Top value</span><strong>{dashboardData.focusedProfiles.season.top} ({dashboardData.focusedProfiles.season.topFrequency})</strong></div>
          </div>
          <div className="season-profile-card city-profile-card">
            <div><span>Column</span><strong>city</strong></div>
            <div><span>Type</span><strong>{dashboardData.focusedProfiles.city.dtype}</strong></div>
            <div><span>Missing</span><strong>{dashboardData.focusedProfiles.city.missingPct.toFixed(2)}%</strong></div>
            <div><span>Unique</span><strong>{dashboardData.focusedProfiles.city.unique}</strong></div>
            <div><span>Top city</span><strong>{dashboardData.focusedProfiles.city.top}</strong></div>
            <div><span>Top frequency</span><strong>{dashboardData.focusedProfiles.city.topFrequency}</strong></div>
          </div>
          <div className="season-profile-card venue-profile-card">
            <div><span>Column</span><strong>venue</strong></div>
            <div><span>Type</span><strong>{dashboardData.focusedProfiles.venue.dtype}</strong></div>
            <div><span>Missing</span><strong>{dashboardData.focusedProfiles.venue.missingPct.toFixed(2)}%</strong></div>
            <div><span>Unique</span><strong>{dashboardData.focusedProfiles.venue.unique}</strong></div>
            <div><span>Top venue</span><strong>{dashboardData.focusedProfiles.venue.top}</strong></div>
            <div><span>Top frequency</span><strong>{dashboardData.focusedProfiles.venue.topFrequency}</strong></div>
          </div>
          <div className="season-profile-card toss-profile-card">
            <div><span>Column</span><strong>toss_winner</strong></div>
            <div><span>Type</span><strong>{dashboardData.focusedProfiles.toss_winner.dtype}</strong></div>
            <div><span>Missing</span><strong>{dashboardData.focusedProfiles.toss_winner.missingPct.toFixed(2)}%</strong></div>
            <div><span>Unique</span><strong>{dashboardData.focusedProfiles.toss_winner.unique}</strong></div>
            <div><span>Top team</span><strong>{dashboardData.focusedProfiles.toss_winner.top}</strong></div>
            <div><span>Toss wins</span><strong>{dashboardData.focusedProfiles.toss_winner.topFrequency}</strong></div>
          </div>
          <div className="season-profile-card toss-decision-profile-card">
            <div><span>Column</span><strong>toss_decision</strong></div>
            <div><span>Type</span><strong>{dashboardData.focusedProfiles.toss_decision.dtype}</strong></div>
            <div><span>Missing</span><strong>{dashboardData.focusedProfiles.toss_decision.missingPct.toFixed(2)}%</strong></div>
            <div><span>Unique</span><strong>{dashboardData.focusedProfiles.toss_decision.unique}</strong></div>
            <div><span>Top decision</span><strong>{dashboardData.focusedProfiles.toss_decision.top}</strong></div>
            <div><span>Frequency</span><strong>{dashboardData.focusedProfiles.toss_decision.topFrequency} ({dashboardData.focusedProfiles.toss_decision.topPct.toFixed(2)}%)</strong></div>
          </div>
          <div className="season-profile-card winner-profile-card">
            <div><span>Column</span><strong>winner</strong></div>
            <div><span>Type</span><strong>{dashboardData.focusedProfiles.winner.dtype}</strong></div>
            <div><span>Missing</span><strong>{dashboardData.focusedProfiles.winner.missingPct.toFixed(2)}%</strong></div>
            <div><span>Unique</span><strong>{dashboardData.focusedProfiles.winner.unique}</strong></div>
            <div><span>Top team</span><strong>{dashboardData.focusedProfiles.winner.top}</strong></div>
            <div><span>Wins</span><strong>{dashboardData.focusedProfiles.winner.topFrequency}</strong></div>
          </div>
          <div className="season-profile-card result-margin-profile-card">
            <div><span>Column</span><strong>result_margin</strong></div>
            <div><span>Type</span><strong>{dashboardData.focusedProfiles.result_margin.dtype}</strong></div>
            <div><span>Missing</span><strong>{dashboardData.focusedProfiles.result_margin.missingPct.toFixed(2)}%</strong></div>
            <div><span>Unique</span><strong>{dashboardData.focusedProfiles.result_margin.unique}</strong></div>
            <div><span>Range</span><strong>{dashboardData.focusedProfiles.result_margin.min} - {dashboardData.focusedProfiles.result_margin.max}</strong></div>
            <div><span>Top margin</span><strong>{dashboardData.focusedProfiles.result_margin.top} ({dashboardData.focusedProfiles.result_margin.topFrequency})</strong></div>
          </div>
          <div className="season-profile-card player-profile-card">
            <div><span>Column</span><strong>player_of_match</strong></div>
            <div><span>Type</span><strong>{dashboardData.focusedProfiles.player_of_match.dtype}</strong></div>
            <div><span>Missing</span><strong>{dashboardData.focusedProfiles.player_of_match.missingPct.toFixed(2)}%</strong></div>
            <div><span>Unique</span><strong>{dashboardData.focusedProfiles.player_of_match.unique}</strong></div>
            <div><span>Top player</span><strong>{dashboardData.focusedProfiles.player_of_match.top}</strong></div>
            <div><span>Awards</span><strong>{dashboardData.focusedProfiles.player_of_match.topFrequency}</strong></div>
          </div>
          </div>
        ) : null}

        <div className="duplicate-grid" aria-label="Duplicate checks">
          {profileTable === 'matches' ? (
            <>
              <div><span>Exact duplicate rows</span><strong>{dashboardData.duplicates.matchesExactRows}</strong></div>
              <div><span>Duplicate match IDs</span><strong>{dashboardData.duplicates.matchesDuplicateIds}</strong></div>
            </>
          ) : (
            <>
              <div><span>Exact duplicate rows</span><strong>{dashboardData.duplicates.deliveriesExactRows}</strong></div>
              <div><span>Repeated match IDs</span><strong>{dashboardData.duplicates.deliveriesDuplicateMatchIds.toLocaleString()}</strong></div>
              <div><span>Duplicate ball keys</span><strong>{dashboardData.duplicates.deliveriesDuplicateBallKeys}</strong></div>
            </>
          )}
        </div>

        <div className="profile-view-tabs">
          <button className={profileView === 'columns' ? 'active' : ''} type="button" onClick={() => setProfileView('columns')}>Column profile</button>
          <button className={profileView === 'numeric' ? 'active' : ''} type="button" onClick={() => setProfileView('numeric')}>Numeric summary</button>
          <button className={profileView === 'categorical' ? 'active' : ''} type="button" onClick={() => setProfileView('categorical')}>Categorical summary</button>
          <button className={profileView === 'missing' ? 'active' : ''} type="button" onClick={() => setProfileView('missing')}>Missing values</button>
          <button className={profileView === 'dictionary' ? 'active' : ''} type="button" onClick={() => setProfileView('dictionary')}>Data dictionary</button>
          <button className={profileView === 'ydata' ? 'active' : ''} type="button" onClick={() => setProfileView('ydata')}>ydata report</button>
        </div>

        {profileView === 'numeric' ? (
          <div className="profile-table-wrap">
            <table className="profile-table numeric-profile-table">
              <thead>
                <tr>
                  <th>Column</th>
                  <th>Count</th>
                  <th>Mean</th>
                  <th>Std</th>
                  <th>Min</th>
                  <th>Q1</th>
                  <th>Median</th>
                  <th>Q3</th>
                  <th>Max</th>
                  <th>Range check</th>
                </tr>
              </thead>
              <tbody>
                {dashboardData.numericSummaries[profileTable].map((row) => (
                  <tr key={row.column}>
                    <td><strong>{row.column}</strong></td>
                    <td>{row.count.toLocaleString()}</td>
                    <td>{row.mean ?? '-'}</td>
                    <td>{row.std ?? '-'}</td>
                    <td>{row.min ?? '-'}</td>
                    <td>{row.q1 ?? '-'}</td>
                    <td>{row.median ?? '-'}</td>
                    <td>{row.q3 ?? '-'}</td>
                    <td>{row.max ?? '-'}</td>
                    <td>
                      {row.invalidCount === 0 ? <span className="range-ok">0 outside range</span> : <span className="range-warning">{row.invalidCount.toLocaleString()} to verify</span>}
                      {row.rangeNote ? <small className="range-note">{row.rangeNote}</small> : null}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : profileView === 'categorical' ? (
          <div className="profile-table-wrap">
            <table className="profile-table">
              <thead>
                <tr>
                  <th>Column</th>
                  <th>Count</th>
                  <th>Unique</th>
                  <th>Top value</th>
                  <th>Frequency</th>
                  <th>Frequency %</th>
                </tr>
              </thead>
              <tbody>
                {dashboardData.categoricalSummaries[profileTable].map((row) => (
                  <tr key={row.column}>
                    <td><strong>{row.column}</strong></td>
                    <td>{row.count.toLocaleString()}</td>
                    <td>{row.unique.toLocaleString()}</td>
                    <td className="example-cell">{row.top || '-'}</td>
                    <td>{row.frequency.toLocaleString()}</td>
                    <td>{row.frequencyPct.toFixed(2)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : profileView === 'missing' ? (
          <>
            <div className="profile-table-wrap">
              <table className="profile-table">
                <thead>
                  <tr><th>Column</th><th>Missing</th><th>Missing %</th></tr>
                </thead>
                <tbody>
                  {dashboardData.missingSummary[profileTable].map((row) => (
                    <tr key={row.column}>
                      <td><strong>{row.column}</strong></td>
                      <td>{row.missing.toLocaleString()}</td>
                      <td><span className={row.missingPct > 10 ? 'missing-high' : ''}>{row.missingPct.toFixed(2)}%</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {profileTable === 'matches' ? (
              <div className="duplicate-grid">
                <div><span>Winner + Player missing together</span><strong>{dashboardData.missingSummary.patterns.matches.winnerAndPlayerMissingTogether}</strong></div>
                <div><span>Target runs + overs missing together</span><strong>{dashboardData.missingSummary.patterns.matches.targetsMissingTogether}</strong></div>
              </div>
            ) : (
              <div className="duplicate-grid">
                <div><span>Wicket fields missing together</span><strong>{dashboardData.missingSummary.patterns.deliveries.wicketFieldsMissingTogether.toLocaleString()}</strong></div>
                <div><span>Fielder missing on wickets</span><strong>{dashboardData.missingSummary.patterns.deliveries.fielderMissingOnWickets.toLocaleString()}</strong></div>
                <div><span>Wickets missing dismissed player</span><strong>{dashboardData.missingSummary.patterns.deliveries.wicketsMissingDismissedPlayer}</strong></div>
              </div>
            )}
          </>
        ) : profileView === 'dictionary' ? (
          <div className="profile-table-wrap">
            <table className="profile-table dictionary-table">
              <thead>
                <tr><th>Column</th><th>Meaning</th><th>Type</th><th>Unit</th><th>Problems found</th></tr>
              </thead>
              <tbody>
                {dashboardData.dataDictionary[profileTable].map((row) => (
                  <tr key={row.column}>
                    <td><strong>{row.column}</strong></td>
                    <td>{row.meaning}</td>
                    <td><span className="classification-tag">{row.type}</span></td>
                    <td>{row.unit}</td>
                    <td className="problem-cell">{row.problems}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : profileView === 'ydata' ? (
          <div className="ydata-profile-page">
            <div className="report-links">
              {Object.entries(dashboardData.ydataProfile.reports).map(([table, report]) => (
                <a key={table} href={`/reports/${table}_profiling.html`} target="_blank" rel="noreferrer">
                  Open {table} profiling report
                </a>
              ))}
            </div>

            <div className="comparison-grid">
              <article>
                <h3>Confirmed by ydata</h3>
                <ul>
                  {[...dashboardData.ydataProfile.comparison.confirmedMatches, ...dashboardData.ydataProfile.comparison.confirmedDeliveries].map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </article>
              <article>
                <h3>Context ydata alone cannot decide</h3>
                <ul>
                  {dashboardData.ydataProfile.comparison.contextNeeded.map((item) => <li key={item}>{item}</li>)}
                </ul>
              </article>
            </div>

            {Object.entries(dashboardData.ydataProfile.reports).map(([table, report]) => (
              <section className="report-alerts" key={table}>
                <h3>{table} alerts</h3>
                <div className="alert-list">
                  {report.alerts.map((alert) => <span key={alert}>{alert}</span>)}
                </div>
              </section>
            ))}
          </div>
        ) : (
        <div className="profile-table-wrap">
          <table className="profile-table">
            <thead>
              <tr>
                <th>Column</th>
                <th>Classification</th>
                <th>Dtype</th>
                <th>Non-null</th>
                <th>Missing</th>
                <th>Missing %</th>
                <th>Unique</th>
                <th>Example</th>
              </tr>
            </thead>
            <tbody>
              {dashboardData.profiles[profileTable].map((row) => (
                <tr key={row.column}>
                  <td><strong>{row.column}</strong></td>
                  <td><span className="classification-tag">{row.classification}</span></td>
                  <td><code>{row.dtype}</code></td>
                  <td>{row.nonNull.toLocaleString()}</td>
                  <td>{row.missing.toLocaleString()}</td>
                  <td><span className={row.missingPct > 10 ? 'missing-high' : ''}>{row.missingPct.toFixed(2)}%</span></td>
                  <td>{row.unique.toLocaleString()}</td>
                  <td className="example-cell">{row.example || '-'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        )}
      </section>
      ) : view === 'cleaning' ? (
      <section className="cleaning-page" aria-label="Data cleaning">
        <div className="profile-heading">
          <div>
            <p className="eyebrow">Section 3</p>
            <h2>Cleaning &amp; before/after</h2>
          </div>
        </div>

        <div className="cleaning-summary">
          {['matches','deliveries'].map((table) => {
            const summary = dashboardData.cleaning.summary[table]
            return (
              <article key={table}>
                <h3>{table}</h3>
                <div><span>Rows</span><strong>{summary.before_rows.toLocaleString()} → {summary.after_rows.toLocaleString()}</strong></div>
                <div><span>Columns</span><strong>{summary.before_columns} → {summary.after_columns}</strong></div>
                <div><span>Exact duplicates removed</span><strong>{summary.exact_duplicates_removed}</strong></div>
              </article>
            )
          })}
        </div>

        <div className="profile-table-wrap">
          <table className="profile-table cleaning-table">
            <thead>
              <tr><th>Table</th><th>Problem</th><th>Fix</th><th>Rows affected</th><th>Reason</th></tr>
            </thead>
            <tbody>
              {dashboardData.cleaning.log.map((row, index) => (
                <tr key={`${row.table}-${row.problem}-${index}`}>
                  <td><strong>{row.table}</strong></td>
                  <td>{row.problem}</td>
                  <td>{row.fix}</td>
                  <td>{Number(row.rows_affected).toLocaleString()}</td>
                  <td className="problem-cell">{row.reason}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      ) : view === 'manipulation' ? (
      <section className="manipulation-page" aria-label="Data manipulation">
        <div className="profile-heading"><div><p className="eyebrow">Section 4</p><h2>Manipulation & shaped tables</h2></div></div>

        <div className="manipulation-summary">
          {Object.entries(dashboardData.manipulation.summary).map(([label,value]) => (
            <div key={label}><span>{label.replaceAll('_',' ')}</span><strong>{value.toLocaleString()}</strong></div>
          ))}
        </div>

        <div className="manipulation-grid">
          <section className="profile-table-wrap"><h3>Top batters</h3><table className="profile-table"><thead><tr><th>Batter</th><th>Balls</th><th>Runs</th><th>Strike rate</th><th>Average</th><th>Sixes</th></tr></thead><tbody>{dashboardData.manipulation.topBatters.map((row)=><tr key={row.batter}><td><strong>{row.batter}</strong></td><td>{row.balls}</td><td>{row.runs}</td><td>{row.strike_rate}</td><td>{row.average}</td><td>{row.sixes}</td></tr>)}</tbody></table></section>

          <section className="profile-table-wrap"><h3>Per-season summary</h3><table className="profile-table"><thead><tr><th>Season</th><th>Matches</th><th>Sixes</th><th>Avg 1st innings</th><th>1st innings matches</th></tr></thead><tbody>{dashboardData.manipulation.seasons.map((row)=><tr key={row.season}><td><strong>{row.season}</strong></td><td>{row.matches}</td><td>{row.sixes}</td><td>{row.average_first_innings_score}</td><td>{row.first_innings_matches}</td></tr>)}</tbody></table></section>

          <section className="profile-table-wrap"><h3>Death-over bowlers</h3><table className="profile-table"><thead><tr><th>Bowler</th><th>Balls</th><th>Runs conceded</th><th>Wickets</th><th>Economy</th></tr></thead><tbody>{dashboardData.manipulation.deathBowlers.map((row)=><tr key={row.bowler}><td><strong>{row.bowler}</strong></td><td>{row.death_balls}</td><td>{row.runs_conceded}</td><td>{row.wickets}</td><td>{row.economy}</td></tr>)}</tbody></table></section>
        </div>
      </section>
      ) : view === 'distributions' ? (
      <section className="distribution-page" aria-label="Distribution analysis">
        <div className="profile-heading"><div><p className="eyebrow">Section 5</p><h2>Distribution analysis</h2></div></div>

        <div className="profile-view-tabs">
          <button className={distributionView === 'numeric' ? 'active' : ''} type="button" onClick={() => setDistributionView('numeric')}>Numeric</button>
          <button className={distributionView === 'categorical' ? 'active' : ''} type="button" onClick={() => setDistributionView('categorical')}>Categorical</button>
          <button className={distributionView === 'target' ? 'active' : ''} type="button" onClick={() => setDistributionView('target')}>Target distributions</button>
          <button className={distributionView === 'gallery' ? 'active' : ''} type="button" onClick={() => setDistributionView('gallery')}>Plot gallery</button>
        </div>

        {distributionView === 'numeric' ? (
          <div className="profile-table-wrap">
            <table className="profile-table">
              <thead><tr><th>Source</th><th>Column</th><th>Mean</th><th>Median</th><th>Mode</th><th>SD</th><th>IQR</th><th>Min</th><th>Max</th><th>Skew</th><th>Kurtosis</th><th>Normal p</th><th>IQR outliers</th><th>Z&gt;3</th></tr></thead>
              <tbody>
                {Object.entries(dashboardData.distributions.numericMetrics).flatMap(([source, rows]) => rows.map((row) => (
                  <tr key={`${source}-${row.column}`}><td>{source}</td><td><strong>{row.column}</strong></td><td>{row.mean}</td><td>{row.median}</td><td>{row.mode}</td><td>{row.std}</td><td>{row.iqr}</td><td>{row.min}</td><td>{row.max}</td><td><span className={row.skew_label !== 'symmetric' ? 'missing-high' : 'range-ok'}>{row.skew_label}</span></td><td>{row.kurtosis}</td><td>{row.normaltest_p ?? '-'}</td><td>{row.iqr_outlier_count}</td><td>{row.z3_outlier_count}</td></tr>
                )))}
              </tbody>
            </table>
          </div>
        ) : distributionView === 'categorical' ? (
          <div className="categorical-distribution-grid">
            {Object.entries(dashboardData.distributions.categoricalSummaries).flatMap(([source, columns]) => columns.slice(0, 8).map((item) => (
              <section className="profile-table-wrap" key={`${source}-${item.column}`}>
                <h3>{source}: {item.column}</h3>
                <table className="profile-table"><thead><tr><th>Value</th><th>Count</th><th>%</th></tr></thead><tbody>{item.values.map((row)=><tr key={row.value}><td><strong>{row.value}</strong></td><td>{row.count}</td><td>{row.pct}%</td></tr>)}</tbody></table>
              </section>
            )))}
          </div>
        ) : distributionView === 'target' ? (
          <div className="target-distribution-grid">
            <section className="profile-table-wrap"><h3>First-innings totals</h3><div className="target-metrics"><div><span>Mean</span><strong>{dashboardData.distributions.firstInnings.summary.mean}</strong></div><div><span>Median</span><strong>{dashboardData.distributions.firstInnings.summary.median}</strong></div><div><span>Skew</span><strong>{dashboardData.distributions.firstInnings.summary.skew_label}</strong></div><div><span>Normal p</span><strong>{dashboardData.distributions.firstInnings.summary.normaltest_p}</strong></div><div><span>IQR outliers</span><strong>{dashboardData.distributions.firstInnings.summary.iqr_outlier_count}</strong></div></div></section>
            <section className="profile-table-wrap"><h3>Runs per ball</h3><table className="profile-table"><thead><tr><th>Runs</th><th>Count</th><th>%</th></tr></thead><tbody>{dashboardData.distributions.runsPerBall.distribution.map((row)=><tr key={row.batsman_runs}><td><strong>{row.batsman_runs}</strong></td><td>{row.count.toLocaleString()}</td><td>{row.pct}%</td></tr>)}</tbody></table></section>
          </div>
        ) : (
          <div className="plot-gallery">
            {dashboardData.distributions.plotManifest.plots.map((plot) => (
              <a key={plot.path} href={`/${plot.path}`} target="_blank" rel="noreferrer" className="plot-card">
                <img src={`/${plot.path}`} alt={`${plot.source} ${plot.column} ${plot.type}`} loading="lazy" />
                <span>{plot.source}: {plot.column}</span>
                <strong>{plot.type.replaceAll('_',' ')}</strong>
              </a>
            ))}
          </div>
        )}
      </section>
      ) : view === 'statistics' ? (
      <section className="statistics-page" aria-label="Statistics">
        <div className="profile-heading"><div><p className="eyebrow">Section 6</p><h2>Statistics & inference</h2></div></div>

        <div className="statistics-summary">
          <article><span>Main measure</span><strong>{dashboardData.statistics.main_summary.column}</strong></article>
          <article><span>Mean</span><strong>{dashboardData.statistics.main_summary.mean}</strong></article>
          <article><span>Median</span><strong>{dashboardData.statistics.main_summary.median}</strong></article>
          <article><span>95% CI</span><strong>{dashboardData.statistics.main_summary.ci95_low} - {dashboardData.statistics.main_summary.ci95_high}</strong></article>
          <article><span>Bootstrap median CI</span><strong>{dashboardData.statistics.bootstrap_median_ci.ci95_low} - {dashboardData.statistics.bootstrap_median_ci.ci95_high}</strong></article>
          <article><span>Most consistent season</span><strong>{dashboardData.statistics.most_consistent_season.season_year} (CV {dashboardData.statistics.most_consistent_season.coefficient_of_variation})</strong></article>
        </div>

        <div className="statistics-grid">
          <section className="profile-table-wrap"><h3>Descriptive measure</h3><table className="profile-table"><thead><tr><th>Measure</th><th>Value</th></tr></thead><tbody>{[
            ['Count',dashboardData.statistics.main_summary.count],['Mode',dashboardData.statistics.main_summary.mode],['SD',dashboardData.statistics.main_summary.std],['IQR',dashboardData.statistics.main_summary.iqr],['Min',dashboardData.statistics.main_summary.min],['Max',dashboardData.statistics.main_summary.max],['P5',dashboardData.statistics.main_summary.p5],['P25',dashboardData.statistics.main_summary.p25],['P50',dashboardData.statistics.main_summary.p50],['P75',dashboardData.statistics.main_summary.p75],['P95',dashboardData.statistics.main_summary.p95],['Range',dashboardData.statistics.main_summary.range],['Coefficient of variation',dashboardData.statistics.main_summary.coefficient_of_variation]
          ].map(([label,value])=><tr key={label}><td><strong>{label}</strong></td><td>{value}</td></tr>)}</tbody></table></section>

          <section className="profile-table-wrap"><h3>Season consistency</h3><table className="profile-table"><thead><tr><th>Season</th><th>n</th><th>Mean</th><th>Median</th><th>CV</th></tr></thead><tbody>{dashboardData.statistics.season_summary.map((row)=><tr key={row.season_year}><td><strong>{row.season_year}</strong></td><td>{row.count}</td><td>{row.mean}</td><td>{row.median}</td><td>{row.coefficient_of_variation}</td></tr>)}</tbody></table></section>

          <section className="profile-table-wrap"><h3>Toss winner proportion</h3><table className="profile-table"><tbody><tr><td><strong>Successes / trials</strong></td><td>{dashboardData.statistics.toss_proportion_test.successes} / {dashboardData.statistics.toss_proportion_test.trials}</td></tr><tr><td><strong>Observed proportion</strong></td><td>{dashboardData.statistics.toss_proportion_test.observed_proportion}</td></tr><tr><td><strong>Binomial p</strong></td><td>{dashboardData.statistics.toss_proportion_test.binomial_p}</td></tr><tr><td><strong>Z p</strong></td><td>{dashboardData.statistics.toss_proportion_test.z_p}</td></tr><tr><td><strong>Effect difference</strong></td><td>{dashboardData.statistics.toss_proportion_test.effect_difference}</td></tr><tr><td><strong>Decision</strong></td><td><span className="range-warning">Not significant at 0.05</span></td></tr></tbody></table></section>

          <section className="profile-table-wrap"><h3>Chi-square: toss decision vs result</h3><table className="profile-table"><tbody><tr><td><strong>Chi-square</strong></td><td>{dashboardData.statistics.chi_square_toss_result.chi2}</td></tr><tr><td><strong>p</strong></td><td>{dashboardData.statistics.chi_square_toss_result.p}</td></tr><tr><td><strong>Cramer's V</strong></td><td>{dashboardData.statistics.chi_square_toss_result.cramers_v}</td></tr><tr><td><strong>Decision</strong></td><td><span className="range-warning">Not significant at 0.05</span></td></tr></tbody></table></section>

          <section className="profile-table-wrap"><h3>Same-unit group test</h3>{dashboardData.statistics.group_comparison.map((row)=><table className="profile-table" key={row.comparison}><tbody><tr><td><strong>Comparison</strong></td><td>{row.comparison}</td></tr><tr><td><strong>Means</strong></td><td>{row.mean_chasing} vs {row.mean_defending}</td></tr><tr><td><strong>Welch p</strong></td><td>{row.welch_p}</td></tr><tr><td><strong>Mann-Whitney p</strong></td><td>{row.mannwhitney_p}</td></tr><tr><td><strong>Cohen's d</strong></td><td>{row.cohens_d}</td></tr><tr><td><strong>Permutation p</strong></td><td>{row.permutation_p}</td></tr></tbody></table>)}</section>

          <section className="profile-table-wrap"><h3>Logistic regression</h3><table className="profile-table"><tbody><tr><td><strong>n</strong></td><td>{dashboardData.statistics.logistic_regression.n}</td></tr><tr><td><strong>Accuracy</strong></td><td>{dashboardData.statistics.logistic_regression.accuracy}</td></tr><tr><td><strong>AUC</strong></td><td>{dashboardData.statistics.logistic_regression.auc}</td></tr><tr><td><strong>Target</strong></td><td>{dashboardData.statistics.logistic_regression.target}</td></tr></tbody></table></section>
        </div>

        <div className="statistics-images"><img src="/statistics/plots/sampling_means.png" alt="Sampling means" /><img src="/statistics/plots/stratified_shares.png" alt="Stratified shares" /></div>
        <div className="margin-note"><strong>AI statistician question:</strong> {dashboardData.statistics.ai_statistician_check.question}</div>
        <div className="margin-note"><strong>Verified answer:</strong> {dashboardData.statistics.ai_statistician_check.answer}</div>
        <div className="margin-note"><strong>Heterogeneous margin units:</strong> {dashboardData.statistics.margin_unit_limitation.result_margin} {dashboardData.statistics.margin_unit_limitation.decision}</div>
      </section>
      ) : view === 'correlations' ? (
      <section className="correlation-page" aria-label="Correlations">
        <div className="profile-heading"><div><p className="eyebrow">Section 7</p><h2>Relationships & correlation</h2></div></div>

        <div className="correlation-grid">
          <section className="profile-table-wrap"><h3>Top Pearson pairs</h3><table className="profile-table"><thead><tr><th>Pair</th><th>r</th><th>Strength</th><th>p</th></tr></thead><tbody>{dashboardData.correlations.numeric.pearsonPairs.slice(0,10).map((row)=><tr key={`${row.left}-${row.right}`}><td><strong>{row.left} vs {row.right}</strong></td><td>{row.r}</td><td>{row.strength}</td><td>{row.p}</td></tr>)}</tbody></table></section>

          <section className="profile-table-wrap"><h3>Top Spearman pairs</h3><table className="profile-table"><thead><tr><th>Pair</th><th>rho</th><th>Strength</th><th>p</th></tr></thead><tbody>{dashboardData.correlations.numeric.spearmanPairs.slice(0,10).map((row)=><tr key={`${row.left}-${row.right}`}><td><strong>{row.left} vs {row.right}</strong></td><td>{row.r}</td><td>{row.strength}</td><td>{row.p}</td></tr>)}</tbody></table></section>

          <section className="profile-table-wrap"><h3>Toss decision vs result</h3><table className="profile-table"><tbody><tr><td><strong>Chi-square</strong></td><td>{dashboardData.correlations.categoryVsCategory.chi2}</td></tr><tr><td><strong>p</strong></td><td>{dashboardData.correlations.categoryVsCategory.p}</td></tr><tr><td><strong>Cramer's V</strong></td><td>{dashboardData.correlations.categoryVsCategory.cramers_v}</td></tr></tbody></table></section>

          <section className="profile-table-wrap"><h3>Row %: toss decision vs result</h3><table className="profile-table"><thead><tr><th>Toss decision</th>{Object.keys(dashboardData.correlations.categoryVsCategory.rowPercent.field || {}).map((result)=><th key={result}>{result}</th>)}</tr></thead><tbody>{Object.entries(dashboardData.correlations.categoryVsCategory.rowPercent).map(([decision, values])=><tr key={decision}><td><strong>{decision}</strong></td>{Object.entries(values).map(([result,value])=><td key={result}>{(value*100).toFixed(1)}%</td>)}</tr>)}</tbody></table></section>

          <section className="profile-table-wrap"><h3>Numeric vs category means</h3>{dashboardData.correlations.numericVsCategory.map((item)=><div key={item.category}><h4>{item.numeric} by {item.category}</h4><table className="profile-table"><thead><tr><th>Group</th><th>n</th><th>Mean</th><th>Median</th><th>SD</th></tr></thead><tbody>{item.groups.map((row)=><tr key={row[item.category]}><td><strong>{row[item.category]}</strong></td><td>{row.count}</td><td>{Number(row.mean).toFixed(2)}</td><td>{Number(row.median).toFixed(2)}</td><td>{row.std ? Number(row.std).toFixed(2) : '-'}</td></tr>)}</tbody></table></div>)}</section>

          <section className="profile-table-wrap"><h3>Batter strike rate vs average</h3><table className="profile-table"><tbody><tr><td><strong>Qualified batters</strong></td><td>{dashboardData.correlations.batterStrikeRateAverage.qualified_batters}</td></tr><tr><td><strong>Pearson r</strong></td><td>{dashboardData.correlations.batterStrikeRateAverage.pearson_r}</td></tr><tr><td><strong>Pearson p</strong></td><td>{dashboardData.correlations.batterStrikeRateAverage.pearson_p}</td></tr><tr><td><strong>Spearman rho</strong></td><td>{dashboardData.correlations.batterStrikeRateAverage.spearman_r}</td></tr></tbody></table></section>

          <section className="profile-table-wrap"><h3>Venue score vs batting-first win %</h3><table className="profile-table"><tbody><tr><td><strong>Eligible venues</strong></td><td>{dashboardData.correlations.venueRelationships.eligible_venues}</td></tr><tr><td><strong>Pearson r</strong></td><td>{dashboardData.correlations.venueRelationships.pearson_r}</td></tr><tr><td><strong>Spearman rho</strong></td><td>{dashboardData.correlations.venueRelationships.spearman_r}</td></tr></tbody></table></section>

          <section className="profile-table-wrap"><h3>Multicollinearity flags</h3><table className="profile-table"><thead><tr><th>Pair</th><th>|r|</th><th>Status</th></tr></thead><tbody>{dashboardData.correlations.multicollinearity.length ? dashboardData.correlations.multicollinearity.map((row)=><tr key={`${row.left}-${row.right}`}><td><strong>{row.left} vs {row.right}</strong></td><td>{row.abs_r}</td><td>{row.note}</td></tr>) : <tr><td colSpan="3">No Pearson pair exceeds |r| &gt; 0.8</td></tr>}</tbody></table></section>
        </div>

        <div className="correlation-cautions"><h3>Correlation cautions</h3>{dashboardData.correlations.correlationCautions.map((item)=><p key={item.pair}><strong>{item.pair}:</strong> {item.line}</p>)}</div>
        <div className="plot-gallery correlation-plot-gallery">
          {dashboardData.correlations.plots.map((plot)=><a key={plot.path} className="plot-card" href={`/${plot.path}`} target="_blank" rel="noreferrer"><img src={`/${plot.path}`} alt={plot.name} loading="lazy" /><span>Correlation</span><strong>{plot.name.replaceAll('_',' ')}</strong></a>)}
        </div>
      </section>
      ) : view === 'visualisation' ? (
      <section className="visualisation-page" aria-label="Visualisation">
        <div className="profile-heading"><div><p className="eyebrow">Section 8</p><h2>Insight charts</h2></div></div>
        <div className="visualisation-grid">
          <section className="profile-table-wrap"><h3>Average first-innings score rose to 189.59 in 2024</h3><div className="mini-chart"><ResponsiveContainer width="100%" height={260}><LineChart data={dashboardData.charts.firstInningsBySeason}><CartesianGrid stroke="rgba(255,255,255,.07)"/><XAxis dataKey="season" tick={{fill:'#9aa6a3',fontSize:10}}/><YAxis tick={{fill:'#9aa6a3',fontSize:10}}/><Tooltip/><Line type="monotone" dataKey="average_first_innings_score" stroke="#dff55a" strokeWidth={3} dot /></LineChart></ResponsiveContainer></div></section>

          <section className="profile-table-wrap"><h3>2019 was strongest for toss winner wins: 61%</h3><div className="mini-chart"><ResponsiveContainer width="100%" height={260}><BarChart data={[...dashboardData.charts.tossWinnerBySeason].sort((a,b)=>b.win_pct-a.win_pct)}><CartesianGrid stroke="rgba(255,255,255,.07)"/><XAxis dataKey="season" tick={{fill:'#9aa6a3',fontSize:10}}/><YAxis domain={[0,100]} tickFormatter={(v)=>`${v}%`} tick={{fill:'#9aa6a3',fontSize:10}}/><Tooltip/><Bar dataKey="win_pct" fill="#38c7bd" /></BarChart></ResponsiveContainer></div></section>

          <section className="profile-table-wrap"><h3>Team wins vary widely by season</h3><div className="heatmap-grid">{dashboardData.charts.teamSeasonColumns.map((season)=><div className="heatmap-column" key={season}><strong>{season}</strong></div>)}</div><div className="heatmap-rows">{dashboardData.charts.teamSeasonWins.slice(0,12).map((row)=><div className="heatmap-row" key={row.team}><span>{row.team}</span><div className="heatmap-cells">{dashboardData.charts.teamSeasonColumns.map((season)=><i key={season} title={`${row.team} ${season}: ${row[season]}`} style={{background:`rgba(56,199,189,${Math.min(.15 + row[season]/20,.95)})`}}>{row[season]}</i>)}</div></div>)}</div></section>

          <section className="profile-table-wrap"><h3>Top 10 run scorers</h3><div className="mini-chart"><ResponsiveContainer width="100%" height={260}><BarChart data={dashboardData.charts.topRunScorers} layout="vertical"><CartesianGrid stroke="rgba(255,255,255,.07)" horizontal={false}/><XAxis type="number" tick={{fill:'#9aa6a3',fontSize:10}}/><YAxis type="category" dataKey="batter" width={115} tick={{fill:'#edf1ef',fontSize:10}}/><Tooltip/><Bar dataKey="runs" fill="#f2a65a" /></BarChart></ResponsiveContainer></div></section>

          <section className="profile-table-wrap"><h3>Top 10 wicket takers</h3><div className="mini-chart"><ResponsiveContainer width="100%" height={260}><BarChart data={dashboardData.charts.topWicketTakers} layout="vertical"><CartesianGrid stroke="rgba(255,255,255,.07)" horizontal={false}/><XAxis type="number" tick={{fill:'#9aa6a3',fontSize:10}}/><YAxis type="category" dataKey="bowler" width={115} tick={{fill:'#edf1ef',fontSize:10}}/><Tooltip/><Bar dataKey="wickets" fill="#ef6f6c" /></BarChart></ResponsiveContainer></div></section>

          <section className="profile-table-wrap"><h3>Small multiples: top team wins by season</h3><div className="small-multiples">{dashboardData.charts.smallMultiples.map((item)=><div className="small-multiple" key={item.team}><strong>{item.team}</strong><ResponsiveContainer width="100%" height={120}><BarChart data={item.values}><XAxis dataKey="season" hide/><YAxis hide/><Bar dataKey="wins" fill="#38c7bd" /></BarChart></ResponsiveContainer></div>)}</div></section>
        </div>
      </section>
      ) : view === 'extra' ? (
      <section className="extra-page" aria-label="Extra player, team and venue tools">
        <div className="profile-heading"><div><p className="eyebrow">Extra tools</p><h2>Team, player & toss calculator</h2></div></div>

        <div className="extra-grid">
          <section className="profile-table-wrap"><h3>Player career card</h3><label className="extra-search"><span>Search player</span><input value={playerSearch} onChange={(event)=>setPlayerSearch(event.target.value)} placeholder="e.g. V Kohli" /></label>{(() => {const found=dashboardData.extraPages.players.find(player=>player.player.toLowerCase().includes(playerSearch.toLowerCase())) || {player:'No player found',batter:{},bowler:{}}; return <div className="player-card"><strong>{found.player}</strong><div><span>Batting</span><p>{found.batter.matches || 0} matches · {found.batter.runs || 0} runs · SR {found.batter.strike_rate || 0} · Avg {found.batter.average || '-'}</p></div><div><span>Bowling</span><p>{found.bowler.wickets || 0} wickets · economy {found.bowler.economy || '-'}</p></div></div>})()}</section>

          <section className="profile-table-wrap"><h3>Team dashboard</h3><table className="profile-table"><thead><tr><th>Team</th><th>Matches</th><th>Wins</th><th>Win %</th></tr></thead><tbody>{dashboardData.extraPages.teams.map((row)=><tr key={row.team}><td><strong>{row.team}</strong></td><td>{row.matches}</td><td>{row.wins}</td><td>{row.win_pct}%</td></tr>)}</tbody></table></section>

          <section className="profile-table-wrap"><h3>Toss calculator</h3><label className="extra-search"><span>Venue</span><select value={tossVenue} onChange={(event)=>setTossVenue(event.target.value)}><option value="">Select venue</option>{dashboardData.extraPages.venues.map((venue)=><option key={venue.venue} value={venue.venue}>{venue.venue}</option>)}</select></label>{(() => {const venue=dashboardData.extraPages.venues.find(row=>row.venue===tossVenue); return venue ? <div className="toss-calculator"><strong>{venue.toss_winner_win_pct}%</strong><span>Toss winner won {venue.toss_winner_wins} of {venue.matches_with_result} matches</span></div> : null})()}</section>

          <section className="profile-table-wrap"><h3>Season slider</h3><label className="season-slider"><span>{season === 'ALL' ? 'All seasons' : season}</span><input type="range" min="0" max={dashboardData.seasons.length} value={season === 'ALL' ? 0 : dashboardData.seasons.indexOf(season)+1} onChange={(event)=>setSeason(event.target.value === '0' ? 'ALL' : dashboardData.seasons[Number(event.target.value)-1])}/></label></section>

          <section className="profile-table-wrap"><h3>Data table</h3><p className="one-row">One row in matches represents one match; one row in deliveries represents one delivery.</p><a className="download-button" href="/cleaned/matches_cleaned.csv" download>Download cleaned matches</a><a className="download-button" href="/cleaned/deliveries_cleaned.csv" download>Download cleaned deliveries</a></section>
        </div>
      </section>
      ) : (
      <section className="insights-page" aria-label="Insights and conclusion">
        <div className="profile-heading"><div><p className="eyebrow">Section 9</p><h2>Insights & conclusion</h2></div></div>

        <div className="insight-list">
          <article><span>1 · Most important</span><h3>Batting first produced 8.46 fewer first-innings runs for bat-first choices</h3><p><strong>Show:</strong> field-first mean was 168.57 vs bat-first 160.11 (Welch p≈1.17×10⁻⁵, d=-0.266). <strong>So what:</strong> in this data, toss choice is associated with different scoring context, but it is not proof of cause.</p></article>
          <article><span>2 · Toss decision</span><h3>Toss-winner win proportion was 50.83%</h3><p><strong>Show:</strong> 554 of 1,090 matches; binomial p=0.303. <strong>So what:</strong> do not claim a toss winner advantage without stronger evidence.</p></article>
          <article><span>3 · Toss vs result</span><h3>Toss decision and match result were not strongly associated</h3><p><strong>Show:</strong> chi-square p=0.8356, Cramer's V=0.028. <strong>So what:</strong> the relationship is negligible.</p></article>
          <article><span>4 · Team</span><h3>Mumbai Indians led with 144 wins</h3><p><strong>Show:</strong> followed by Chennai Super Kings 138 and Kolkata Knight Riders 131. <strong>So what:</strong> team strength and era membership should be considered, not just wins.</p></article>
          <article><span>5 · Player</span><h3>V Kohli led runs; YS Chahal led wickets</h3><p><strong>Show:</strong> 8,014 runs and 213 wickets. <strong>So what:</strong> use per-match and strike/economy metrics before declaring one player consistently best.</p></article>
        </div>

        <div className="insight-conclusion"><h3>Plain-English conclusion</h3><p>Toss, venue and batting first explain only part of IPL match outcomes. The toss-winner proportion was 50.83%, and toss decision had almost no association with match result. Bat-first and field-first matches differed in first-innings totals, but the effect was small. Venue and team context remain important. V Kohli was the leading run scorer and YS Chahal the leading wicket taker.</p><h3>Recommendations</h3><ol><li>Make toss decisions based on venue/conditions and team strengths, not toss win percentage alone.</li><li>Invest in consistent batting and death-bowling performance; use player strike rate/average/economy with venue context.</li></ol><a className="download-button" href="/cleaned/matches_cleaned.csv" download>Download cleaned matches CSV</a><a className="download-button" href="/cleaned/deliveries_cleaned.csv" download>Download cleaned deliveries CSV</a></div>
      </section>
      )}
    </main>
  )
}
