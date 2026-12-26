import { currentTask, type Roadmap } from './planning'
import {
  activeComparisons,
  comparisonBrief,
  pairAvailable,
  targets,
  type Comparison,
  activeSyntheses,
  synthesisBrief,
  synthesisCheck,
  type Synthesis,
  type Confirmation,
  pendingReviews,
  experimentSources,
} from './evidence'
import { experimentBrief, remaining, type Experiment } from './experiment'
import type { Version, Manuscript } from './manuscript'

export type View = 'Overview' | 'Papers' | 'Notes' | 'Canvas' | 'Experiments' | 'Decisions' | 'Write'
export type Plan = {
  question: string
  constraint: string
  task: string
  why: string
  date: string
  roadmap?: Roadmap
}
export type Paper = { hash: string; name: string; pages: string[] }
export type Citation = { doi: string; title: string; publication: string; year?: number }
export type LiteratureSearch = {
  id: string
  date: string
  question: string
  query: string
  source: 'Crossref'
  results: Citation[]
}
export type Screening = {
  date: string
  search: string
  doi: string
  choice: 'Keep' | 'Exclude'
  reason: string
}
export type Pin = { hash: string; page: number; quote: string }
export type Note = { id: string; body: string; date: string; pin?: Pin }
export type Decision = {
  id: string
  date: string
  previous?: string
  claim: string
  wording: string
  outcome: 'Keep' | 'Revise' | 'Remove' | 'Unresolved'
  reason: string
  reopen: string
  sources: string[]
}
export type Project = {
  id: string
  topic: string
  draft: string
  revision: number
  updated: string
  plans: Plan[]
  papers: Paper[]
  notes: Note[]
  decisions: Decision[]
  taskDone: boolean
  searches?: LiteratureSearch[]
  screening?: Screening[]
  comparisons?: Comparison[]
  syntheses?: Synthesis[]
  confirmations?: Confirmation[]
  experiments?: Experiment[]
  manuscripts?: Version[]
  writing?: Manuscript
}

export const now = () => new Date().toISOString()
export function directions(topic: string, constraint: string) {
  const question = topic.trim().endsWith('?')
  const t = question ? 'this question' : topic.trim().replace(/[.?!]+$/, '')
  const limited =
    /\b(no|without|limited|lack of)\b.{0,24}\b(gpus?|compute|funds?|budget|data|hardware)\b/i.test(
      constraint,
    )
  return [
    {
      question: question
        ? topic.trim()
        : 'Where do studies on ' + t + ' agree, and where do their findings differ?',
      why: limited
        ? 'Given your resource limit, compare results already reported in two papers. You can check methods without rerunning experiments.'
        : 'Compare published work using the same outcome. You can begin with two papers and no new experiments.',
      task: 'Find two papers on ' + t + ' and note the outcome each one measures.',
    },
    {
      question: question
        ? 'How does the choice of method affect the answer to “' + topic.trim() + '”'
        : 'How do different methods for studying ' + t + ' affect the results?',
      why: 'Focus on one difference in how researchers measured the same thing. This can reveal a control worth testing.',
      task: 'Read one methods section on ' + t + ' and record the baseline and what was held constant.',
    },
    {
      question: question
        ? 'When might the answer to “' + topic.trim() + '” change?'
        : 'Under what conditions do findings about ' + t + ' stop applying?',
      why: 'A single boundary, such as a population or dataset, gives a broad topic a manageable scope.',
      task: 'Find a limitations section on ' + t + ' and pin one condition the authors did not test.',
    },
  ]
}

export function decisionHeads(p: Project) {
  const old = new Set(p.decisions.map((d) => d.previous))
  return p.decisions.filter((d) => !old.has(d.id))
}

export type Step = {
  title: string
  why: string
  action: string
  view: View
  search?: string
  discover?: boolean
}
export function nextSteps(p: Project, short: boolean): Step[] {
  const plan = p.plans[0]
  const decision = decisionHeads(p)[0]
  const latest = p.notes.find((n) => n.pin)
  const keywords =
    (p.draft || p.topic)
      .slice(0, 400)
      .match(/[\p{L}\d-]{4,}/gu)
      ?.filter((w) => !/^(this|that|what|does|with|from|have|than|which|more|about)$/i.test(w)) ?? []
  const term = keywords.find((k) =>
    p.papers.some((s) => s.pages.some((t) => t.toLowerCase().includes(k.toLowerCase()))),
  )
  const steps: Step[] = []
  const pending = pendingReviews(p)
  if (pending.length)
    steps.push({
      title: 'Review a decision after a correction',
      why:
        'Evidence changed for “' +
        (pending[0].decision.wording || pending[0].decision.claim) +
        '”. Check it before sharing.',
      view: 'Decisions',
      action: 'Review changes',
    })
  const latestTest = p.experiments?.[0]
  if (latestTest) {
    const current = experimentSources(p).some((b) => b.key === latestTest.protocol.basis.key)
    const left = remaining(latestTest)
    if (!current || left || latestTest.findings[0]?.batchCount !== latestTest.batches.length)
      steps.push({
        title: !current
          ? 'Recheck the evidence behind your experiment'
          : left
            ? 'Continue your experiment'
            : 'Explain your experiment result',
        why: !current
          ? 'The original evidence changed. Review the saved protocol before using this result.'
          : left
            ? latestTest.protocol.metric + ' · ' + left + ' paired runs remaining.'
            : 'Record what the result means and where it may not apply.',
        view: 'Experiments',
        action: 'Open experiments',
      })
  }
  if (p.manuscripts?.length || latestTest?.findings.length || (p.syntheses?.length && !latestTest)) {
    steps.push({
      title: p.manuscripts?.length ? 'Continue your manuscript' : 'Write a finding you can defend',
      why: 'Connect each claim to a passage or a result. Include limitations and results that missed their target.',
      view: 'Write',
      action: 'Open manuscript',
    })
  }
  const task = currentTask(plan)
  if (task) {
    steps.push({
      title: task.task,
      why: task.check,
      view: task.view,
      action:
        task.view === 'Notes'
          ? 'Write a note'
          : task.view === 'Papers'
            ? 'Open papers'
            : task.view === 'Experiments'
              ? 'Open experiments'
              : 'Open decisions',
      discover: task.view === 'Papers' && !p.papers.length,
    })
  } else if (plan.roadmap) {
    steps.push({
      title: 'Review the decisions from this round',
      why: 'You checked off every task. Verify which claims still need evidence before sharing the brief.',
      view: 'Decisions',
      action: 'Review decisions',
    })
  }
  const links = targets(p).filter((t) => t.current)
  const comparisons = activeComparisons(p).filter((c) => links.some((t) => t.key === c.target))
  const outdated = activeSyntheses(p).find((s) => synthesisCheck(p, s).stale)
  if (outdated)
    steps.push({
      title: 'Recheck your synthesis',
      why:
        'The evidence or question changed for “' +
        outdated.theme +
        '”. Revisit it in Canvas → Synthesis before sharing.',
      view: 'Canvas',
      action: 'Open canvas',
    })
  if (
    pairAvailable(p) &&
    (!comparisons.length || comparisons.some((c) => c.interpretation === 'Unresolved'))
  ) {
    steps.push({
      title: comparisons.length
        ? 'Revisit an unresolved comparison'
        : 'Check whether your two papers are comparable',
      why: 'Compare the metric, units and study conditions before drawing a conclusion from the results.',
      view: 'Canvas',
      action: 'Open canvas',
    })
  }
  if (decision && latest && latest.date > decision.date && !decision.sources.includes(latest.id)) {
    steps.push({
      title: 'Check your new evidence against the last decision',
      why:
        'You pinned another source after choosing “' +
        decision.outcome +
        '”. Check whether it changes your reasoning. ' +
        decision.reopen,
      action: 'Review decision',
      view: 'Decisions',
    })
  }
  if (!p.papers.length) {
    const kept = shortlist(p)
    if (!p.draft && !kept.length && !p.taskDone) {
      steps.push({
        title: 'Find a first paper to read',
        why: 'Try two or three terms from your question. Start with a study that names the outcome you plan to check.',
        view: 'Papers',
        action: 'Find papers',
        discover: true,
      })
    }
    steps.push({
      title: kept.length
        ? 'Read “' + kept[0].title + '”'
        : short
          ? 'Choose one paper to read'
          : p.taskDone
            ? 'Bring in the first source'
            : plan.task,
      discover: !!kept.length,
      why: p.draft ? 'A source lets you check your draft wording against the actual result.' : plan.why,
      action: 'Go to papers',
      view: 'Papers',
    })
  } else if (!latest) {
    steps.push({
      title: term
        ? 'Look for “' + term + '” in your papers'
        : 'Pin one page that bears on your question',
      why: 'Start with one passage. Check its context on the original page before using it as evidence.',
      action: 'Inspect papers',
      view: 'Papers',
      search: term,
    })
  } else if (!decision) {
    steps.push({
      title: short ? 'Write one claim you can defend' : 'Decide what your evidence supports',
      why:
        'You saved a source on page ' +
        latest.pin!.page +
        '. Compare its conditions with your wording. Leave the claim unresolved if the evidence is thin.',
      action: 'Record a decision',
      view: 'Decisions',
    })
  } else {
    steps.push({
      title:
        decision.outcome === 'Unresolved'
          ? 'Look for the missing evidence'
          : 'Try to challenge your conclusion',
      why: decision.reopen || 'Look for a different method or outcome that would change your decision.',
      action: 'Check another source',
      view: 'Papers',
    })
  }
  if (short)
    steps.unshift({
      title: task
        ? 'Write one note toward your current task'
        : 'Write down one thing you still need to check',
      why: task
        ? task.check + ' Start with one detail you can check in five minutes.'
        : 'In five minutes, name one missing detail ' +
          (decision ? 'that would change your last decision.' : 'about “' + p.topic + '”.'),
      action: 'Write a note',
      view: 'Notes',
    })
  steps.push({
    title: 'Check the scope of your question',
    why:
      plan.constraint ||
      'Choose a narrower method, outcome or population if the question feels too broad.',
    action: 'Edit plan',
    view: 'Overview',
  })
  if (!short)
    steps.push({
      title: 'Capture a possible objection',
      why: 'Write down what might make your current interpretation wrong.',
      action: 'Write a note',
      view: 'Notes',
    })
  return steps
}

export function shortlist(p: Project) {
  const seen = new Set<string>()
  const kept: Citation[] = []
  for (const entry of p.screening ?? []) {
    if (seen.has(entry.doi)) continue
    seen.add(entry.doi)
    if (entry.choice === 'Keep') {
      const search = p.searches?.find((s) => s.id === entry.search)
      const citation = search?.results.find((item) => item.doi === entry.doi)
      if (citation) kept.push(citation)
    }
  }
  return kept
}

export function matches(papers: Paper[], search: string) {
  const terms = search.trim().toLowerCase().split(/\s+/).filter(Boolean)
  if (!terms.length) return []
  return papers.flatMap((paper) =>
    paper.pages.flatMap((text, index) => {
      const lower = text.toLowerCase()
      const pos = lower.indexOf(terms[0])
      if (pos < 0 || !terms.every((t) => lower.includes(t))) return []
      return [{ paper, page: index + 1, snippet: text.slice(Math.max(0, pos - 48), pos + 124) }]
    }),
  )
}

export function brief(p: Project) {
  const plan = p.plans[0]
  const held = new Set(pendingReviews(p).map((r) => r.decision.id))
  return [
    '# ' + p.topic,
    plan.question,
    'Next task — ' + (p.taskDone ? 'Completed · ' : '') + plan.task,
    ...synthesisBrief(p),
    ...comparisonBrief(p),
    ...experimentBrief(p.experiments ?? [], experimentSources(p)),
    ...decisionHeads(p)
      .filter((d) => !held.has(d.id))
      .map((d) =>
        [
          '## ' + d.outcome + ' · ' + d.date.slice(0, 10),
          'Original — ' + d.claim,
          d.wording && 'Revision — ' + d.wording,
          'Reason — ' + d.reason,
          'Reopen when — ' + d.reopen,
          ...d.sources.map((id) => {
            const pin = p.notes.find((n) => n.id === id)?.pin
            const paper = p.papers.find((s) => s.hash === pin?.hash)
            return pin && paper
              ? [
                  paper.name + ', PDF page ' + pin.page,
                  'SHA-256 ' + paper.hash,
                  pin.quote || '(Whole page. Inspect manually.)',
                ].join('\n')
              : ''
          }),
        ]
          .filter(Boolean)
          .join('\n\n'),
      ),
  ].join('\n\n')
}
