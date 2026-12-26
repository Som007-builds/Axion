import type { Project, Pin, Note } from './model'

export const fields = ['Method', 'Dataset', 'Split', 'Metric', 'Unit', 'Budget', 'Result'] as const
export type Field = (typeof fields)[number]
export type Observation = { pin: string; values: Partial<Record<Field, string>> }
export const interpretations = [
  'Unresolved',
  'Different conditions',
  'Incompatible measures',
  'Extraction error',
  'Complementary',
  'Consistent',
  'Direct conflict',
] as const
export type Interpretation = (typeof interpretations)[number]

export type Comparison = {
  id: string
  previous?: string
  date: string
  target: string
  sources: [Observation, Observation]
  interpretation: Interpretation
  reason: string
  note?: string
  share: boolean
}

export type EvidencePin = Note & { pin: Pin }

export function pins(p: Project) {
  return p.notes.filter((n): n is EvidencePin => !!n.pin)
}

export function pairAvailable(p: Project) {
  return new Set(pins(p).map((n) => n.pin.hash)).size > 1
}

export function pinLabel(p: Project, n: EvidencePin) {
  const paper = p.papers.find((item) => item.hash === n.pin.hash)
  return (paper?.name || 'Missing PDF') + ' · p. ' + n.pin.page
}

export function targets(p: Project) {
  const replaced = new Set(p.decisions.map((d) => d.previous))
  return [
    ...p.plans.map((plan, i) => ({
      key: 'plan/' + plan.date,
      kind: 'Question',
      label: plan.question,
      current: i === 0,
    })),
    ...p.decisions.map((d) => ({
      key: 'decision/' + d.id,
      kind: 'Decision',
      label: d.wording || d.claim,
      current: !replaced.has(d.id),
    })),
    ...(p.draft ? [{ key: 'draft', kind: 'Draft', label: p.draft, current: true }] : []),
  ]
}

export function activeComparisons(p: Project) {
  const all = p.comparisons ?? []
  const replaced = new Set(all.map((c) => c.previous))
  return all.filter((c) => !replaced.has(c.id))
}

function normalise(value?: string) {
  const clean = value?.trim().replace(/\s+/g, ' ') ?? ''
  return /^(?:-|—|unknown|unclear|n\/?a|not (?:reported|given|specified|known)|\?)$/i.test(clean)
    ? ''
    : clean
}

// Keep the literal text and its immediate context. A percentage might be a
// threshold or an unrelated result, so the researcher must choose it.
export function percentages(text: string) {
  return Array.from(text.matchAll(/(?<![\w.,+−–-])\d+(?:\.\d+)?\s*%/gu), (m) => ({
    value: m[0].replace(/\s*%$/, ''),
    context: text.slice(Math.max(0, m.index - 30), m.index + m[0].length + 30),
  })).slice(0, 6)
}

function sameResult(a: string, b: string) {
  // Suppress formatting-only changes such as 0.80 versus 0.8.
  const decimal = /^[+-]?\d+(?:\.\d+)?\s*%?$/
  if (!decimal.test(a) || !decimal.test(b)) return a === b
  if (a.endsWith('%') !== b.endsWith('%')) return false
  return Number(a.replace('%', '')) === Number(b.replace('%', ''))
}

// Compare the entered labels literally. A matching label cannot establish scientific agreement.
export function inspect([a, b]: Comparison['sources']) {
  const missing: Field[] = []
  const different: Field[] = []
  for (const field of fields) {
    const left = normalise(a.values[field]),
      right = normalise(b.values[field])
    if (!left || !right) missing.push(field)
    else if (field === 'Result' ? !sameResult(left, right) : left !== right) different.push(field)
  }
  const conditions = different.filter((f) => f !== 'Result')
  const measures = conditions.some((f) => f === 'Metric' || f === 'Unit')
  const suggestion: Interpretation = measures
    ? 'Incompatible measures'
    : conditions.length
      ? 'Different conditions'
      : 'Unresolved'
  const reason = measures
    ? 'Check the definition and scale before comparing values.'
    : conditions.length
      ? 'Check whether the changed conditions could explain the results.'
      : missing.length
        ? 'Fill in both sides or leave the comparison unresolved.'
        : different.includes('Result')
          ? 'The reported results differ. Check uncertainty, rounding and study design before calling a conflict.'
          : 'Matching entries alone cannot establish agreement. Check both source pages.'
  return { missing, different, suggestion, reason, comparable: !missing.length && !conditions.length }
}

export function allowed(sources: Comparison['sources'], choice: Interpretation) {
  if (choice === 'Unresolved' || choice === 'Extraction error') return true
  const check = inspect(sources)
  if (choice === 'Different conditions')
    return check.different.some((f) => !['Unit', 'Metric', 'Result'].includes(f))
  if (choice === 'Incompatible measures')
    return check.different.some((f) => f === 'Metric' || f === 'Unit')
  if (choice === 'Complementary') return !check.missing.length
  return check.comparable && (choice !== 'Direct conflict' || check.different.includes('Result'))
}

export function resolveSources(p: Project, sources: Comparison['sources']) {
  const available = pins(p)
  const find = (source: Observation) => available.find((n) => n.id === source.pin)
  const left = find(sources[0]),
    right = find(sources[1])
  if (!left || !right || left.pin.hash === right.pin.hash) return
  for (const { pin } of [left, right]) {
    const page = p.papers.find((paper) => paper.hash === pin.hash)?.pages[pin.page - 1]
    if (page === undefined || (pin.quote && !page.includes(pin.quote))) return
  }
  return [left, right] as const
}

export function comparisonBrief(p: Project) {
  const links = targets(p)
  return activeComparisons(p).flatMap((c) => {
    const target = links.find((t) => t.key === c.target)
    const pair = resolveSources(p, c.sources)
    if (
      !c.share ||
      !target?.current ||
      target.kind === 'Draft' ||
      !pair ||
      !allowed(c.sources, c.interpretation)
    )
      return []
    const report = inspect(c.sources)
    return [
      [
        '## Evidence comparison · ' + c.interpretation,
        target.kind + ' — ' + target.label,
        'Researcher interpretation — ' + c.reason,
        report.missing.length ? 'Unknown — ' + report.missing.join(', ') : '',
        report.different.length ? 'Differing entries — ' + report.different.join(', ') : '',
        ...pair.map((n, i) =>
          [
            pinLabel(p, n),
            'SHA-256 ' + n.pin.hash,
            n.pin.quote || '(Whole page. Inspect manually.)',
            fields.map((f) => f + ' = ' + (normalise(c.sources[i].values[f]) || 'unknown')).join(' · '),
          ].join('\n'),
        ),
      ]
        .filter(Boolean)
        .join('\n\n'),
    ]
  })
}

export const readings = ['Unclear', 'Supports', 'Challenges'] as const
type Reading = (typeof readings)[number]
export type Assessment = { id: string; a: Reading; b: Reading }
export type Synthesis = {
  id: string
  date: string
  previous?: string
  target: string
  theme: string
  evidence: Assessment[]
  summary: string
  limitation: string
  alternatives?: { a: string; b: string; test: string }
  share: boolean
}

export function activeSyntheses(p: Project) {
  const all = p.syntheses ?? []
  const superseded = new Set(all.map((s) => s.previous))
  return all.filter((s) => !superseded.has(s.id))
}

export function reviewable(p: Project, key: string) {
  if (!targets(p).some((t) => t.current && t.key === key)) return []
  return activeComparisons(p).filter(
    (c) => c.target === key && resolveSources(p, c.sources) && allowed(c.sources, c.interpretation),
  )
}

export function canAssess(c: Comparison) {
  return (
    !['Unresolved', 'Extraction error', 'Incompatible measures'].includes(c.interpretation) &&
    !inspect(c.sources).missing.length
  )
}

// Bind judgments to exact comparison revisions. A correction needs a fresh reading.
export function synthesisCheck(p: Project, draft: Synthesis) {
  const pool = reviewable(p, draft.target)
  const ids = new Set(draft.evidence.map((e) => e.id))
  const selected = pool.filter((c) => ids.has(c.id))
  const stale = selected.length !== draft.evidence.length
  const documents = new Set<string>()
  const differences = new Set<Field>()
  const observations = new Map<string, Observation>()
  const inconsistent = new Set<Field>()
  const values = new Map<Field, Set<string>>()
  const missing = new Set<Field>()
  let confounded = false
  for (const c of selected) {
    for (const n of resolveSources(p, c.sources)!) documents.add(n.pin.hash)
    const report = inspect(c.sources)
    for (const side of c.sources) {
      const prior = observations.get(side.pin)
      if (prior) inspect([prior, side]).different.forEach((f) => inconsistent.add(f))
      observations.set(side.pin, side)
      for (const field of fields) {
        const value = normalise(side.values[field])
        if (!value || field === 'Result') continue
        if (!values.has(field)) values.set(field, new Set())
        values.get(field)!.add(value)
      }
    }
    const changed = report.different.filter((f) => f !== 'Result')
    if (changed.length > 1) confounded = true
    report.missing.forEach((f) => missing.add(f))
  }
  for (const [field, entries] of values) if (entries.size > 1) differences.add(field)
  const alt = draft.alternatives
  const validAlternatives =
    !alt ||
    (alt.a.trim() &&
      alt.b.trim() &&
      alt.test.trim() &&
      alt.a.trim().replace(/\s+/g, ' ').toLowerCase() !==
        alt.b.trim().replace(/\s+/g, ' ').toLowerCase())
  const validReadings = draft.evidence.every((e) => {
    const c = selected.find((x) => x.id === e.id)
    return c && [e.a, e.b].every((r) => r === 'Unclear' || (alt && canAssess(c) && readings.includes(r)))
  })
  const ready = !!(
    !stale &&
    documents.size >= 3 &&
    draft.theme.trim() &&
    draft.summary.trim() &&
    draft.limitation.trim() &&
    validAlternatives &&
    validReadings
  )
  const canShare =
    !stale && documents.size >= 3 && draft.target !== 'draft' && selected.every((c) => c.share)
  const checks = [
    inconsistent.size
      ? 'The same pin has differing entries across comparisons. Verify ' +
        [...inconsistent].join(', ') +
        ' on the original page.'
      : '',
    missing.size ? 'Look up missing entries — ' + [...missing].join(', ') + '.' : '',
    differences.size ? 'Conditions vary — ' + [...differences].join(', ') + '.' : '',
    confounded ? 'Several conditions change together. Find a comparison that varies just one.' : '',
    selected.some((c) => c.interpretation === 'Direct conflict')
      ? 'A direct conflict remains. Check uncertainty and replication before drawing a conclusion.'
      : '',
    selected.some((c) => !canAssess(c))
      ? 'Keep incomplete, incompatible or disputed evidence visible as unclear.'
      : '',
  ].filter(Boolean)
  if (alt && selected.length && !stale) {
    for (const side of ['a', 'b'] as const) {
      const pattern = new Set(draft.evidence.map((row) => row[side]))
      const label = 'Explanation ' + side.toUpperCase()
      if (pattern.has('Supports') && pattern.has('Challenges'))
        checks.push(
          label + ' has both supporting and challenging evidence. Identify where the pattern changes.',
        )
      else if (!pattern.has('Supports'))
        checks.push(label + ' has no supporting comparison in your ratings.')
    }
    if (!draft.evidence.some((e) => e.a !== e.b))
      checks.push(
        'Your ratings do not distinguish A from B. Look for a result they predict differently.',
      )
  }
  return { pool, selected, stale, ready, canShare, count: documents.size, checks }
}

export function synthesisBrief(p: Project) {
  return activeSyntheses(p).flatMap((draft) => {
    if (!draft.share) return []
    const { ready, canShare, selected, count, checks } = synthesisCheck(p, draft)
    if (!ready || !canShare) return []
    const alt = draft.alternatives
    return [
      [
        '## Researcher synthesis · ' + draft.theme,
        targets(p).find((t) => t.key === draft.target)!.label,
        count + ' distinct PDFs · ' + selected.length + ' comparisons',
        draft.summary,
        'Limits and disagreements — ' + draft.limitation,
        ...checks,
        ...(alt ? ['Possible explanation A — ' + alt.a, 'Possible explanation B — ' + alt.b] : []),
        ...selected.map((c) => {
          const row = draft.evidence.find((e) => e.id === c.id)!
          return (
            resolveSources(p, c.sources)!
              .map((n) => pinLabel(p, n))
              .join(' ↔ ') +
            ' · ' +
            c.interpretation +
            (alt ? ' · A ' + row.a + ' · B ' + row.b : '')
          )
        }),
        alt ? 'What would distinguish them — ' + alt.test : '',
      ]
        .filter(Boolean)
        .join('\n\n'),
    ]
  })
}
