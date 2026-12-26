import test from 'node:test'
import assert from 'node:assert/strict'
import {
  activeComparisons,
  experimentSources,
  allowed,
  comparisonBrief,
  inspect,
  pairAvailable,
  percentages,
  resolveSources,
  activeSyntheses,
  synthesisBrief,
  synthesisCheck,
  sampleCounts,
  compareSampleCounts,
  correctedComparisons,
  correctionPlan,
  refreshEvidence,
  pendingReviews,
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
  decisions: [{ id: 'decision', claim: 'Older decision', sources: [] }],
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

const other = {
  ...item,
  id: 'two',
  sources: [{ pin: 'c', values: { ...base, Budget: 'two passes', Split: 'train' } }, pair()[1]],
  interpretation: 'Different conditions',
}
const synthesis = {
  id: 'first',
  target: item.target,
  theme: 'Budget effects',
  summary: 'Results vary.',
  limitation: 'Different splits.',
  share: true,
  evidence: [
    { id: 'one', a: 'Challenges', b: 'Unclear' },
    { id: 'two', a: 'Unclear', b: 'Supports' },
  ],
  alternatives: { a: 'Extra samples', b: 'Different examples', test: 'Repeat with fixed examples.' },
}
const three = {
  ...project,
  comparisons: [item, other],
  syntheses: [synthesis],
  papers: [...project.papers, { hash: 'c', name: 'c.pdf', pages: ['third excerpt'] }],
  notes: [
    ...project.notes,
    { id: 'c', body: 'private note', pin: { hash: 'c', page: 1, quote: 'third excerpt' } },
  ],
}

test('experiment sources link to the original pins and drop corrected versions', () => {
  const sources = experimentSources(three)
  const synthesis = sources.find((b) => b.key === 'synthesis/first')
  assert.deepEqual(new Set(synthesis.pins), new Set(['a', 'b', 'c']))
  assert.equal(synthesis.test, 'Repeat with fixed examples.')
  assert.equal(synthesis.hypothesis, 'Extra samples')
  const experiments = sources.map((basis) => ({ protocol: { basis } }))
  const plan = correctionPlan({ ...three, experiments }, item, {
    ...item,
    reason: 'Updated explanation',
  })
  assert.deepEqual(
    plan.experiments.map((e) => e.protocol.basis.key),
    ['synthesis/first', 'comparison/one'],
  )
  const corrected = {
    ...three,
    comparisons: [{ ...item, id: 'latest', previous: item.id }, item, other],
  }
  const remaining = experimentSources(corrected).map((b) => b.key)
  assert(!remaining.includes('synthesis/first'))
  assert(!remaining.includes('comparison/one'))
  assert(remaining.includes('comparison/latest'))
  assert(remaining.includes('pin/a'))
  assert(remaining.includes('plan/v1'))
})

test('sample counts preserve the source wording and ambiguous passages stay unresolved', () => {
  assert.deepEqual(sampleCounts('from forty samples'), [
    { literal: 'forty samples', value: '40 samples' },
  ])
  assert.equal(compareSampleCounts('one sample', '1 sample').differs, false)
  assert.equal(compareSampleCounts('one sample', 'forty samples').differs, true)
  assert.equal(compareSampleCounts('one sample and ten samples', '20 samples'), undefined)
  assert.equal(compareSampleCounts('0.5 samples', '20 samples'), undefined)
  assert.deepEqual(sampleCounts('250% and 20 participants'), [])
})

const linked = {
  ...three,
  decisions: [
    { id: 'via-pin', sources: ['b'], claim: 'Uses b' },
    { id: 'via-target', sources: [], claim: 'Only a comparison' },
    { id: 'independent', sources: ['a'], claim: 'Unaffected' },
  ],
  comparisons: [item, { ...other, target: 'decision/via-target' }],
}
const fix = { ...item, sources: pair({ Result: '47' }) }
test('preview and atomic corrections distinguish pin reuse from unrelated observations', () => {
  const plan = correctionPlan(linked, item, fix)
  assert.equal(plan.updates.length, 1)
  assert.deepEqual(
    plan.decisions.map((d) => d.id),
    ['via-pin'],
  )
  assert.equal(plan.syntheses.length, 1)
  const single = correctedComparisons(linked, item, fix, false, 't')
  assert.equal(single.length, 3)
  assert.equal(single[2].sources[1].values.Result, '46')
  const comparisons = correctedComparisons(linked, item, fix, true, 't')
  const next = { ...linked, comparisons }
  assert.equal(activeComparisons(next).length, 2)
  assert.equal(comparisons[1].interpretation, 'Unresolved')
  assert.equal(comparisons[1].share, false)
  assert.equal(comparisons[1].sources[1].values.Result, '47')
  assert.equal(other.sources[1].values.Result, '46')
  assert.deepEqual(
    pendingReviews(next).map((r) => r.decision.id),
    ['via-pin', 'via-target'],
  )
  const diff = { ...other, sources: [other.sources[0], pair({ Metric: 'precision' })[1]] }
  assert.equal(correctionPlan({ ...three, comparisons: [item, diff] }, item, fix).updates.length, 0)
  assert.deepEqual(correctionPlan(linked, item, { ...item, share: false }).decisions, [])
})

test('review holds are version specific and never include unrelated or later decisions', () => {
  const source = { ...item, target: 'decision/via-pin' }
  const p = { ...linked, comparisons: [source] }
  const comparisons = correctedComparisons(p, source, { ...fix, target: source.target }, false, 't')
  const current = { ...p, comparisons }
  assert.deepEqual(comparisonBrief(current), [])
  const approved = {
    ...current,
    confirmations: [
      { decision: 'via-pin', corrections: [comparisons[0].id], reason: 'private rationale' },
    ],
  }
  assert.deepEqual(pendingReviews(approved), [])
  assert.equal(comparisonBrief(approved).length, 1)
  assert.doesNotMatch(comparisonBrief(approved)[0], /private rationale/)
  const corrected = {
    ...approved,
    comparisons: correctedComparisons(approved, comparisons[0], source, false, 't2'),
  }
  assert.equal(pendingReviews(corrected)[0].corrections.length, 1)
  const revised = {
    ...corrected,
    decisions: [{ id: 'later', previous: 'via-pin', sources: ['b'] }, ...corrected.decisions],
  }
  assert.deepEqual(pendingReviews(revised), [])
})

test('refresh follows multiple corrections, resets changed ratings and stops at cycles', () => {
  const comparisons = correctedComparisons(three, item, fix, false, 't')
  const twice = correctedComparisons({ ...three, comparisons }, comparisons[0], item, false, 't2')
  assert.deepEqual(refreshEvidence({ ...three, comparisons: twice }, synthesis), [
    { id: twice[0].id, a: 'Unclear', b: 'Unclear' },
    synthesis.evidence[1],
  ])
  const cyclic = {
    ...three,
    comparisons: [
      { ...item, previous: 'two' },
      { ...other, previous: 'one' },
    ],
  }
  assert.deepEqual(refreshEvidence(cyclic, synthesis), [])
})

test('synthesis counts distinct documents, retains disagreements and flags simultaneous changes', () => {
  const state = synthesisCheck(three, synthesis)
  assert.equal(state.count, 3)
  assert(state.ready && state.canShare)
  const report = synthesisBrief(three).join('')
  assert.match(report, /Several conditions change/)
  assert.match(report, /Direct conflict · A Challenges/)
  assert.match(report, /c.pdf · p. 1/)
  assert.doesNotMatch(report, /private/)
  const repeated = { ...three, comparisons: [item, { ...item, id: 'two' }] }
  assert.equal(synthesisCheck(repeated, synthesis).count, 2)
  assert.deepEqual(synthesisBrief(repeated), [])
  assert.deepEqual(
    synthesisBrief({ ...three, comparisons: [item, { ...other, target: 'decision/decision' }] }),
    [],
  )
})

test('flag repeated pins with inconsistent results and explain mixed ratings without picking a winner', () => {
  const mixed = {
    ...synthesis,
    evidence: [synthesis.evidence[0], { id: 'two', a: 'Supports', b: 'Unclear' }],
  }
  const changed = { ...other, sources: [other.sources[0], pair({ Result: '55' })[1]] }
  const report = synthesisCheck({ ...three, comparisons: [item, changed] }, mixed).checks.join(' ')
  assert.match(report, /same pin.*Result/)
  assert.match(report, /A has both supporting and challenging/)
  assert.match(report, /B has no supporting/)
  const equal = { ...mixed, evidence: mixed.evidence.map((e) => ({ ...e, b: e.a })) }
  assert.match(synthesisCheck(three, equal).checks.join(' '), /do not distinguish/)
})

test('changing or withholding any source excludes the synthesis until reassessed', () => {
  for (const revised of [
    { ...three, comparisons: [item, { ...other, share: false }] },
    { ...three, comparisons: [item, other, { ...other, id: 'new', previous: 'two' }] },
    { ...three, plans: [{ date: 'v2' }, ...project.plans] },
    { ...three, papers: project.papers },
    { ...three, syntheses: [{ ...synthesis, share: false }] },
    {
      ...three,
      syntheses: [{ ...synthesis, id: 'revision', previous: 'first', share: false }, synthesis],
    },
  ]) {
    assert.deepEqual(synthesisBrief(revised), [])
    assert.equal(activeSyntheses(revised).length, 1)
  }
})

test('require distinct explanations and a discriminating check, keep unresolved evidence unclear', () => {
  for (const change of [{ b: ' extra   samples ' }, { test: ' ' }]) {
    assert(
      !synthesisCheck(three, { ...synthesis, alternatives: { ...synthesis.alternatives, ...change } })
        .ready,
    )
  }
  const incomplete = { ...three, comparisons: [item, { ...other, interpretation: 'Unresolved' }] }
  assert(!synthesisCheck(incomplete, synthesis).ready)
  const neutral = synthesis.evidence.map((e) => ({ ...e, a: 'Unclear', b: 'Unclear' }))
  assert(synthesisCheck(incomplete, { ...synthesis, evidence: neutral }).ready)
  assert(synthesisCheck(incomplete, { ...synthesis, evidence: neutral, alternatives: undefined }).ready)
})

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
