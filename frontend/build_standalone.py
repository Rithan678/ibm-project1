"""Build standalone.html so the dashboard also works when opened as a file."""

from pathlib import Path
import json


ROOT = Path(__file__).parent
src = ROOT / "src"
data = json.loads((ROOT / "public/dashboardData.json").read_text())

charts = (src / "charts.js").read_text()
charts = charts.replace("export const ", "const ").replace("export function ", "function ")

main = (src / "main.js").read_text()
main = main.replace("import { barChart, dataTable, escapeHtml, lineChart, metricCards, plotGallery } from './charts.js'\n", "")
main = main.replace("href=\"/${escapeHtml(report.html)}\"", "href=\"public/${escapeHtml(report.html)}\"")
main = main.replace('href="/cleaned/matches_cleaned.csv"', 'href="public/cleaned/matches_cleaned.csv"')
main = main.replace('href="/cleaned/deliveries_cleaned.csv"', 'href="public/cleaned/deliveries_cleaned.csv"')
main = main[:main.index("try {\n  const response = await fetch('/dashboardData.json')")] + """data = JSON.parse(document.querySelector('#dashboard-data').textContent)
state.venue = data.extraPages.venues[0]?.venue || ''
renderPage()
"""

charts = charts.replace('href="/${escapeHtml(path)}"', 'href="public/${escapeHtml(path)}"')
charts = charts.replace('src="/${escapeHtml(path)}"', 'src="public/${escapeHtml(path)}"')

html = f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="theme-color" content="#0d1312">
  <meta name="description" content="Explore IPL match, toss, team, player, and scoring analysis from 2008 to 2024.">
  <title>IPL Match Intelligence · Cricket Performance Console</title>
  <style>
{(src / 'styles.css').read_text()}
  </style>
</head>
<body>
  <div class="app-shell">
    <header class="topbar">
      <a class="brand" href="#overview" aria-label="IPL Match Intelligence home"><span class="brand-mark" aria-hidden="true">IPL</span><span><strong>Match intelligence</strong><small>Performance console</small></span></a>
      <div class="topbar-meta"><span class="live-dot"></span> 2008—2024 DATASET</div>
    </header>
    <main id="app" tabindex="-1" aria-live="polite"><section class="loading-state"><span class="loader" aria-hidden="true"></span><p>Loading match data…</p></section></main>
    <footer class="site-footer"><span>IPL MATCH INTELLIGENCE</span><span>Patterns describe this dataset; they do not establish cause.</span></footer>
  </div>
  <script id="dashboard-data" type="application/json">{json.dumps(data, separators=(',', ':')).replace('</', '<\\/')}</script>
  <script>
{charts}
{main}
  </script>
</body>
</html>
'''

(ROOT / "index.html").write_text(html)
print(f"Wrote {ROOT / 'index.html'} ({len(html):,} characters)")
