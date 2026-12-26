import type { Project, Pin, Note } from './model'
import type { Basis } from './experiment'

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
  // Freeze dependency IDs at save time. Later decisions must not inherit older warnings.
  affectedDecisions?: string[]
  propagatedFrom?: string
}

export type Confirmation = { decision: string; corrections: string[]; reason: string; date: string }
export type ComparisonDraft = Omit<
  Comparison,
  'id' | 'date' | 'previous' | 'affectedDecisions' | 'propagatedFrom'
>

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

// Each protocol keeps the exact evidence revision selected at planning time.
export function experimentSources(p: Project): Basis[] {
  const held = new Set(pendingReviews(p).map((r) => 'decision/' + r.decision.id))
  const current = new Set(
    targets(p)
      .filter((t) => t.current && !held.has(t.key))
      .map((t) => t.key),
  )
  const sources: Basis[] = []
  for (const review of activeSyntheses(p)) {
    if (!current.has(review.target)) continue
    const check = synthesisCheck(p, review)
    if (!check.ready) continue
    sources.push({
      key: 'synthesis/' + review.id,
      label: 'Synthesis · ' + review.theme,
      pins: [...new Set(check.selected.flatMap((c) => c.sources.map((s) => s.pin)))],
      hypothesis: review.alternatives?.a,
      alternative: review.alternatives?.b,
      test: review.alternatives?.test || review.limitation,
    })
  }
  for (const entry of activeComparisons(p)) {
    if (!current.has(entry.target) || !resolveSources(p, entry.sources)) continue
    const [a, b] = entry.sources.map((s) => s.values)
    sources.push({
      key: 'comparison/' + entry.id,
      label: entry.interpretation + ' · ' + entry.reason,
      pins: entry.sources.map((s) => s.pin),
      test: inspect(entry.sources).reason,
      metric: a.Metric === b.Metric ? a.Metric : undefined,
      unit: a.Unit === b.Unit ? a.Unit : undefined,
    })
  }
  for (const note of pins(p)) {
    const { pin } = note
    const page = p.papers.find((paper) => paper.hash === pin.hash)?.pages[pin.page - 1]
    if (page !== undefined && page.includes(pin.quote))
      sources.push({
        key: 'pin/' + note.id,
        label: pinLabel(p, note) + ' · ' + (pin.quote.slice(0, 70) || 'Whole page'),
        pins: [note.id],
      })
  }
  const plan = p.plans[0]
  sources.push({ key: 'plan/' + plan.date, label: 'Question · ' + plan.question, pins: [] })
  return sources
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

// Suggest only explicit sample counts. Keep the literal wording for inspection.
export function sampleCounts(text: string) {
  const words: Record<string, number> = {
    one: 1,
    two: 2,
    three: 3,
    four: 4,
    five: 5,
    six: 6,
    seven: 7,
    eight: 8,
    nine: 9,
    ten: 10,
    twenty: 20,
    thirty: 30,
    forty: 40,
    fifty: 50,
  }
  const found = new Map<number, string>()
  for (const m of text.matchAll(
    /(?<![\w.,+−–-])(\d{1,7}|one|two|three|four|five|six|seven|eight|nine|ten|twenty|thirty|forty|fifty)\s+samples?\b/gi,
  )) {
    const raw = m[1].toLowerCase()
    const n = words[raw] ?? Number(raw)
    if (n > 0) found.set(n, m[0])
  }
  return Array.from(found, ([count, literal]) => ({
    literal,
    value: count + ' sample' + (count === 1 ? '' : 's'),
  }))
}

export function observationChanges(before: Comparison, after: ComparisonDraft) {
  return before.sources.flatMap<Change>((old) => {
    const next = after.sources.find((side) => side.pin === old.pin)
    if (!next) return [{ pin: old.pin, field: 'Source', from: 'Linked', to: 'Removed' }]
    return fields.flatMap((field) => {
      const from = normalise(old.values[field]),
        to = normalise(next.values[field])
      if (field === 'Result' ? sameResult(from, to) : from === to) return []
      return [{ pin: old.pin, field, from: from || 'Unknown', to: to || 'Unknown' }]
    })
  })
}

export function compareSampleCounts(a: string, b: string) {
  const left = sampleCounts(a),
    right = sampleCounts(b)
  if (left.length !== 1 || right.length !== 1) return
  return { left: left[0], right: right[0], differs: left[0].value !== right[0].value }
}
type Change = { pin: string; field: Field | 'Source'; from: string; to: string }

// Only offer exact reuses of the same observation, never a second result on the same page.
export function correctionPlan(
  p: Project,
  before: Comparison,
  after: ComparisonDraft,
  propagate = false,
) {
  const changes = observationChanges(before, after)
  const current = activeComparisons(p)
  const links = targets(p).filter((t) => t.current)
  const updates: { old: Comparison; next: ComparisonDraft }[] = []
  for (const old of current) {
    if (
      old.id === before.id ||
      !links.some((t) => t.key === old.target) ||
      !resolveSources(p, old.sources)
    )
      continue
    let matched = false
    const sources = old.sources.map((obs) => {
      const prior = before.sources.find((s) => s.pin === obs.pin)
      const replacement = after.sources.find((s) => s.pin === obs.pin)
      if (
        !prior ||
        !replacement ||
        !changes.some((ch) => ch.pin === obs.pin) ||
        !fields.every((f) => normalise(prior.values[f]) === normalise(obs.values[f]))
      )
        return obs
      matched = true
      return replacement
    }) as Comparison['sources']
    if (matched)
      updates.push({
        old,
        next: {
          sources,
          target: old.target,
          note: old.note,
          interpretation: 'Unresolved',
          reason: 'A shared observation changed. Check the source and reassess this comparison.',
          share: false,
        },
      })
  }
  const selected = [{ old: before, next: after }, ...(propagate ? updates : [])]
  const affected = new Set<string>()
  for (const { old } of selected) {
    let version: Comparison | undefined = old
    while (version && !affected.has(version.id)) {
      affected.add(version.id)
      const id: string | undefined = version.previous
      version = id ? p.comparisons?.find((c) => c.id === id) : undefined
    }
  }
  const direct = selected.filter(
    ({ old, next }) =>
      observationChanges(old, next).length ||
      old.interpretation !== next.interpretation ||
      old.reason.trim() !== next.reason.trim() ||
      old.target !== next.target,
  )
  const decisions = p.decisions.filter(
    (d) =>
      links.some((t) => t.key === 'decision/' + d.id) &&
      (changes.some((ch) => d.sources.includes(ch.pin)) ||
        direct.some(({ old, next }) => [old.target, next.target].includes('decision/' + d.id))),
  )
  const syntheses = activeSyntheses(p).filter((s) => s.evidence.some((e) => affected.has(e.id)))
  const basisKeys = new Set([
    ...selected.map(({ old }) => 'comparison/' + old.id),
    ...syntheses.map((s) => 'synthesis/' + s.id),
  ])
  const experiments = (p.experiments ?? []).filter((e) => basisKeys.has(e.protocol.basis.key))
  return { changes, updates, selected, decisions, syntheses, experiments }
}

export function correctedComparisons(
  p: Project,
  before: Comparison,
  after: ComparisonDraft,
  propagate: boolean,
  date: string,
) {
  const { selected, decisions } = correctionPlan(p, before, after, propagate)
  const id = crypto.randomUUID()
  return [
    ...selected.map(({ old, next }, i) => ({
      ...next,
      date,
      previous: old.id,
      id: i ? crypto.randomUUID() : id,
      affectedDecisions: i ? [] : decisions.map((d) => d.id),
      propagatedFrom: i ? id : undefined,
    })),
    ...(p.comparisons ?? []),
  ]
}

export function pendingReviews(p: Project) {
  const superseded = new Set(p.decisions.map((d) => d.previous))
  return p.decisions.flatMap((decision) => {
    if (superseded.has(decision.id)) return []
    const reviewed = new Set(
      p.confirmations?.filter((c) => c.decision === decision.id).flatMap((c) => c.corrections),
    )
    const corrections = (p.comparisons ?? []).filter(
      (c) => c.affectedDecisions?.includes(decision.id) && !reviewed.has(c.id),
    )
    return corrections.length ? [{ decision, corrections }] : []
  })
}

// Follow a chain of corrections without transferring a judgment to a new revision.
export function refreshEvidence(p: Project, draft: Synthesis) {
  const pool = reviewable(p, draft.target)
  const replacements = new Map(p.comparisons?.map((c) => [c.previous, c.id]))
  return draft.evidence.flatMap((row) => {
    const seen = new Set<string>()
    let id = row.id
    while (replacements.has(id) && !seen.has(id)) {
      seen.add(id)
      id = replacements.get(id)!
    }
    if (!pool.some((c) => c.id === id)) return []
    return [id === row.id ? row : { id, a: 'Unclear' as const, b: 'Unclear' as const }]
  })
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
  const held = new Set(pendingReviews(p).map((r) => 'decision/' + r.decision.id))
  return activeComparisons(p).flatMap((c) => {
    const target = links.find((t) => t.key === c.target)
    const pair = resolveSources(p, c.sources)
    if (
      !c.share ||
      held.has(c.target) ||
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
  const held = new Set(pendingReviews(p).map((r) => 'decision/' + r.decision.id))
  return activeSyntheses(p).flatMap((draft) => {
    if (!draft.share || held.has(draft.target)) return []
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
