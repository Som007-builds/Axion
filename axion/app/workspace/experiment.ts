// A paired comparison has one observation for each method under the same run ID.
// Store input decimals verbatim. Use fixed-point sums for the threshold decision.
export type Basis = {
  key: string
  label: string
  pins: string[]
  test?: string
  hypothesis?: string
  alternative?: string
  metric?: string
  unit?: string
}
export type Protocol = {
  question: string
  basis: Basis
  hypothesis: string
  alternative: string
  treatment: string
  baseline: string
  materials: string
  controls: string
  metric: string
  unit: string
  direction: 'Higher' | 'Lower'
  minimum: string
  pairs: string
}
export type Pair = { run: string; baseline: string; test: string }
export type Batch = {
  date: string
  rows: Pair[]
  origin: string
  notes: string
  exploratory: boolean
}
export type Finding = {
  date: string
  conclusion: string
  limitation: string
  share: boolean
  batchCount: number
}
export type Experiment = {
  id: string
  date: string
  protocol: Protocol
  started?: string
  batches: Batch[]
  findings: Finding[]
  previous?: string
}

export const maxPairs = 1000
const scale = 1000000
function validDecimal(value: string) {
  return /^[+-]?\d{1,9}(?:\.\d{1,6})?$/.test(value)
}
function scaled(value: string) {
  if (!validDecimal(value))
    throw new Error('Use decimal numbers with up to nine whole digits and six decimal places.')
  const [whole, fraction = ''] = value.replace(/^[+-]/, '').split('.')
  return BigInt(whole + fraction.padEnd(6, '0')) * BigInt(value.startsWith('-') ? -1 : 1)
}

export function protocolIssue(plan: Protocol) {
  const { hypothesis, alternative, treatment, baseline, minimum, pairs } = plan
  const equal = (a: string, b: string) =>
    a.trim().replace(/\s+/g, ' ').toLowerCase() === b.trim().replace(/\s+/g, ' ').toLowerCase()
  if (!plan.basis.key || Object.values(plan).some((v) => typeof v === 'string' && !v.trim()))
    return 'Complete each part of the protocol before locking it.'
  if (equal(hypothesis, alternative)) return 'Give a distinct alternative explanation.'
  if (equal(treatment, baseline)) return 'Choose a test method different from the baseline.'
  if (!validDecimal(minimum) || Number(minimum) <= 0)
    return 'Set a positive minimum improvement with up to six decimal places.'
  if (!/^\d+$/.test(pairs) || Number(pairs) < 1 || Number(pairs) > maxPairs)
    return 'Plan between 1 and 1,000 paired runs.'
  return ''
}
export function plannedRows(e: Experiment) {
  return e.batches.filter((b) => !b.exploratory).flatMap((b) => b.rows)
}
export function remaining(e: Experiment) {
  return Number(e.protocol.pairs) - plannedRows(e).length
}

// A deliberately narrow CSV format. Reject unrecognised columns, incomplete pairs
// and invalid cells before writing anything to the project.
export function parseRuns(csv: string): Pair[] {
  if (csv.length > 256000) throw new Error('Choose a CSV under 256 KB.')
  const lines = csv
    .replace(/^\uFEFF/, '')
    .trim()
    .split(/\r\n?|\n/)
  const split = (line: string) =>
    line.split(',').map((value) =>
      value
        .trim()
        .replace(/^"([^"]*)"$/, '$1')
        .trim(),
    )
  if (split(lines[0]).join(',').toLowerCase() !== 'run,baseline,test')
    throw new Error('Use the header run,baseline,test in that order.')
  if (lines.length < 2 || lines.length > maxPairs + 1) throw new Error('Include 1 to 1,000 paired rows.')
  return lines.slice(1).map((line, i) => {
    const parts = split(line)
    if (parts.length !== 3) throw new Error('Line ' + (i + 2) + ' needs exactly three fields.')
    const [run, baseline, test] = parts
    return { run, baseline, test }
  })
}

export function batchIssue(e: Experiment, rows: Pair[]) {
  const ids = new Set(e.batches.flatMap((b) => b.rows.map((r) => r.run.toLowerCase())))
  if (!rows.length || rows.length > maxPairs) return 'Add 1 to 1,000 pairs.'
  if (remaining(e) > 0 && rows.length > remaining(e))
    return 'Only ' + remaining(e) + ' planned pairs remain. Save extra runs separately as exploratory.'
  for (const [i, r] of rows.entries()) {
    if (!/^[\p{L}\d][\p{L}\d ._-]{0,63}$/u.test(r.run))
      return (
        'Row ' + (i + 1) + ' needs a run ID starting with a letter or number. Use up to 64 characters.'
      )
    const key = r.run.toLowerCase()
    if (ids.has(key)) return 'Repeated run ID “' + r.run + '”. Use each ID once per experiment.'
    ids.add(key)
    if (!validDecimal(r.baseline) || !validDecimal(r.test))
      return (
        'Row ' +
        (i + 1) +
        ' needs two numbers. Use a decimal point, up to six decimal places and no unit symbols.'
      )
    if (
      e.protocol.unit.trim() === '%' &&
      [r.baseline, r.test].some((v) => Number(v) < 0 || Number(v) > 100)
    )
      return 'Row ' + (i + 1) + ' needs percentages from 0 to 100.'
  }
  return ''
}

export function logRuns(
  e: Experiment,
  rows: Pair[],
  origin: string,
  notes: string,
  date: string,
): Experiment {
  if (!e.started) throw new Error('Start the run log first.')
  const issue = batchIssue(e, rows)
  if (issue) throw new Error(issue)
  if (!notes.trim()) throw new Error('Record the settings and any departures from the plan.')
  const batch = { rows, origin, notes: notes.trim(), date, exploratory: remaining(e) === 0 }
  return { ...e, batches: [...e.batches, batch] }
}

export function changeUnit(plan: Protocol) {
  return plan.unit.trim() === '%' ? 'percentage points' : plan.unit.trim()
}
export function displayNumber(value: number) {
  return String(Number(value.toPrecision(15)))
}

export function compactNumber(value: number) {
  if (Math.abs(value) < 0.01) return String(Number(value.toPrecision(3)))
  return String(Number(value.toFixed(2)))
}
export function pairedSummary(plan: Protocol, rows: Pair[]) {
  if (!rows.length) return null
  let a = BigInt(0),
    b = BigInt(0)
  for (const row of rows) {
    a += scaled(row.baseline)
    b += scaled(row.test)
  }
  const factor = plan.direction === 'Higher' ? BigInt(1) : BigInt(-1)
  const delta = (b - a) * factor
  const count = rows.length
  const mean = (v: bigint) => Number(v) / (scale * count)
  const met = delta >= scaled(plan.minimum) * BigInt(count)
  return {
    baseline: mean(a),
    test: mean(b),
    improvement: mean(delta),
    count,
    met,
    difference: plan.direction === 'Higher' ? 'test − baseline' : 'baseline − test',
    total: Number(delta) / scale,
  }
}

export function resultStatement(e: Experiment) {
  const plan = e.protocol
  const result = pairedSummary(plan, plannedRows(e))
  if (!result || remaining(e) !== 0) return ''
  return [
    plan.metric + ' · ' + result.count + (result.count === 1 ? ' planned pair' : ' planned pairs'),
    plan.baseline + ' mean ' + displayNumber(result.baseline) + ' ' + plan.unit,
    plan.treatment + ' mean ' + displayNumber(result.test) + ' ' + plan.unit,
    'Mean improvement (' +
      result.difference +
      ') = ' +
      displayNumber(result.improvement) +
      ' ' +
      changeUnit(plan),
    'Minimum ' +
      plan.minimum +
      ' ' +
      changeUnit(plan) +
      ' · ' +
      (result.met ? 'Threshold met' : 'Threshold missed'),
  ].join('\n')
}

export function experimentBrief(experiments: Experiment[], current: Basis[]) {
  return experiments.flatMap((e) => {
    const finding = e.findings[0]
    const result = resultStatement(e)
    if (
      !finding?.share ||
      finding.batchCount !== e.batches.length ||
      !result ||
      !current.some((b) => b.key === e.protocol.basis.key)
    )
      return []
    const plan = e.protocol
    return [
      [
        '## Experiment · ' + plan.question,
        'Hypothesis — ' + plan.hypothesis,
        'Alternative — ' + plan.alternative,
        'Controls — ' + plan.controls,
        result,
        'Researcher interpretation — ' + finding.conclusion,
        'Limitations — ' + finding.limitation,
        ...e.batches
          .filter((b) => b.exploratory)
          .map((b) => {
            const summary = pairedSummary(plan, b.rows)!
            return (
              'Exploratory only · ' +
              summary.count +
              (summary.count === 1 ? ' pair · mean improvement ' : ' pairs · mean improvement ') +
              displayNumber(summary.improvement) +
              ' ' +
              changeUnit(plan)
            )
          }),
      ].join('\n\n'),
    ]
  })
}
