import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { answers, difference, points, percent, readState, reason, records, summary, toCsv } from '../web/model.mjs'

const read = path => JSON.parse(readFileSync(new URL('../web/' + path, import.meta.url)))
const config = read('config.json')
const data = read(config.snapshot)
const state = readState(data, config, '')

test('default comparison matches the two official series', () => {
  assert.deepEqual(state, { q:'Q07', a:'01-0', b:'00-0' })
  const cra = summary(data, state.a, state.q)
  const overall = summary(data, state.b, state.q)
  assert.deepEqual(cra, { latest:[70,30690], previous:[86,35725], change:-16 })
  assert.equal(overall.change, -9)
  assert.equal(points(difference(percent(cra.latest), percent(overall.latest))), '+1 point')
  assert.deepEqual(data.questions.Q07.numbers, ['6', '6', '6', '7'])
})

test('negative wording and questions without an earlier score retain the source interpretation', () => {
  assert.equal(answers(data.questions.Q58), '“No”')
  assert.equal(answers(data.questions.Q73b), '“Not at all”')
  assert.equal(answers(data.questions.Q74), '“Very low” or “Low”')
  assert.equal(summary(data, '01-0', 'Q73a').change, null)
  assert.equal(reason(data.series['01-0'].Q73a[0]), 'No published score')
})

test('a 0% score survives while an X, blank or missing wave cannot turn into zero', () => {
  assert.equal(percent(data.series['24-0'].Q72.at(-1)), 0)
  assert.deepEqual(data.series['25-0'].Q72, [null, 'blank', 'blank', 'X'])
  for (const cell of data.series['25-0'].Q72) {
    assert.equal(percent(cell), null)
    assert.equal(difference(percent(cell), 12), null)
  }
})

test('presets are optional and IDs with shared parent 95 stay distinct', () => {
  const other = readState(data, config, '#q=Q90&a=95-155&b=95-156')
  assert.deepEqual(other, { q:'Q90', a:'95-155', b:'95-156' })
  assert.notEqual(data.departments[other.a], data.departments[other.b])
  assert.equal(readState(data, config, '#q=__proto__&a=constructor').q, config.question)
  assert.equal(readState(data, config, '#a=00-0&b=00-0').b, config.department)
})

test('sort keeps missing data last, search accepts all questions, export covers all waves', () => {
  const sorted = records(data, state, 'questions', '', 'fall')
  assert.equal(sorted.length, 112)
  assert(sorted[0].change < sorted[1].change || sorted[0].change === sorted[1].change)
  assert.equal(sorted.at(-1).change, null)
  const groups = records(data, state, 'groups', 'Canada Revenue', 'normal')
  assert.equal(groups.length, 1)
  assert.equal(groups[0].gap, 1)
  const csv = toCsv(data, groups, state.b)
  assert.equal(csv.trim().split('\r\n').length, 5)
  assert(csv.includes('"70","30690","Published","Public service overall","69","186390","Published","1"'))
  assert.equal(records(data, state, 'questions', ' Q93 ', 'normal')[0].id, 'Q93')
})
