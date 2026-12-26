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
