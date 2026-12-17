import { answers, baseline, describe, difference, percent, points, readState, reason, records, scoreText, summary, toCsv, wave } from './model.mjs'

const $ = id => document.getElementById(id)
const el = (tag, text, css) => {
  const n = document.createElement(tag)
  n.textContent = text
  if (css) n.className = css
  return n
}
const load = async path => {
  const r = await fetch(new URL(path, import.meta.url))
  if (!r.ok) throw Error('Survey unavailable')
  return r.json()
}
const fmt = n => n.toLocaleString('en-CA')
let data, config, state, matches, limit
let view = 'questions'
const name = id => describe(data, id)
const href = () => location.origin + location.pathname + '#' + new URLSearchParams(state)

function badge(side) {
  const marker = el('span', side.toUpperCase(), 'badge')
  marker.setAttribute('aria-hidden', 'true')
  return marker
}

function score(id, side) {
  const { latest, change } = summary(data, id, state.q)
  const card = el('div', '', 'card ' + side)
  const label = el('strong', name(id))
  label.prepend(badge(side))
  card.append(label, el('span', scoreText(latest), Array.isArray(latest) ? 'number' : 'absent'))
  if (Array.isArray(latest)) {
    const delta = change === null ? 'No 2022–23 comparison' : (change === 0 ? 'Unchanged' : points(change)) + ' since 2022–23'
    card.append(el('small', delta))
  }
  return card
}

function historyRow(i) {
  const year = el('div', '', 'year')
  const q = data.questions[state.q]
  const number = q.new && i < 3 ? '' : q.numbers[i]
  const label = el('strong', wave(data.years[i]))
  if (number) label.append(el('small', 'Q' + number))
  year.append(label)
  for (const side of ['a', 'b']) {
    const id = state[side]
    const cell = data.series[id][state.q][i]
    const row = el('div', '', 'row ' + side)
    row.append(badge(side), el('span', name(id) + ' ', 'reader'))
    if (Array.isArray(cell)) {
      const track = el('span', '', 'track')
      const ink = el('span', '', 'ink')
      ink.style.width = cell[0] + '%'
      track.append(ink)
      row.append(track, el('strong', scoreText(cell)), el('span', fmt(cell[1]) + ' answers', 'count'))
    } else {
      row.append(el('span', reason(cell), 'missing'))
    }
    year.append(row)
  }
  return year
}

function render() {
  const { a, b, q } = state
  $('a').value = a
  $('b').value = b
  $('status').textContent = ''
  $('manual').hidden = true
  const item = data.questions[q]
  $('category').textContent = '2024  /  ' + q + '  ·  ' + item.topic
  $('question').textContent = item.text
  $('measure').textContent = answers(item)
  $('scores').replaceChildren(score(a, 'a'), score(b, 'b'))
  const gap = difference(percent(data.series[a][q].at(-1)), percent(data.series[b][q].at(-1)))
  const subject = id => id === baseline ? 'the public service overall' : name(id)
  $('gap').textContent = gap === null ? 'No 2024 comparison is available for this pair.'
    : gap === 0 ? 'Both groups recorded the same percentage in 2024.'
      : 'The 2024 result for ' + subject(a) + ' was ' + points(Math.abs(gap)).replace('+', '') +
        (gap > 0 ? ' above ' : ' below ') + subject(b) + '.'
  $('chart').replaceChildren(...data.years.map((_, i) => historyRow(i)).reverse())
  $('hint').textContent = 'Each bar runs from 0 to 100%. Counts are rounded. ' +
    (item.new ? 'Treasury Board marks this question as new in 2024.' : 'Question numbers can change between surveys.')
  for (const n of $('topics').querySelectorAll('[data-id]')) n.setAttribute('aria-pressed', String(n.dataset.id === q))
  const code = config.expenses[name(a)]
  $('spending').hidden = !code
  if (code) {
    $('spending').href = 'https://coolcode.ca/expensereceipt/?org=' + encodeURIComponent(code)
    $('spending').textContent = 'Explore travel expenses for ' + name(a) + ' in Expense Receipt'
  }
  list()
}

function select(next, focus = false) {
  state = next
  history.replaceState(null, '', href())
  render()
  if (focus) {
    $('result').focus({preventScroll: true})
    $('result').scrollIntoView({block: 'start'})
  }
}

function changeOrg(side, id) {
  const other = side === 'a' ? 'b' : 'a'
  const next = {...state, [side]: id}
  if (id === state[other]) next[other] = state[side]
  return next
}

function list(append = false) {
  const byQ = view === 'questions'
  const { a, q } = state
  $('scope').textContent = byQ ? 'Positive answers at ' + name(a) + '. Choose a question to compare it above.'
    : 'Positive answers to ' + q + '. ' + data.questions[q].text + ' Select an organization to compare it above.'
  $('questions').setAttribute('aria-pressed', String(byQ))
  $('groups').setAttribute('aria-pressed', String(!byQ))
  $('filter').placeholder = byQ ? 'Try training, Phoenix or Q34' : 'Try Statistics Canada'
  $('sort').options[0].textContent = byQ ? 'Survey order' : 'Name'
  $('subject').textContent = byQ ? 'Question' : 'Organization'
  matches = records(data, state, view, $('filter').value, $('sort').value)
  limit = (append ? limit : 0) + config.pageSize
  const visible = matches.slice(0, limit)
  $('summary').textContent = matches.length ? 'Showing ' + visible.length + ' of ' + matches.length + ' matches'
    : 'No matches. Try a shorter search or clear the field.'
  $('rows').replaceChildren(...visible.map(r => {
    const tr = el('tr', '')
    const th = el('th', '')
    th.scope = 'row'
    const button = el('button', r.title)
    if (byQ) button.prepend(el('span', r.id + '  ', 'id'))
    if (r.id === (byQ ? q : a)) button.setAttribute('aria-current', 'true')
    button.onclick = () => select(byQ ? {...state, q: r.id} : changeOrg('a', r.id), true)
    th.append(button)
    tr.append(th)
    for (const cell of [r.previous, r.latest]) {
      const td = el('td', Array.isArray(cell) ? scoreText(cell) : '—')
      if (!Array.isArray(cell)) td.append(el('span', reason(cell), 'reader'))
      tr.append(td)
    }
    tr.append(el('td', points(r.change)))
    return tr
  }))
  $('more').hidden = matches.length <= limit
  $('export').disabled = !matches.length
  if (append && $('more').hidden) $('export').focus()
}

function browse(mode) {
  view = mode
  $('filter').value = ''
  $('sort').value = 'normal'
  list()
  $('filter').focus({preventScroll: true})
  $('explore').scrollIntoView()
}

async function start() {
  config = await load('config.json')
  data = await load(config.snapshot)
  state = readState(data, config, location.hash)
  const ordered = Object.keys(data.departments).filter(id => id !== baseline).sort((a,b) => name(a).localeCompare(name(b)))
  for (const side of ['a', 'b']) {
    for (const id of [baseline, ...ordered]) $(side).add(new Option(name(id), id))
    $(side).onchange = () => select(changeOrg(side, $(side).value))
  }
  $('swap').onclick = () => select({...state, a:state.b, b:state.a})
  for (const [id, text] of Object.entries(config.topics)) {
    const button = el('button', text)
    button.dataset.id = id
    button.onclick = () => select({...state, q:id})
    $('topics').insertBefore(button, $('all'))
  }
  $('all').textContent = 'All ' + Object.keys(data.questions).length + ' questions ↓'
  $('all').onclick = $('questions').onclick = () => browse('questions')
  $('groups').onclick = () => browse('groups')
  $('filter').oninput = $('sort').onchange = () => list()
  $('more').onclick = () => list(true)
  $('methodLink').onclick = event => {
    event.preventDefault()
    $('method').open = true
    $('method').querySelector('summary').focus()
  }
  $('reset').onclick = () => {
    $('filter').value = ''
    $('sort').value = 'normal'
    view = 'questions'
    select(readState(data, config, ''))
    $('a').focus()
  }
  $('share').onclick = async () => {
    try {
      await navigator.clipboard.writeText(href())
      $('status').textContent = 'Link copied'
    } catch {
      $('manual').hidden = false
      $('manual').value = href()
      $('manual').select()
      $('status').textContent = 'Copy this link'
    }
  }
  $('export').onclick = () => {
    const file = new Blob(['\uFEFF', toCsv(data, matches, state.b)], {type:'text/csv;charset=utf-8'})
    const link = el('a','')
    link.href = URL.createObjectURL(file)
    link.download = 'pses-2024-' + view + '.csv'
    link.click()
    setTimeout(() => URL.revokeObjectURL(link.href), 10000)
  }
  window.addEventListener('hashchange', () => {
    if (location.hash.includes('=')) {
      state = readState(data, config, location.hash)
      render()
    }
  })
  render()
  $('loading').hidden = true
  $('app').hidden = false
}
start().catch(() => {
  $('loading').textContent = 'The survey could not load. Reload this page or use the official dataset linked below.'
  $('method').open = true
})
