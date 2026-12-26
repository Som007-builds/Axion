import { experimentSources, pins, pinLabel } from './evidence'
import { resultStatement, pairedSummary, plannedRows, changeUnit, compactNumber } from './experiment'
import type { Project } from './model'
import type { WritingSource, Passage } from './manuscript'

export function writingSources(p: Project) {
  const current = experimentSources(p)
  const keys = new Set(current.map((b) => b.key))
  const passages: Passage[] = pins(p)
    .filter((n) => keys.has('pin/' + n.id))
    .map((n) => ({
      id: n.id,
      ...n.pin,
      name: p.papers.find((paper) => paper.hash === n.pin.hash)!.name,
    }))
  const sources: WritingSource[] = []
  for (const e of p.experiments ?? []) {
    const proof = resultStatement(e)
    if (!proof) continue
    const plan = e.protocol
    const result = pairedSummary(plan, plannedRows(e))!
    sources.push({
      key: 'experiment/' + e.id,
      kind: 'Experiment',
      label: e.protocol.metric + ' · ' + e.protocol.treatment + ' vs ' + e.protocol.baseline,
      proof,
      passages: [],
      stale: !keys.has(e.protocol.basis.key),
      missed: !result.met,
      insertion:
        'Across ' +
        result.count +
        ' planned ' +
        (result.count === 1 ? 'pair' : 'pairs') +
        ', the mean improvement in ' +
        plan.metric +
        ' for ' +
        plan.treatment +
        ' versus ' +
        plan.baseline +
        ' was ' +
        compactNumber(result.improvement) +
        ' ' +
        changeUnit(plan) +
        '. The result ' +
        (result.met ? 'met' : 'missed') +
        ' the planned threshold of ' +
        plan.minimum +
        ' ' +
        changeUnit(plan) +
        '.',
    })
  }
  for (const basis of current) {
    if (basis.key.startsWith('plan/')) continue
    const linked = passages.filter((q) => basis.pins.includes(q.id))
    const kind = basis.key.startsWith('pin/')
      ? 'Passage'
      : basis.key.startsWith('comparison/')
        ? 'Comparison'
        : 'Synthesis'
    const note = kind === 'Passage' ? pins(p).find((n) => n.id === linked[0]?.id) : undefined
    const synthesis = p.syntheses?.find((s) => 'synthesis/' + s.id === basis.key)
    sources.push({
      key: basis.key,
      kind,
      label: note ? pinLabel(p, note) : basis.label,
      conflict: kind === 'Comparison' && basis.label.startsWith('Direct conflict ·'),
      insertion: synthesis?.summary,
      passages: linked,
      proof: synthesis
        ? synthesis.summary + '\n' + synthesis.limitation
        : kind === 'Comparison'
          ? basis.test || ''
          : '',
    })
  }
  return sources
}
