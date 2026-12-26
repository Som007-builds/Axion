import test from 'node:test'
import assert from 'node:assert/strict'
import {
  activeComparisons,
  allowed,
  comparisonBrief,
  inspect,
  pairAvailable,
  percentages,
  resolveSources,
} from '../app/workspace/evidence.ts'

const base = {
  Method: 'M',
  Dataset: 'D',
  Split: 'test',
  Metric: 'accuracy',
  Unit: '%',
  Budget: 'one pass',
  Result: '42',
}
const pair = (changes) => [
  { pin: 'a', values: base },
  { pin: 'b', values: { ...base, Result: '46', ...changes } },
]
const project = {
  plans: [{ date: 'v1', question: 'Does it work?' }],
  draft: 'private claim',
  decisions: [{ id: 'decision', claim: 'Older decision' }],
  notes: ['a', 'b'].map((id) => ({
    id,
    pin: { hash: id, page: 1, quote: 'excerpt ' + id },
    body: 'private remark',
  })),
  papers: ['a', 'b'].map((hash) => ({ hash, name: hash + '.pdf', pages: ['exact excerpt ' + hash] })),
}
const item = {
  id: 'one',
  target: 'plan/v1',
  sources: pair(),
  interpretation: 'Direct conflict',
  reason: 'original reasoning',
  share: true,
}

test('separate missing labels, incompatible measures, study conditions and researcher judgments', () => {
  assert.equal(inspect(pair()).suggestion, 'Unresolved')
  assert(allowed(pair(), 'Direct conflict'))
  for (const field of Object.keys(base)) {
    const missing = pair({ [field]: 'not reported' })
    assert.deepEqual(inspect(missing).missing, [field])
    assert(!allowed(missing, 'Direct conflict'))
    assert(!allowed(missing, 'Consistent'))
    assert(allowed(missing, 'Unresolved'))
    if (field === 'Result') continue
    const changed = pair({ [field]: 'different' })
    const issue = ['Metric', 'Unit'].includes(field) ? 'Incompatible measures' : 'Different conditions'
    assert.equal(inspect(changed).suggestion, issue)
    assert(allowed(changed, issue))
    assert(!allowed(changed, 'Direct conflict'))
  }
  assert(!allowed(pair({ Result: '42.00' }), 'Direct conflict'))
})

test('suggest only literal percentages from the chosen excerpt', () => {
  const text = 'A threshold of 12.5% gave 51 % recall over 30 trials.'
  assert.deepEqual(
    percentages(text).map((v) => v.value),
    ['12.5', '51'],
  )
  assert.deepEqual(percentages('No values. 17 trials at 1,200% or -15%.'), [])
})

test('require distinct documents and exact page evidence', () => {
  assert(pairAvailable(project))
  assert.equal(resolveSources(project, pair()).length, 2)
  assert.equal(resolveSources(project, [pair()[0], pair()[0]]), undefined)
  const broken = { ...project, papers: project.papers.slice(1) }
  assert.deepEqual(comparisonBrief({ ...broken, comparisons: [item] }), [])
  assert.equal(
    resolveSources(
      { ...project, papers: project.papers.map((p) => ({ ...p, pages: ['changed'] })) },
      pair(),
    ),
    undefined,
  )
})

test('the brief follows the current correction and respects opt-in, privacy and target revisions', () => {
  assert.deepEqual(activeComparisons(project), [])
  const updated = {
    ...item,
    previous: 'one',
    id: 'two',
    reason: 'updated reasoning',
    sources: pair({ Split: 'validation' }),
    interpretation: 'Different conditions',
  }
  const revised = { ...project, comparisons: [updated, item] }
  assert.deepEqual(activeComparisons(revised), [updated])
  const [report] = comparisonBrief(revised)
  assert.match(report, /updated reasoning/)
  assert.match(report, /validation/)
  assert.doesNotMatch(report, /private|original reasoning/)
  assert.deepEqual(comparisonBrief({ ...revised, plans: [{ date: 'v2' }, ...project.plans] }), [])
  for (const change of [
    { share: false },
    { target: 'draft' },
    { target: 'missing' },
    { interpretation: 'Direct conflict' },
  ]) {
    assert.deepEqual(comparisonBrief({ ...project, comparisons: [{ ...updated, ...change }, item] }), [])
  }
  const withDecision = { ...project, comparisons: [{ ...item, target: 'decision/decision' }] }
  assert.equal(comparisonBrief(withDecision).length, 1)
  assert.deepEqual(
    comparisonBrief({
      ...withDecision,
      decisions: [{ id: 'new', previous: 'decision' }, ...project.decisions],
    }),
    [],
  )
})
