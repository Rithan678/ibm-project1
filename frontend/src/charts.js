export const escapeHtml = (value = '') => String(value).replace(/[&<>"']/g, (character) => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
})[character])

const compact = (value) => typeof value === 'number' ? value.toLocaleString(undefined, { maximumFractionDigits: 2 }) : value ?? '—'

export function barChart(title, rows, labelKey, valueKey, color = 'teal', suffix = '') {
  if (!rows?.length) return `<section class="panel chart-panel"><h3>${escapeHtml(title)}</h3><p class="muted">No data available for this selection.</p></section>`
  const maximum = Math.max(...rows.map((row) => Number(row[valueKey]) || 0), 1)
  return `<section class="panel chart-panel"><div class="panel-title"><div><p class="eyebrow">DATA VIEW</p><h3>${escapeHtml(title)}</h3></div><span class="chart-count">${rows.length} rows</span></div><div class="bar-list">${rows.map((row) => {
    const value = Number(row[valueKey]) || 0
    const width = Math.max(value > 0 ? 1 : 0, value / maximum * 100)
    return `<div class="bar-row" title="${escapeHtml(row[labelKey])}: ${escapeHtml(compact(value))}${escapeHtml(suffix)}"><span class="bar-label">${escapeHtml(row[labelKey])}</span><span class="bar-track"><i class="bar-fill ${escapeHtml(color)}" style="width:${width.toFixed(2)}%"></i></span><strong class="bar-value">${escapeHtml(compact(value))}${escapeHtml(suffix)}</strong></div>`
  }).join('')}</div></section>`
}

export function lineChart(title, rows, xKey, yKey, color = '#dff55a') {
  if (!rows?.length) return `<section class="panel chart-panel"><h3>${escapeHtml(title)}</h3><p class="muted">No data available.</p></section>`
  const width = 760, height = 250, left = 48, right = 18, top = 20, bottom = 48
  const values = rows.map((row) => Number(row[yKey]) || 0)
  const min = Math.min(...values), max = Math.max(...values)
  const span = max - min || 1
  const x = (index) => left + index * (width - left - right) / Math.max(rows.length - 1, 1)
  const y = (value) => top + (max - value) * (height - top - bottom) / span
  const points = values.map((value, index) => `${x(index)},${y(value)}`).join(' ')
  const step = Math.max(1, Math.ceil(rows.length / 8))
  const labels = rows.map((row, index) => index % step === 0 || index === rows.length - 1 ? `<text x="${x(index)}" y="${height - 12}" text-anchor="middle">${escapeHtml(row[xKey])}</text>` : '').join('')
  const guides = [0, 1, 2, 3].map((index) => {
    const value = max - index * span / 3
    const gy = y(value)
    return `<line x1="${left}" y1="${gy}" x2="${width - right}" y2="${gy}" class="chart-gridline"/><text x="${left - 9}" y="${gy + 4}" text-anchor="end">${escapeHtml(value.toFixed(0))}</text>`
  }).join('')
  return `<section class="panel chart-panel"><div class="panel-title"><div><p class="eyebrow">TREND</p><h3>${escapeHtml(title)}</h3></div></div><div class="svg-chart-wrap"><svg class="line-chart" viewBox="0 0 ${width} ${height}" role="img" aria-label="${escapeHtml(title)}">${guides}<polyline points="${points}" fill="none" stroke="${color}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>${values.map((value, index) => `<circle cx="${x(index)}" cy="${y(value)}" r="3.5" fill="${color}"><title>${escapeHtml(rows[index][xKey])}: ${escapeHtml(compact(value))}</title></circle>`).join('')}${labels}</svg></div></section>`
}

export function dataTable(rows, columns, options = {}) {
  if (!rows?.length) return `<p class="muted">No rows to show.</p>`
  const chosen = columns?.length ? columns : Object.keys(rows[0])
  const body = rows.map((row) => `<tr>${chosen.map((column) => `<td>${options.strongFirst && column === chosen[0] ? `<strong>${escapeHtml(compact(row[column]))}</strong>` : escapeHtml(compact(row[column]))}</td>`).join('')}</tr>`).join('')
  return `<div class="table-wrap"><table><thead><tr>${chosen.map((column) => `<th>${escapeHtml(options.labels?.[column] || column.replaceAll('_', ' '))}</th>`).join('')}</tr></thead><tbody>${body}</tbody></table></div>`
}

export function metricCards(items) {
  return `<div class="metric-grid">${items.map(([label, value, note = '']) => `<article class="metric-card"><span>${escapeHtml(label)}</span><strong>${escapeHtml(compact(value))}</strong>${note ? `<small>${escapeHtml(note)}</small>` : ''}</article>`).join('')}</div>`
}

export function plotGallery(plots, altPrefix = 'Analysis plot') {
  if (!plots?.length) return ''
  return `<div class="plot-gallery">${plots.map((plot) => {
    const path = typeof plot === 'string' ? plot : plot.path
    const label = typeof plot === 'string' ? path.split('/').pop().replace(/\.[^.]+$/, '').replaceAll('_', ' ') : plot.name || path.split('/').pop().replace(/\.[^.]+$/, '').replaceAll('_', ' ')
    return `<a class="plot-card" href="/${escapeHtml(path)}" target="_blank" rel="noreferrer"><img src="/${escapeHtml(path)}" alt="${escapeHtml(altPrefix)}: ${escapeHtml(label)}" loading="lazy"><span>${escapeHtml(altPrefix)}</span><strong>${escapeHtml(label)}</strong></a>`
  }).join('')}</div>`
}
