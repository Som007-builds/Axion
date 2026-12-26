import test from 'node:test'
import assert from 'node:assert/strict'
import {
  protocolIssue,
  logRuns,
  remaining,
  plannedRows,
  pairedSummary,
  resultStatement,
  parseRuns,
  experimentBrief,
  changeUnit,
  compactNumber,
} from '../app/workspace/experiment.ts'

const protocol = {
  question: 'Does sampling help?',
  basis: { key: 'synthesis/1', label: 'Private source', pins: ['a', 'b'] },
  hypothesis: 'More samples help',
  alternative: 'Different split',
  treatment: 'Voting',
  baseline: 'Greedy',
  controls: 'same split',
  materials: 'private data',
  metric: 'Accuracy',
  unit: '%',
  direction: 'Higher',
  minimum: '2',
  pairs: '2',
}
const experiment = { id: 'e', protocol, batches: [], findings: [], started: 't1' }
const rows = parseRuns('\ufeffrun,baseline,test\r\n"one",80,83\r\ntwo,85,82\r\n')
const log = (e, r) => logRuns(e, r, 'private.csv', 'private settings', 't2')
const completed = log(experiment, rows)
test('distinct explanations, methods, positive threshold and integer pairs are required', () => {
  assert.equal(protocolIssue(protocol), '')
  for (const bad of [
    { alternative: 'more   SAMPLES help' },
    { baseline: ' VOTING ' },
    { pairs: '1.5' },
    { pairs: '1001' },
    { minimum: '0' },
    { minimum: '1e3' },
    { controls: ' ' },
  ])
    assert(protocolIssue({ ...protocol, ...bad }))
  assert.throws(() => log({ ...experiment, started: undefined }, rows))
})
test('import rejects invalid data and duplicate IDs atomically', () => {
  for (const file of [
    'run,test,baseline\n1,2,3',
    'run,baseline,test\n1,2',
    'run,baseline,test',
    'run,baseline,test\nx,1,2,3',
  ])
    assert.throws(() => parseRuns(file))
  for (const value of ['-1', '101', 'NaN', 'Infinity', '3.1%', '', '2e10', '1.1234567'])
    assert.throws(() => log(experiment, [rows[0], { ...rows[1], baseline: value }]))
  const first = log(experiment, [rows[0]])
  assert.equal(remaining(first), 1)
  assert.throws(() => log(first, [{ ...rows[0], run: 'ONE' }]))
  assert.throws(() => log(first, rows))
  assert.throws(() => log(experiment, [rows[0], rows[0]]))
  assert.throws(() => log(experiment, [{ ...rows[1], run: '=1+1' }]))
  assert.equal(experiment.batches.length, 0)
  assert.equal(resultStatement(first), '')
})
test('manual and CSV runs reproduce a missed threshold even after a favorable exploratory run', () => {
  const separate = log(log(experiment, [rows[0]]), [rows[1]])
  const extra = log(separate, [{ run: 'third', baseline: '0', test: '100' }])
  assert.equal(resultStatement(completed), resultStatement(extra))
  assert.equal(extra.batches.at(-1).exploratory, true)
  assert.deepEqual(plannedRows(extra), rows)
  assert.match(resultStatement(extra), /Threshold missed/)
  assert.equal(changeUnit(protocol), 'percentage points')
  assert.equal(compactNumber(-2 / 3), '-0.67')
  assert.equal(compactNumber(0.000001), '0.000001')
  assert.equal(pairedSummary(protocol, rows).improvement, 0)
  assert.equal(pairedSummary(protocol, [rows[1]]).improvement, -3)
})
test('lower is better reverses gain and thresholds compare exact decimal sums', () => {
  const lower = { ...protocol, unit: 'ms', direction: 'Lower', minimum: '0.1' }
  const data = [{ run: 'a', baseline: '0.3', test: '0.2' }]
  assert.equal(pairedSummary(lower, data).met, true)
  assert.equal(pairedSummary({ ...lower, minimum: '0.100001' }, data).met, false)
  assert.equal(pairedSummary({ ...lower, direction: 'Higher' }, data).improvement, -0.1)
  assert.equal(pairedSummary(lower, []), null)
})
test('sharing is opt-in, pauses on stale sources or new results and omits private fields', () => {
  const links = [protocol.basis]
  const finding = { share: true, batchCount: 1, conclusion: 'No gain.', limitation: 'Small sample.' }
  const shared = { ...completed, findings: [finding] }
  const summary = experimentBrief([shared], links)[0]
  assert.match(summary, /Threshold missed/)
  assert.doesNotMatch(summary, /private/i)
  assert.deepEqual(experimentBrief([completed], links), [])
  assert.deepEqual(experimentBrief([shared], []), [])
  const extended = log(shared, [{ run: 'extra', baseline: '1', test: '3' }])
  assert.deepEqual(experimentBrief([extended], links), [])
  const renewed = experimentBrief([{ ...extended, findings: [{ ...finding, batchCount: 2 }] }], links)[0]
  assert.match(renewed, /Exploratory only/)
  assert.match(renewed, /Threshold missed/)
})
