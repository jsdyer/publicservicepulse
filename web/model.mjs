// Scores are already calculated by Treasury Board. Missing cells never participate in arithmetic.
export const baseline = '00-0'
export const wave = y => y === '2022' ? '2022–23' : y
export const percent = cell => Array.isArray(cell) ? cell[0] : null
export const difference = (a, b) => a === null || b === null ? null : a - b
export const points = n => n === null ? '—' : (n > 0 ? '+' : '') + n + (Math.abs(n) === 1 ? ' point' : ' points')
export const reason = cell => ({ X: 'Suppressed', blank: 'Unreported', unscored: 'No published score' })[cell] || 'No matching result'
export const scoreText = cell => percent(cell) === null ? reason(cell) : percent(cell) + '%'
export const answers = q => q.measure.map(s => '“' + s + '”').join(' or ')
export const describe = (data, id) => id === baseline ? 'Public service overall' : data.departments[id]

export function readState(data, config, hash) {
  const args = new URLSearchParams(hash.replace(/^#/, ''))
  const pick = (k, options, fallback) => Object.hasOwn(options, args.get(k)) ? args.get(k) : fallback
  const q = pick('q', data.questions, config.question)
  const a = pick('a', data.departments, config.department)
  let b = pick('b', data.departments, config.comparison)
  if (a === b) b = a === baseline ? config.department : baseline
  if (a === b) b = Object.keys(data.departments).find(d => d !== a)
  return { q, a, b }
}

export function summary(data, dept, q) {
  const values = data.series[dept][q]
  const latest = values.at(-1)
  const previous = values.at(-2)
  const change = difference(percent(latest), percent(previous))
  return { latest, previous, change }
}

export function records(data, { q, a, b }, view, term, sort) {
  const byQuestion = view === 'questions'
  const needle = term.trim().toLocaleLowerCase('en-CA')
  const rows = []
  for (const id of Object.keys(byQuestion ? data.questions : data.departments)) {
    const title = byQuestion ? data.questions[id].text : describe(data, id)
    const topic = byQuestion ? data.questions[id].topic : ''
    if (!(id + ' ' + title + ' ' + topic).toLocaleLowerCase('en-CA').includes(needle)) continue
    const dept = byQuestion ? a : id
    const question = byQuestion ? id : q
    const { latest, previous, change } = summary(data, dept, question)
    const comparison = data.series[b][question].at(-1)
    const gap = difference(percent(latest), percent(comparison))
    rows.push({ id, title, dept, question, latest, previous, change, comparison, gap })
  }
  const metric = row => sort === 'distance' ? (row.gap === null ? null : Math.abs(row.gap))
    : sort === 'change' ? row.change : sort === 'fall' ? (row.change === null ? null : -row.change)
    : sort === 'score' ? percent(row.latest) : sort === 'gap' ? row.gap : 0
  return rows.sort((left, right) => (metric(right) ?? -Infinity) - (metric(left) ?? -Infinity)
    || (byQuestion ? left.id.localeCompare(right.id) : left.title.localeCompare(right.title, 'en-CA')))
}

export function surveyPulse(data, state) {
  const rows = records(data, state, 'questions', '', 'normal')
  const peak = rows.reduce((largest, r) => Math.max(largest, Math.abs(r.gap ?? 0)), 0)
  return { rows, bound: Math.max(5, Math.ceil(peak / 5) * 5) }
}

export function toCsv(data, rows, b) {
  const line = fields => fields.map(v => '"' + String(v ?? '').replace(/"/g, '""') + '"').join(',')
  const result = [line(['Year', 'Department ID', 'Department', 'Question ID (2024)', 'Question number in wave',
    '2024 text', 'Positive response', 'Positive (%)', 'Published answer count', 'Status',
    'Comparison', 'Comparison (%)', 'Comparison count', 'Comparison status', 'Difference (points)', 'Source'])]
  const status = c => Array.isArray(c) ? 'Published' : reason(c)
  for (const { dept, question } of rows) {
    const item = data.questions[question]
    data.years.forEach((y, i) => {
      const aCell = data.series[dept][question][i]
      const bCell = data.series[b][question][i]
      result.push(line([wave(y), dept, describe(data, dept), question, item.new && y !== '2024' ? '' : item.numbers[i],
        item.text, item.measure.join(' or '), percent(aCell), Array.isArray(aCell) ? aCell[1] : '', status(aCell),
        describe(data, b), percent(bCell), Array.isArray(bCell) ? bCell[1] : '', status(bCell),
        difference(percent(aCell), percent(bCell)), data.source]))
    })
  }
  return result.join('\r\n') + '\r\n'
}
